//! Explicit cross-style drawing rules. Keep the editable tiles in family.json
//! and update them in the same conditional proposal as their donors. Rules
//! never infer ownership from whether two drawings happen to look alike.
mod strokes;

use super::{Proposal, Style, edit, source::Family};
use crate::{
    document::Unique,
    grid::{self, Art, Drawing},
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

/// Draw these characters from the corresponding character of another style.
/// Offsets and weight affect the drawing, never the caret slope or spacing.
#[derive(Serialize, Deserialize, Clone, Debug)]
#[serde(deny_unknown_fields)]
pub struct Rule {
    pub from: Style,
    /// Characters whose literal rows must match the transformation, including
    /// before the first edit. Exclude independent recuts and local links.
    pub track: String,
    /// Right shift of each row, top to bottom. Pad every row to the same width.
    #[serde(default)]
    pub offsets: [u8; 16],
    /// Extra columns reserved for the lean. Defaults to the largest offset.
    /// A smaller margin can use existing empty cells but never crops ink.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub pad: Option<u8>,
    /// Additional ink to the right of each filled cell.
    #[serde(default)]
    pub embolden: u8,
}

/// Each output style has at most one donor. Rules may form a chain.
#[derive(Serialize, Deserialize, Debug)]
#[serde(transparent)]
pub struct Rules(#[serde(deserialize_with = "distinct")] pub BTreeMap<Style, Rule>);

fn distinct<'de, D: serde::Deserializer<'de>>(d: D) -> Result<BTreeMap<Style, Rule>, D::Error> {
    Ok(Unique::deserialize(d)?.0)
}

/// Propose a change to the source and all drawings that explicitly follow
/// it. Local links that would change are named in the resulting proposal.
/// No files are written and no font compiler is required.
pub fn derive(dir: &Path, recipe: &[u8], changes: &[u8]) -> Result<Proposal, String> {
    edit::prepare_edits(dir, changes, Some(read_rules(recipe)?))
}

pub(super) fn read_rules(recipe: &[u8]) -> Result<Rules, String> {
    serde_json::from_slice(recipe).map_err(|e| {
        format!(
            "expected distinct style rules with from and track. Check 16 offsets, pad and embolden at line {} column {}",
            e.line(), e.column()
        )
    })
}

impl Rule {
    fn draw(&self, c: char, art: &Art) -> Result<Drawing, String> {
        let rows = grid::resolve(art, c)?;
        // The input may include unaccepted edits or new characters.
        grid::validate(c, rows)?;
        let margin = self
            .pad
            .unwrap_or_else(|| *self.offsets.iter().max().unwrap());
        let width = rows[0].len() + usize::from(margin) + usize::from(self.embolden);
        if width > 64 {
            return Err(format!(
                "U+{:04X} needs {width} columns, maximum 64",
                c as u32
            ));
        }
        let mut result = Vec::with_capacity(16);
        for (y, (row, dx)) in rows.iter().zip(self.offsets).enumerate() {
            let mut line = vec![b'.'; width];
            for (x, _) in row.match_indices('#') {
                let start = x + usize::from(dx);
                let end = start + usize::from(self.embolden);
                if end >= width {
                    return Err(format!(
                        "U+{:04X} would lose ink in row {}. Increase pad or draw it independently",
                        c as u32,
                        y + 1
                    ));
                }
                line[start..=end].fill(b'#');
            }
            result.push(String::from_utf8(line).unwrap());
        }
        Ok(Drawing::Rows(result))
    }
}

impl Rules {
    fn order(&self, cuts: &Family<'_>) -> Result<Vec<Style>, String> {
        if self.0.is_empty() {
            return Err("expected at least one derived style".into());
        }
        for (&style, rule) in &self.0 {
            for key in [style, rule.from] {
                if !cuts.contains_key(&key) {
                    return Err(format!("{} is absent from this family", key.label()));
                }
            }
            let mut seen = BTreeSet::new();
            if rule.track.is_empty() || !rule.track.chars().all(|c| seen.insert(c)) {
                return Err(format!(
                    "{}: track needs one or more distinct characters",
                    style.label()
                ));
            }
        }
        let mut todo: BTreeSet<_> = self.0.keys().copied().collect();
        let mut order = Vec::new();
        while !todo.is_empty() {
            let &ready = todo
                .iter()
                .find(|s| !todo.contains(&self.0[s].from))
                .ok_or("cyclic style derivation. Choose an independent source")?;
            order.push(ready);
            todo.remove(&ready);
        }
        Ok(order)
    }

    // Expand only from the original bytes plus the supplied hand edits. Do
    // not flatten aliases when a donor changes, even along a chain of links.
    pub(super) fn expand(
        &self,
        cuts: &Family<'_>,
        changes: &mut BTreeMap<Style, Art>,
    ) -> Result<(), String> {
        self.check(cuts, false)?;
        let mut candidate: BTreeMap<_, _> = cuts
            .iter()
            .map(|(&k, v)| (k, v.document.art.clone()))
            .collect();
        for (style, updates) in changes.iter() {
            candidate.get_mut(style).unwrap().extend(updates.clone());
        }
        for style in self.order(cuts)? {
            let rule = &self.0[&style];
            for c in rule.track.chars() {
                if changes.get(&style).is_some_and(|art| art.contains_key(&c)) {
                    return Err(format!(
                        "{}: U+{:04X} is tracked. Remove it from track before a local edit",
                        style.label(),
                        c as u32
                    ));
                }
                let rows = rule
                    .draw(c, &candidate[&rule.from])
                    .map_err(|e| format!("{} from {}: {e}", style.label(), rule.from.label()))?;
                if candidate[&style].get(&c) != Some(&rows) {
                    changes.entry(style).or_default().insert(c, rows.clone());
                    candidate.get_mut(&style).unwrap().insert(c, rows);
                }
            }
        }
        for (&style, art) in &candidate {
            let old = &cuts[&style].document.art;
            for (&c, raw) in old {
                if matches!(raw, Drawing::Link(_))
                    && art.get(&c) == Some(raw)
                    && grid::resolve(old, c)? != grid::resolve(art, c)?
                {
                    changes.entry(style).or_default().insert(c, raw.clone());
                }
            }
        }
        Ok(())
    }

    /// Validate both the old and new family so an edit in Studio, a stale
    /// recipe or a substituted proposal cannot separate a pair unnoticed.
    pub(super) fn check(&self, cuts: &Family<'_>, complete: bool) -> Result<(), String> {
        for style in self.order(cuts)? {
            let rule = &self.0[&style];
            for c in rule.track.chars() {
                let Some(found) = cuts[&style].document.art.get(&c) else {
                    if complete {
                        return Err(format!(
                            "{}: missing tracked U+{:04X}",
                            style.label(),
                            c as u32
                        ));
                    }
                    continue;
                };
                let expected = rule.draw(c, &cuts[&rule.from].document.art)?;
                if *found != expected {
                    return Err(format!(
                        "{}: U+{:04X} differs from its {} rule. Remove this character from track to keep the local drawing or restore the pair before deriving",
                        style.label(),
                        c as u32,
                        rule.from.label()
                    ));
                }
            }
        }
        Ok(())
    }

    pub(super) fn review(&self, before: &Family<'_>, after: &Family<'_>) -> Result<Value, String> {
        let mut report = json!({});
        for (&style, cut) in after {
            let old = &before[&style].document.art;
            let art = &cut.document.art;
            let rule = self.0.get(&style);
            let mut drawn = String::new();
            let mut local = String::new();
            let mut independent = String::new();
            let mut links = BTreeMap::new();
            let mut check_strokes = BTreeMap::new();
            let tracked: BTreeSet<char> =
                rule.map(|r| r.track.chars().collect()).unwrap_or_default();
            for (&c, raw) in art {
                let changed =
                    old.get(&c) != Some(raw) || grid::resolve(old, c)? != grid::resolve(art, c)?;
                if changed {
                    if let Drawing::Link(donor) = raw {
                        links.insert(c, *donor);
                    } else if let Some(rule) = rule
                        && tracked.contains(&c)
                    {
                        drawn.push(c);
                        let from = grid::resolve(&after[&rule.from].document.art, c)?;
                        if let Some(detail) = strokes::compare(from, grid::resolve(art, c)?) {
                            check_strokes.insert(c, detail);
                        }
                    } else {
                        local.push(c);
                    }
                } else if let Some(rule) = rule
                    && !tracked.contains(&c)
                    && grid::resolve(&before[&rule.from].document.art, c)?
                        != grid::resolve(&after[&rule.from].document.art, c)?
                {
                    independent.push(c);
                }
            }
            report[format!("{style:?}")] = json!({
                "derived": drawn, "links": links, "local": local,
                "preserved": independent, "check_strokes":check_strokes
            });
        }
        Ok(report)
    }
}

#[cfg(test)]
mod tests;
