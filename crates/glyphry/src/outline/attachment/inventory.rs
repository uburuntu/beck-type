//! Connect geometric warnings to the actual editable mark positions. Do
//! not infer absent drawings or anchors from code points in isolation.
use super::{Check, Extension, Group, Source, combining, edit, project};
use crate::label::batch::{self, Rendering};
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
                });
                pair.labels.insert(i + 1);
                if m.needs_review() {
                    pair.review.insert(i + 1);
                }
            }
        }
    }
    let pairs = pairs.into_values().collect::<Vec<_>>();
    let mut groups = BTreeMap::<(bool, char), String>::new();
    for pair in &pairs {
        if !pair.seated && !pair.review.is_empty() && pair.on != pair.mark && combining(pair.mark) {
            groups
                .entry((combining(pair.on), pair.mark))
                .or_default()
                .push(pair.on);
        }
    }
    let extend = groups
        .into_iter()
        .map(|((_, mark), on)| Group {
            on,
            marks: mark.to_string(),
            gap: 35,
            shift: 0,
        })
        .collect();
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
