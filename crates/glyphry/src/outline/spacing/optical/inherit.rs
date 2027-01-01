//! One direction per edge. A match on the left of a new drawing says
//! nothing about its right edge. Expand from concrete accepted values only.
use super::{BTreeMap, Check, Layout, two};
use crate::document::Unique;
use serde::Deserialize;
use std::collections::BTreeSet;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Rules {
    left: Option<Unique<char, String>>,
    right: Option<Unique<char, String>>,
    #[serde(default)]
    exclude: Vec<String>,
}

struct Sides {
    copies: BTreeMap<char, String>,
    children: BTreeSet<char>,
}

fn letter(layout: &Layout, c: char) -> Check<()> {
    if !c.is_alphabetic() || layout.scores.contains(c) || !layout.scripts.contains_key(&c) {
        return Err(format!(
            "use mapped non-tabular letters for edge classes, check U+{:04X}",
            c as u32
        ));
    }
    Ok(())
}

impl Sides {
    fn load(layout: &Layout, input: Option<Unique<char, String>>, side: &str) -> Check<Self> {
        let copies = input.map(|map| map.0).unwrap_or_default();
        let mut children = BTreeSet::new();
        for (&from, to) in &copies {
            letter(layout, from)?;
            if to.is_empty() {
                return Err(format!(
                    "name at least one recipient of the {side} side of {from}"
                ));
            }
            for c in to.chars() {
                letter(layout, c)?;
                if copies.contains_key(&c) || !children.insert(c) {
                    return Err(format!(
                        "assign {c} a single {side} donor and avoid chains on that side"
                    ));
                }
            }
        }
        Ok(Self { copies, children })
    }

    fn expand(&self, c: char) -> impl Iterator<Item = char> + '_ {
        std::iter::once(c).chain(self.copies.get(&c).into_iter().flat_map(|s| s.chars()))
    }
}

pub(super) fn expand(layout: &Layout, bytes: &[u8]) -> Check<BTreeMap<String, String>> {
    let rules: Rules = crate::parse(bytes, "edge classes")?;
    let left = Sides::load(layout, rules.left, "left")?;
    let right = Sides::load(layout, rules.right, "right")?;
    if left.copies.is_empty() && right.copies.is_empty() {
        return Err("supply left or right edge classes".into());
    }
    let mut excluded = BTreeSet::new();
    for key in rules.exclude {
        let (a, b) = two(&key).map_err(|_| "exclude pairs of two mapped letters")?;
        letter(layout, a)?;
        letter(layout, b)?;
        if !excluded.insert(key) {
            return Err("list each excluded pair once".into());
        }
    }
    let mut pairs = BTreeMap::new();
    let mut budget = 100_000usize;
    for (donor, &adjustment) in &layout.pairs {
        if adjustment == 0 {
            continue;
        }
        let (a, b) = two(donor)?;
        if right.children.contains(&a) || left.children.contains(&b) {
            continue;
        }
        if !right.copies.contains_key(&a) && !left.copies.contains_key(&b) {
            continue;
        }
        if !a.is_alphabetic() || !b.is_alphabetic() {
            continue;
        }
        for first in right.expand(a) {
            for second in left.expand(b) {
                budget = budget
                    .checked_sub(1)
                    .ok_or("try fewer edge classes per pass")?;
                if first == a && second == b
                    || !layout.scripts.contains_key(&first)
                    || layout.scripts.get(&first) != layout.scripts.get(&second)
                {
                    continue;
                }
                let pair = format!("{first}{second}");
                if !excluded.contains(&pair) {
                    pairs.insert(pair, donor.clone());
                }
            }
        }
    }
    Ok(pairs)
}
