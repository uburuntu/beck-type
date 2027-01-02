//! Connect geometric warnings to the actual editable mark positions. Do
//! not infer absent drawings or anchors from code points in isolation.
use super::{
    Check, Design, Drawing, Extension, Group, Position, Source, above, bounds, check_ink,
    combining, delta, edit, project,
};
use crate::label::batch::{self, Rendering};
use kurbo::Vec2;
use serde::Serialize;
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

/// A verified pair of drawings in the shaped output. A stack can yield
/// two pairs, and a single encoded letter can yield none.
#[derive(Serialize)]
pub struct Pair {
    pub on: char,
    pub mark: char,
    /// Does this particular pair have a position in the design?
    pub seated: bool,
    /// One-based sample numbers, each counted once across all spellings.
    pub labels: BTreeSet<usize>,
    /// Labels with overlapping or horizontally disjoint ink bounds.
    pub review: BTreeSet<usize>,
    /// Why the default centered seat was left out of the editable draft.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub blocked: Option<String>,
}

#[derive(Serialize)]
pub struct Inventory {
    pub source_sha256: String,
    pub font_sha256: String,
    pub samples_sha256: String,
    pub checked: usize,
    pub incomplete: Vec<usize>,
    pub different_layout: Vec<usize>,
    pub outside_line: Vec<usize>,
    pub unchecked_marks: Vec<usize>,
    pub review_marks: Vec<usize>,
    pub pairs: Vec<Pair>,
    pub mixed: super::Mixed,
    /// Editable starting points, never a verified patch. Omit combinations
    /// which look clear or already have an explicit position.
    pub draft: Extension,
}

/// Shape the current design (or a staged edit) and identify the particular
/// host and mark drawings behind the reported bounds. Does not change files.
pub fn inventory(dir: &Path, samples: &[u8], pending: Option<&[u8]>) -> Check<Inventory> {
    let project = project(dir)?;
    let source = Source::load(dir, &project)?;
    let (source, font) = if let Some(bytes) = pending {
        let plan = edit::Plan::new(dir, &project, source, &edit::items(bytes)?)?;
        let font = super::super::compile(&plan.project, &plan.source)?;
        plan.verify(&font)?;
        (plan.source, font)
    } else {
        let font = super::super::compile(&project, &source)?;
        (source, font)
    };
    let report = batch::inspect(&font, samples, Default::default())?;
    let seats: BTreeSet<_> = source
        .design
        .attachments
        .iter()
        .map(|a| (a.on, a.mark))
        .collect();
    let mut pairs = BTreeMap::new();
    for (i, spellings) in report.labels.iter().enumerate() {
        for accent in spellings.iter().flat_map(|s| &s.accents) {
            let Rendering::Positioned { measurements } = &accent.rendering else {
                continue;
            };
            for m in measurements {
                let (on, mark) = m.mapping;
                let pair = pairs.entry((on, mark)).or_insert_with(|| Pair {
                    on,
                    mark,
                    seated: seats.contains(&(on, mark)),
                    labels: BTreeSet::new(),
                    review: BTreeSet::new(),
                    blocked: None,
                });
                pair.labels.insert(i + 1);
                if m.needs_review() {
                    pair.review.insert(i + 1);
                }
            }
        }
    }
    let mut pairs = pairs.into_values().collect::<Vec<_>>();
    let extend = suggest(&source, &mut pairs)?;
    let mixed = super::mixed::probe(&source.design, &font, samples)?;
    source.confirm(dir, &project)?;
    Ok(Inventory {
        source_sha256: source.fingerprint,
        font_sha256: report.sha256,
        samples_sha256: report.samples_sha256,
        checked: report.checked,
        incomplete: report.incomplete,
        different_layout: report.different_layout,
        outside_line: report.outside_line,
        unchecked_marks: report.unchecked_marks,
        review_marks: report.review_marks,
        pairs,
        mixed,
        draft: Extension {
            extend,
            compose: None,
        },
    })
}

fn suggest(source: &Source, pairs: &mut [Pair]) -> Check<Vec<Group>> {
    let mut candidates: Vec<_> = pairs
        .iter_mut()
        .filter(|pair| !pair.seated && !pair.review.is_empty())
        .collect();
    if candidates.is_empty() {
        return Ok(vec![]);
    }
    // Base seats are available before considering mark-to-mark stacks.
    // Keep recipe order consistent with the order of our geometry checks.
    candidates.sort_by_key(|pair| (combining(pair.on), pair.mark, pair.on));
    let art = source.drawings()?;
    let mut positions = source.design.attachments.clone();
    let mut groups = BTreeMap::new();
    for pair in candidates {
        let group = groups
            .entry((combining(pair.on), pair.mark))
            .or_insert_with(|| Group {
                on: String::new(),
                marks: pair.mark.to_string(),
                gap: 35,
                shift: 0,
            });
        match draft_position(
            &source.design,
            &art,
            &positions,
            (pair.on, pair.mark),
            group,
        ) {
            Ok(position) => {
                positions.push(position);
                group.on.push(pair.on);
            }
            Err(reason) => pair.blocked = Some(reason),
        }
    }
    Ok(groups
        .into_values()
        .filter(|group| !group.on.is_empty())
        .collect())
}

fn draft_position(
    design: &Design,
    art: &BTreeMap<char, Drawing>,
    positions: &[Position],
    (on, mark): (char, char),
    group: &Group,
) -> Check<Position> {
    if let Some(c) = unicode_normalization::char::compose(on, mark)
        && !combining(on)
        && art.contains_key(&c)
    {
        return Err(format!(
            "mapped U+{:04X} takes this pair in isolation. Review the full spelling",
            c as u32
        ));
    }
    if on == mark {
        return Err("a mark cannot be attached to itself".into());
    }
    if positions.len() >= 2048 {
        return Err("use at most 2048 mark positions".into());
    }
    let anchor = positions.iter().find(|p| p.mark == mark).map(|p| p.anchor);
    let position = Position::centred(
        (on, mark),
        (bounds(art, on)?, bounds(art, mark)?),
        above(mark)?,
        anchor,
        group,
    );
    if position.at.into_iter().any(|n| n.unsigned_abs() > 4000) {
        return Err("keep attachment coordinates within 4000 units".into());
    }
    if combining(on) {
        let mut checked = false;
        if positions.iter().any(|p| p.on == mark) {
            return Err("attach at most one further mark".into());
        }
        for first in positions.iter().filter(|p| p.mark == on) {
            if combining(first.on) {
                return Err("attach at most one further mark".into());
            }
            checked = true;
            check_ink(
                design,
                art,
                &[
                    (first.on, Vec2::ZERO),
                    (on, delta(first)),
                    (mark, delta(first) + delta(&position)),
                ],
            )?;
        }
        if !checked {
            return Err("start the stack with a position on a letter".into());
        }
    } else {
        let stack = [(on, Vec2::ZERO), (mark, delta(&position))];
        check_ink(design, art, &stack)?;
        for next in positions.iter().filter(|p| p.on == mark) {
            check_ink(
                design,
                art,
                &[stack[0], stack[1], (next.mark, stack[1].1 + delta(next))],
            )?;
        }
    }
    Ok(position)
}
