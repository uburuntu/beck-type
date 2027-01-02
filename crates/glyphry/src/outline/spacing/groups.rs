//! Expand a designer's pair groups at proposal time. The editable font,
//! revision check and handoff still use concrete pairs, with no live rules.
use super::{BTreeMap, Unique};
use serde::Deserialize;
use std::collections::BTreeSet;

type Values = BTreeMap<String, Option<i16>>;

#[derive(Deserialize)]
#[serde(untagged)]
enum Side {
    Letters(String),
    Named(Name),
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Name {
    class: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Recipe {
    version: u8,
    classes: Option<Unique<String, String>>,
    rules: Vec<(Side, Side, i16)>,
    pairs: Option<Unique<String, Option<i16>>>,
    #[serde(default)]
    keep: Vec<String>,
}

fn letters(text: &str, context: &str) -> Result<Vec<char>, String> {
    let mut seen = BTreeSet::new();
    let chars: Vec<_> = text.chars().collect();
    if chars.is_empty()
        || chars
            .iter()
            .any(|&c| c.is_control() || !crate::label::visible(c) || !seen.insert(c))
    {
        return Err(format!("use distinct visible characters in {context}"));
    }
    Ok(chars)
}

impl Side {
    fn resolve(
        &self,
        classes: &BTreeMap<String, Vec<char>>,
        used: &mut BTreeSet<String>,
        rule: usize,
    ) -> Result<Vec<char>, String> {
        match self {
            Self::Letters(s) => letters(s, &format!("rule {rule}")),
            Self::Named(name) => {
                let list = classes
                    .get(&name.class)
                    .ok_or_else(|| format!("unknown class {:?} in rule {rule}", name.class))?;
                used.insert(name.class.clone());
                Ok(list.clone())
            }
        }
    }
}

pub(super) fn values(data: &[u8], previous: &BTreeMap<String, i16>) -> Result<Values, String> {
    // Preserve the original shape and diagnostics for ordinary pair files.
    let entries: Unique<String, &serde_json::value::RawValue> = serde_json::from_slice(data)
        .map_err(|e| {
            format!(
                "invalid pair adjustments line {} column {}",
                e.line(),
                e.column()
            )
        })?;
    if !entries.0.contains_key("rules") {
        let Unique(pairs): Unique<String, Option<i16>> = crate::parse(data, "pair adjustments")?;
        return Ok(pairs);
    }
    let recipe: Recipe = crate::parse(data, "pair rules")?;
    if recipe.version != 1 || recipe.rules.is_empty() {
        return Err("choose pair rules version 1 with at least one rule".into());
    }
    let mut classes = BTreeMap::new();
    for (name, members) in recipe.classes.map(|v| v.0).unwrap_or_default() {
        if name.trim().is_empty() {
            return Err("give every pair class a name".into());
        }
        classes.insert(name.clone(), letters(&members, &format!("class {name:?}"))?);
    }
    let explicit = recipe.pairs.map(|v| v.0).unwrap_or_default();
    let mut keep = BTreeMap::new();
    for key in recipe.keep {
        if key.chars().count() != 2
            || explicit.contains_key(&key)
            || keep.insert(key.clone(), false).is_some()
        {
            return Err(format!(
                "use each kept pair once and omit it from pairs, check {key:?}"
            ));
        }
    }
    let mut used = BTreeSet::new();
    let mut expanded = BTreeMap::new();
    let mut remaining = 100_000usize;
    for (index, (left, right, value)) in recipe.rules.iter().enumerate() {
        let rule = index + 1;
        if *value == 0 || !(-1000..=1000).contains(value) {
            return Err(format!(
                "choose a nonzero adjustment within one em in rule {rule}"
            ));
        }
        let a = left.resolve(&classes, &mut used, rule)?;
        let b = right.resolve(&classes, &mut used, rule)?;
        remaining = remaining
            .checked_sub(a.len().saturating_mul(b.len()))
            .ok_or("expand at most 100,000 pairs in one pass")?;
        for first in &a {
            for last in &b {
                let key = format!("{first}{last}");
                if let Some(matched) = keep.get_mut(&key) {
                    *matched = true;
                    continue;
                }
                if explicit.contains_key(&key) {
                    continue;
                }
                if let Some((prior, old)) = expanded.insert(key.clone(), (rule, *value))
                    && old != *value
                {
                    return Err(format!(
                        "conflicting adjustments for {key:?} in rules {prior} and {rule}. Choose an explicit value in pairs or list it in keep"
                    ));
                }
            }
        }
    }
    if let Some(name) = classes.keys().find(|name| !used.contains(*name)) {
        return Err(format!("unused pair class {name:?}"));
    }
    if let Some((key, _)) = keep.iter().find(|(_, matched)| !**matched) {
        return Err(format!("kept pair {key:?} is outside the rules"));
    }
    let mut result = explicit;
    for (key, (rule, value)) in expanded {
        match previous.get(&key) {
            Some(&v) if v == value => continue,
            Some(v) => {
                return Err(format!(
                    "rule {rule} would change {key:?} from {v} to {value}. List the pair in keep or choose an explicit value in pairs"
                ));
            }
            None => {
                result.insert(key, Some(value));
            }
        }
    }
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn explicit_choices_precede_groups_in_any_order() {
        let current = BTreeMap::from([("VA".into(), -43), ("VO".into(), -24)]);
        let data = br#"{
          "version":1, "classes":{"round":"OC"},
          "rules":[["VT",{"class":"round"},-24],["VT","OA",-30]],
          "keep":["VA","VO"],"pairs":{"TO":-11,"VV":15}
        }"#;
        let result = values(data, &current).unwrap();
        assert_eq!(
            result,
            BTreeMap::from([
                ("TC".into(), Some(-24)),
                ("VC".into(), Some(-24)),
                ("TA".into(), Some(-30)),
                ("TO".into(), Some(-11)),
                ("VV".into(), Some(15)),
            ])
        );
        let update = br#"{"version":1,"rules":[["V","AOC",-24]],"pairs":{"VA":null}}"#;
        assert_eq!(
            values(update, &current).unwrap(),
            BTreeMap::from([("VA".into(), None), ("VC".into(), Some(-24))])
        );
        let protected = br#"{"version":1,"rules":[["V","AOC",-24]]}"#;
        assert!(
            values(protected, &current)
                .unwrap_err()
                .contains("from -43 to -24")
        );
    }

    #[test]
    fn require_an_explicit_choice_for_each_ambiguous_pair() {
        for (bad, hint) in [
            (r#""rules":[["T","A",-10],["VT","A",-20]]"#, "rules 1 and 2"),
            (r#""rules":[["T","A",-10]],"keep":["TA","TA"]"#, "once"),
            (r#""rules":[["T","A",-10]],"keep":["AV"]"#, "outside"),
            (
                r#""rules":[["T","A",-10]],"keep":["TA"],"pairs":{"TA":1}"#,
                "omit",
            ),
            (r#""rules":[["T","AA",-10]]"#, "distinct"),
            (r#""rules":[["T"," ",-10]]"#, "visible"),
            (r#""rules":[["T","",1]]"#, "distinct"),
            (r#""rules":[["T","A",0]]"#, "nonzero"),
            (r#""rules":[["T","A",1001]]"#, "one em"),
            (r#""rules":[[{"class":"right"},"A",-10]]"#, "unknown"),
            (r#""rules":[["T","A",-10]],"classes":{"x":"T"}"#, "unused"),
            (
                r#""rules":[["T","A",-10]],"classes":{"x":"T","x":"E"}"#,
                "invalid",
            ),
            (
                r#""rules":[["T","A",-10]],"pairs":{"TA":1,"T\u0041":2}"#,
                "invalid",
            ),
            (r#""rules":[["T","A",-10]],"pair":{}"#, "invalid"),
            (r#""rules":[]"#, "at least one"),
        ] {
            let json = format!(r#"{{"version":1,{bad}}}"#);
            let err = values(json.as_bytes(), &BTreeMap::new()).unwrap_err();
            assert!(err.contains(hint), "{json}: {err}");
        }
    }
}
