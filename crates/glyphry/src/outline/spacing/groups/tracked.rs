//! Track the pairs a recipe controls while keeping the accepted values
//! in the same kern table used by older projects and the font exporter.
use super::{BTreeMap, BTreeSet, Input, Recipe, Values, expand, input, untracked};

type Accepted = BTreeMap<String, i16>;

pub(in crate::outline) fn manual(recipe: &Recipe, values: &Values) -> Result<Recipe, String> {
    let owned = expand(recipe)?;
    let mut next = recipe.clone();
    for (pair, value) in values {
        if owned.contains_key(pair) || recipe.pairs.contains_key(pair) {
            next.pairs.insert(pair.clone(), *value);
        }
    }
    Ok(next)
}

pub(in crate::outline) fn capture(
    bytes: &[u8],
    previous: &Accepted,
    saved: Option<&Recipe>,
) -> Result<(Values, Option<Recipe>), String> {
    let mut values = match input(bytes)? {
        Input::Recipe(recipe) if recipe.version == 2 => return replace(recipe, previous, saved),
        Input::Recipe(recipe) => untracked(&recipe, previous)?,
        Input::Pairs(pairs) => pairs,
    };
    if let Some(saved) = saved {
        let next = manual(saved, &values)?;
        if next != *saved {
            // An explicit value can pin a pair even if the font stays
            // byte-identical. Other unchanged entries still need review.
            values.retain(|pair, value| {
                previous.get(pair).copied() != *value
                    || saved.pairs.get(pair) == next.pairs.get(pair)
            });
            return Ok((values, Some(next)));
        }
    }
    Ok((values, None))
}

fn replace(
    mut recipe: Recipe,
    previous: &Accepted,
    saved: Option<&Recipe>,
) -> Result<(Values, Option<Recipe>), String> {
    if recipe.rules.is_empty() && saved.is_none() {
        return Err("start a tracked recipe with at least one rule".into());
    }
    let adopt: BTreeSet<_> = recipe.adopt.iter().cloned().collect();
    if adopt.len() != recipe.adopt.len()
        || adopt
            .iter()
            .any(|k| recipe.pairs.contains_key(k) || recipe.keep.contains(k))
    {
        return Err("list each adopted pair once, separately from pairs and keep".into());
    }
    recipe.adopt.clear();
    let mut pins = saved.map_or_else(BTreeMap::new, |r| r.pairs.clone());
    for pair in &recipe.keep {
        pins.remove(pair);
    }
    pins.extend(std::mem::take(&mut recipe.pairs));
    for pair in &adopt {
        pins.remove(pair);
    }
    recipe.pairs = pins;
    let owned = expand(&recipe)?;
    for pair in std::mem::take(&mut recipe.keep) {
        recipe
            .pairs
            .insert(pair.clone(), previous.get(&pair).copied());
    }
    for pair in &adopt {
        if !owned
            .get(pair)
            .is_some_and(|(_, value)| previous.get(pair) == Some(value))
        {
            return Err(format!(
                "adopt {pair:?} with a rule that matches its accepted value"
            ));
        }
    }
    let old = saved.map(expand).transpose()?.unwrap_or_default();
    let mut values = recipe.pairs.clone();
    for key in old.keys() {
        if !owned.contains_key(key) && !values.contains_key(key) {
            values.insert(key.clone(), None);
        }
    }
    for (key, (_, value)) in owned {
        if previous.contains_key(&key) && !old.contains_key(&key) && !adopt.contains(&key) {
            return Err(format!(
                "choose who owns {key:?}. List it in adopt to retain its value under the rule, or use keep or pairs for a hand-set decision"
            ));
        }
        values.insert(key, Some(value));
    }
    values.retain(|pair, value| previous.get(pair).copied() != *value);
    let changed = saved != Some(&recipe);
    Ok((values, changed.then_some(recipe)))
}

impl Recipe {
    pub(in crate::outline) fn check(
        &self,
        values: Option<&Accepted>,
        all: &BTreeSet<char>,
        tabular: &str,
    ) -> Result<(), String> {
        if self.version != 2 || !self.keep.is_empty() || !self.adopt.is_empty() {
            return Err("expected resolved version 2 kerning rules in outline.json".into());
        }
        let owned = expand(self)?;
        for (pair, value) in owned
            .iter()
            .map(|(pair, (_, delta))| (pair, Some(*delta)))
            .chain(self.pairs.iter().map(|(pair, &value)| (pair, value)))
        {
            if pair.chars().count() != 2
                || pair
                    .chars()
                    .any(|c| !all.contains(&c) || tabular.contains(c))
            {
                return Err(format!(
                    "use two mapped characters outside the tabular groups in the recipe for {pair:?}"
                ));
            }
            if values.and_then(|kern| kern.get(pair).copied()) != value {
                return Err(format!(
                    "saved kerning recipe disagrees with the accepted value for {pair:?}"
                ));
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn record_an_explicit_choice_before_claiming_legacy_pairs() {
        let old = BTreeMap::from([("VC".into(), -30), ("VO".into(), -30)]);
        let ambiguous = br#"{"version":2,"rules":[["V","CO",-30]]}"#;
        assert!(capture(ambiguous, &old, None).unwrap_err().contains("owns"));
        let revised = br#"{"version":2,"rules":[["V","CO",-30]],"keep":["VO"],"adopt":["VC"]}"#;
        let (values, saved) = capture(revised, &old, None).unwrap();
        assert!(values.is_empty());
        let saved = saved.unwrap();
        assert_eq!(saved.pairs, BTreeMap::from([("VO".into(), Some(-30))]));
        let edit = br#"{"version":2,"rules":[["V","C",-24]]}"#;
        let (values, next) = capture(edit, &old, Some(&saved)).unwrap();
        assert_eq!(values, BTreeMap::from([("VC".into(), Some(-24))]));
        assert_eq!(next.unwrap().pairs, saved.pairs);
        let bad_adoption = br#"{"version":2,"rules":[["V","CO",-24]],"adopt":["VO"]}"#;
        assert!(
            capture(bad_adoption, &old, Some(&saved))
                .unwrap_err()
                .contains("matches its accepted value")
        );
    }

    #[test]
    fn removing_a_class_member_releases_its_value_and_preserves_zero_pins() {
        let first = br#"{"version":2,"rules":[["V","COQ",-30]],"pairs":{"VO":null}}"#;
        let (initial, saved) = capture(first, &BTreeMap::new(), None).unwrap();
        let accepted: Accepted = initial
            .into_iter()
            .map(|(pair, value)| (pair, value.unwrap()))
            .collect();
        let edit = br#"{"version":2,"rules":[["V","CO",-18]]}"#;
        let (values, next) = capture(edit, &accepted, saved.as_ref()).unwrap();
        assert_eq!(
            values,
            BTreeMap::from([("VC".into(), Some(-18)), ("VQ".into(), None)])
        );
        assert_eq!(next.unwrap().pairs, BTreeMap::from([("VO".into(), None)]));
    }
}
