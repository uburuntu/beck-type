//! Editable display lettering. One fixed SVG page per source drawing,
//! including any Unicode characters that share it.
mod contours;
mod geometry;
mod source;
mod svg;
mod verify;
use serde::{Deserialize, Serialize};

/// Create a private editable project, with sample drawings for A and 0.
pub fn init(dir: &Path, family: &str) -> Result<Value, String> {
    crate::start_with(dir, family, "outline", |stage| {
        let art = stage.join("art");
        std::fs::create_dir(&art).map_err(|_| "cannot create art directory")?;
        write(&art, "A.svg", include_bytes!("outline/A.svg"))?;
        write(&art, "zero.svg", include_bytes!("outline/zero.svg"))?;
        write(stage, "diamond.svg", include_bytes!("outline/diamond.svg"))?;
        write(stage, "outline.json", include_bytes!("outline/draft.json"))?;
        write(stage, "README.md", include_bytes!("outline/DRAFT.md"))?;
        Ok("Build and preview the sample, then follow README.md to draw your own letters")
    })
}

/// Distinguish outline artwork from grid rows for the propose command.
pub fn is_outline(dir: &Path) -> Result<bool, String> {
    Ok(project(dir)?.kind == "outline")
}

/// Vertical coordinates in a 1000 units-per-em design. SVG y increases down.
#[derive(Debug, Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Page {
    pub top: i16,
    pub height: u16,
    pub baseline: i16,
}

/// Check one drawing without the compiler. Return its advance, left bearing
/// and the number of closed contours after conversion to TrueType points.
pub fn measure(page: Page, source: &str) -> Result<(u16, i16, usize), String> {
    let d = svg::parse(&page, source)?;
    Ok((d.width, d.left, d.paths.len()))
}

use crate::{Project, digest, parse, project, python, revision::Preview, write};
use serde_json::{Value, json};
use source::Source;
use std::path::Path;

fn compile(p: &Project, source: &Source) -> Result<Vec<u8>, String> {
    let art = source.drawings()?;
    let d = &source.design;
    let payload = serde_json::to_vec(&(
        &p.family,
        &p.copyright,
        d.ascent,
        d.cap_height,
        &art,
        d.kern.as_ref().map(|k| &k.0),
    ))
    .unwrap();
    let bytes = python(include_str!("outline/serialize.py"), &payload)?;
    verify::check(p, d, &art, &bytes)?;
    Ok(bytes)
}

pub(crate) fn build(dir: &Path, p: &Project) -> Result<Value, String> {
    let source = Source::load(dir, p)?;
    let bytes = compile(p, &source)?;
    source.confirm(dir, p)?;
    let file = format!("{}.ttf", p.family.replace(' ', ""));
    write(dir, &file, &bytes)?;
    Ok(json!({"file":file,"sha256":digest(&bytes),"bytes":bytes.len()}))
}

/// Replace one source file, naming every character that uses it. A proposal
/// pins the project settings, manifest and all mapped originals.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Proposal {
    pub family: String,
    pub source_sha256: String,
    pub group: String,
    pub svg: String,
}

impl Source {
    fn target(&self, group: &str, svg: &str) -> Result<String, String> {
        let groups = &self.design.drawings.0;
        let Some(name) = groups.get(group) else {
            if let Some(shared) = groups.keys().find(|k| group.chars().any(|c| k.contains(c))) {
                let codes = shared
                    .chars()
                    .map(|c| format!("U+{:04X}", c as u32))
                    .collect::<Vec<_>>()
                    .join(", ");
                return Err(format!(
                    "name the whole group {shared} ({codes}) exactly as in outline.json"
                ));
            }
            return Err("choose an existing drawing from outline.json".into());
        };
        let before = &self.files[name];
        if measure(self.design.page, before)?.0 != measure(self.design.page, svg)?.0 {
            return Err(format!(
                "edit would change the advance of {group}. Keep the original page width"
            ));
        }
        if before == svg {
            return Err("the proposed SVG matches the existing drawing".into());
        }
        Ok(name.clone())
    }
}

/// Check the replacement and capture the source state without writing a file.
pub fn propose(dir: &Path, group: &str, bytes: &[u8]) -> Result<Proposal, String> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let svg = std::str::from_utf8(bytes).map_err(|_| "expected UTF-8 SVG data")?;
    source.target(group, svg)?;
    Ok(Proposal {
        family: p.family,
        source_sha256: source.fingerprint,
        group: group.into(),
        svg: svg.into(),
    })
}

struct Pending {
    name: String,
    original: String,
    preview: Preview,
}

fn prepare(dir: &Path, p: &Project, data: &[u8]) -> Result<Pending, String> {
    let patch: Proposal = parse(data, "outline proposal")?;
    let mut source = Source::load(dir, p)?;
    if patch.family != p.family || patch.source_sha256 != source.fingerprint {
        return Err("conflict: outline inputs changed since proposal".into());
    }
    let name = source.target(&patch.group, &patch.svg)?;
    let original = std::mem::replace(source.files.get_mut(&name).unwrap(), patch.svg);
    let font = compile(p, &source)?;
    source.confirm(dir, p)?;
    let total = source
        .design
        .drawings
        .0
        .keys()
        .map(|s| s.chars().count())
        .sum::<usize>()
        + 1;
    let preview = Preview {
        font,
        source: source.files.remove(&name).unwrap().into_bytes(),
        file: format!("{}.ttf", p.family.replace(' ', "")),
        edited: patch.group.chars().collect(),
        protected: total - patch.group.chars().count(),
    };
    Ok(Pending {
        name,
        original,
        preview,
    })
}

pub(crate) fn preview(dir: &Path, p: &Project, data: &[u8]) -> Result<Preview, String> {
    Ok(prepare(dir, p, data)?.preview)
}

pub(crate) fn apply_locked(dir: &Path, p: &Project, data: &[u8]) -> Result<Value, String> {
    let pending = prepare(dir, p, data)?;
    crate::revision::install(
        dir,
        &dir.join("art"),
        &pending.name,
        pending.original.as_bytes(),
        &pending.preview,
    )
}

#[cfg(test)]
mod tests;
