//! A shared drawing stays in place. Only the chosen member moves to a new file.
use super::{Project, Source};
use crate::project;
use serde::{Deserialize, Serialize};
use std::{collections::BTreeSet, fs, path::Path};

/// An independent copy for one character, with a reserved name checked again
/// before apply. The rest of the group continues to use the original page.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Detached {
    pub family: String,
    pub source_sha256: String,
    pub detach: char,
    pub from: String,
    pub file: String,
    pub svg: String,
}

/// The artist's actual page, preserving all formatting and metadata.
pub struct Page {
    pub group: String,
    pub file: String,
    pub svg: String,
    pub width: u16,
    pub baseline: i16,
    pub height: u16,
}

fn mapping(source: &Source, c: char) -> Result<(&String, &String), String> {
    source
        .design
        .drawings
        .0
        .iter()
        .find(|(group, _)| group.contains(c))
        .ok_or_else(|| format!("no source drawing for U+{:04X}", c as u32))
}

/// Locate a character even if the artwork is shared. Editing the returned
/// SVG has no effect on the source until a proposal is installed.
pub fn redraw(dir: &Path, c: char) -> Result<Page, String> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let (group, name) = mapping(&source, c)?;
    let svg = source.files[name].clone();
    let page = source.design.page;
    Ok(Page {
        group: group.clone(),
        file: name.clone(),
        width: source.design.drawing(group, &svg)?.width,
        baseline: page.baseline,
        height: page.height,
        svg,
    })
}

pub(super) fn available(dir: &Path, c: char) -> Result<String, String> {
    let mut taken = BTreeSet::new();
    for entry in fs::read_dir(dir.join("art")).map_err(|_| "cannot list artwork")? {
        let name = entry.map_err(|_| "cannot list artwork")?.file_name();
        taken.insert(name.to_string_lossy().to_ascii_lowercase());
    }
    let stem = format!("u{:04X}", c as u32);
    let mut candidate = format!("{stem}.svg");
    let mut index = 2;
    while taken.contains(&candidate.to_ascii_lowercase()) {
        candidate = format!("{stem}-{index}.svg");
        index += 1;
    }
    Ok(candidate)
}

impl Detached {
    pub(super) fn new(
        dir: &Path,
        p: &Project,
        source: &Source,
        c: char,
        svg: &str,
    ) -> Result<Self, String> {
        let (from, _) = mapping(source, c)?;
        Ok(Self {
            family: p.family.clone(),
            source_sha256: source.fingerprint.clone(),
            detach: c,
            from: from.clone(),
            file: available(dir, c)?,
            svg: svg.to_string(),
        })
    }
    pub(super) fn check(&self, dir: &Path, p: &Project, source: &Source) -> Result<(), String> {
        let (from, file) = mapping(source, self.detach)?;
        if p.family != self.family || self.source_sha256 != source.fingerprint || *from != self.from
        {
            return Err(
                "conflict: the group or source changed. Propose the detached drawing again".into(),
            );
        }
        if from.chars().count() < 2 {
            return Err(
                "this character already has its own drawing. Propose without --detach".into(),
            );
        }
        // Never take an arbitrary destination from a patch, even if it is
        // valid SVG. A new hand drawing might now occupy an unused name.
        if self.file != available(dir, self.detach)? {
            return Err(
                "conflict: destination for the detached drawing changed. Propose again".into(),
            );
        }
        source.check_width(file, &self.svg, &self.detach.to_string())
    }
}
