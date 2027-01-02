//! Compile and check the actual source snapshot used by the offline
//! specimens. A TTF left over from an earlier build is ignored.
use super::{Drawing, Item, Source, compile_drawings, edit, source::Design};
use crate::{Project, digest, project, read};
use serde_json::Value;
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

type Check<T> = Result<T, String>;
type Glyphs = BTreeMap<char, Drawing>;

pub(super) fn notice(dir: &Path, project: &Project) -> Check<String> {
    let text = String::from_utf8(read(dir, project.notice_name())?)
        .map_err(|_| "expected a UTF-8 notice")?;
    if digest(text.as_bytes()) != project.notice_sha256 {
        return Err("conflict: the font notice changed".into());
    }
    Ok(text)
}

/// The report never includes the original or proposed font bytes. The
/// self-contained page embeds them together with their notice.
pub struct Specimen {
    pub report: Value,
    pub html: String,
}

pub(super) struct Snapshot {
    original_project: Project,
    pub source: Source,
    pub previous: Option<Glyphs>,
    pub glyphs: Glyphs,
    pub font: Vec<u8>,
    pub notice: String,
    pub edited: BTreeSet<char>,
    pub detached: BTreeSet<char>,
}

impl Snapshot {
    pub fn load(
        dir: &Path,
        patch: Option<&[u8]>,
        cache: &mut super::prepare::PageCache,
    ) -> Check<Self> {
        let project = project(dir)?;
        let source = Source::load(dir, &project)?;
        let previous = if patch.is_some() && !source.design.drawings.0.is_empty() {
            Some(source.drawings()?)
        } else {
            None
        };
        let mut edited = BTreeSet::new();
        let mut detached = BTreeSet::new();
        let (source, glyphs, font) = if let Some(data) = patch {
            let items = edit::items(data)?;
            let plan = edit::Plan::assemble(dir, &project, source, &items, cache)?;
            let glyphs = plan.source.drawings()?;
            let font = compile_drawings(&plan.project, &plan.source.design, &glyphs)?;
            plan.verify(&font)?;
            edited = plan.edited;
            for item in items {
                if let Item::Detach(d) = item {
                    detached.insert(d.detach);
                }
            }
            (plan.source, glyphs, font)
        } else {
            let glyphs = source.drawings()?;
            let font = compile_drawings(&project, &source.design, &glyphs)?;
            (source, glyphs, font)
        };
        let notice = notice(dir, &project)?;
        Ok(Self {
            original_project: project,
            source,
            previous,
            glyphs,
            font,
            notice,
            edited,
            detached,
        })
    }

    pub fn family(&self) -> &str {
        &self.original_project.family
    }

    pub fn original_design(&self) -> Check<Design> {
        Design::load(&self.source.manifest, &self.original_project)
    }

    // The captured manifest still describes the originals.
    pub fn original(&self) -> Check<Option<Vec<u8>>> {
        self.previous
            .as_ref()
            .map(|old| {
                let design = self.original_design()?;
                compile_drawings(&self.original_project, &design, old)
            })
            .transpose()
    }

    pub fn confirm(&self, dir: &Path) -> Check<()> {
        self.source.confirm(dir, &self.original_project)
    }
}

pub(crate) fn html(template: &str, data: &Value) -> String {
    let payload = data
        .to_string()
        .replace('<', "\\u003c")
        .replace('>', "\\u003e")
        .replace('&', "\\u0026");
    template.replacen("@@DATA@@", &payload, 1)
}
