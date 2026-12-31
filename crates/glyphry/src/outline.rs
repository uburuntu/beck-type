//! Editable display lettering. One fixed SVG page per source drawing,
//! including any Unicode characters that share it.
mod contours;
mod geometry;
pub mod icons;
pub mod prepare;
mod proof;
pub mod sheet;
mod source;
pub mod spacing;
mod svg;
mod verify;
pub(crate) use geometry::Drawing;
use serde::Deserialize;
pub(crate) use svg::parse as parse_svg;
pub(crate) use verify::paths;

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

/// Start without mapped drawings. The first proposal chooses every
/// advance, including those of A and zero. Prepare accepts this canvas
/// before any font exists.
pub fn init_empty(dir: &Path, family: &str) -> Result<Value, String> {
    crate::start_with(dir, family, "outline", |stage| {
        let art = stage.join("art");
        std::fs::create_dir(&art).map_err(|_| "cannot create art directory")?;
        write(
            &art,
            "README.md",
            b"Accepted SVG pages live here. Keep this directory with outline.json.\n",
        )?;
        write(stage, "outline.json", include_bytes!("outline/empty.json"))?;
        write(stage, "README.md", include_bytes!("outline/EMPTY.md"))?;
        Ok("Propose your first SVG pages with --add. See README.md for the page and baseline")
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

use crate::{Project, digest, project, python, write};
use serde_json::{Value, json};
use source::Source;
use std::path::Path;

fn compile(p: &Project, source: &Source) -> Result<Vec<u8>, String> {
    compile_drawings(p, &source.design, &source.drawings()?)
}

fn compile_drawings(
    p: &Project,
    d: &source::Design,
    art: &std::collections::BTreeMap<char, Drawing>,
) -> Result<Vec<u8>, String> {
    let payload = serde_json::to_vec(&(
        &p.family,
        &p.copyright,
        d.ascent,
        d.descent(),
        d.cap_height,
        &art,
        d.kern.as_ref().map(|k| &k.0),
    ))
    .unwrap();
    let bytes = python(include_str!("outline/serialize.py"), &payload)?;
    verify::check(p, d, art, &bytes)?;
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

mod edit;
mod manifest;
pub use edit::{
    Addition, Detached, Item, Page as Redraw, Proposal, Request, propose, propose_many,
    propose_set, redraw,
};
pub(crate) use edit::{apply_locked, preview};

#[cfg(test)]
mod tests;
