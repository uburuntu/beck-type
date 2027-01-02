//! Share a row or column only when the partners and values agree in
//! both masters. For linear interpolation this also preserves every
//! intermediate value. Never infer a class from a drawing or a name.
use super::{BTreeMap, Value, json};
use serde::Serialize;

type Signature = Vec<(char, i16, i16)>;

#[derive(Serialize)]
pub(super) struct Classes {
    left: Vec<String>,
    right: Vec<String>,
}

fn group(sides: BTreeMap<char, Signature>) -> Vec<String> {
    let mut identical = BTreeMap::<_, String>::new();
    for (letter, partners) in sides {
        identical.entry(partners).or_default().push(letter);
    }
    identical.into_values().collect()
}

impl Classes {
    pub(super) fn shared(first: BTreeMap<&str, i16>, last: BTreeMap<&str, i16>) -> Option<Self> {
        let mut left = BTreeMap::<_, Signature>::new();
        let mut right = BTreeMap::<_, Signature>::new();
        // stage_pairs supplies the implicit zero on the opposite master.
        for (pair, start) in first {
            let mut text = pair.chars();
            let (a, b) = (text.next()?, text.next()?);
            let end = last[pair];
            left.entry(a).or_default().push((b, start, end));
            right.entry(b).or_default().push((a, start, end));
        }
        let size = (left.len(), right.len());
        let groups = Self {
            left: group(left),
            right: group(right),
        };
        (size != (groups.left.len(), groups.right.len())).then_some(groups)
    }

    pub(super) fn summary(&self) -> Value {
        let sides = |groups: &[String]| {
            json!({"characters": groups.iter().map(|group| group.chars().count()).sum::<usize>(),
                "classes":groups.len()})
        };
        json!({"left":sides(&self.left), "right":sides(&self.right)})
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn an_exception_at_one_end_prevents_merging_a_row_or_column() {
        let mut a = BTreeMap::from([("AV", -10), ("AW", -10), ("ÀV", -10), ("ÀW", -10)]);
        let mut b = a.clone();
        let groups = Classes::shared(a.clone(), b.clone()).unwrap();
        assert_eq!(groups.left, ["AÀ"]);
        assert_eq!(groups.right, ["VW"]);
        b.insert("ÀV", 0);
        assert!(Classes::shared(a.clone(), b.clone()).is_none());
        b.insert("AV", 0);
        let groups = Classes::shared(a.clone(), b.clone()).unwrap();
        assert_eq!(groups.left, ["AÀ"]);
        assert_eq!(groups.right.len(), 2);
        a.insert("ÀX", 10);
        b.insert("ÀX", 10);
        assert!(Classes::shared(a, b).is_none());
    }
}
