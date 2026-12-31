//! Coordinate a style-linked set of independently drawn grid fonts.
//!
//! Each style owns its artwork, including its own links and corrections.
//! Repertoire and project terms belong to the whole family. Builds keep
//! the last accepted export available while a new one is being validated.
mod derive;
pub use derive::{Rule, Rules, derive};
mod edit;
pub use edit::{Proposal, preview, propose};
pub(crate) use edit::{apply_locked, preview_for};
mod output;
mod source;
mod studio;
mod style;
use crate::{Project, project, read};
pub use output::Preview;
use serde_json::{Value, json};
use std::path::Path;
pub(crate) use studio::snapshot as studio_snapshot;
pub(crate) use style::Metadata;
pub use style::Style;

/// Does this project contain multiple cuts?
pub fn is_family(dir: &Path) -> Result<bool, String> {
    Ok(project(dir)?.kind == "family")
}

pub(crate) fn build(dir: &Path, p: &Project) -> Result<Value, String> {
    let data = read(dir, "family.json")?;
    let kit = Preview::compile(p, data, &Default::default())?;
    if read(dir, "family.json")? != kit.source || project(dir)? != *p {
        return Err("conflict: family changed during build".into());
    }
    kit.publish(dir)?;
    Ok(kit.report())
}

pub(crate) fn terminal(dir: &Path, text: &str) -> Result<String, String> {
    let bytes = read(dir, "family.json")?;
    let cuts = source::load(&bytes)?;
    let mut blocks = Vec::new();
    for (style, cut) in cuts {
        let preview = crate::grid::render_tiles(&cut.document.art, text, &cut.spacing)?;
        blocks.push(format!("{}\n{preview}", style.label()));
    }
    Ok(blocks.join("\n\n"))
}

pub(crate) struct Draft {
    pub source: Value,
    pub changes: Value,
    pub readme: String,
}

// A nine-cell capital with space for accents above and descenders below.
// Both slants step one cell right for each four cells up.
fn starter_a(style: Style) -> Value {
    let cap = match style {
        Style::Regular => [
            "..###..", ".##.##.", ".#...#.", "##...##", "#.....#", "#######", "#.....#", "#.....#",
            "##...##",
        ],
        Style::Bold => [
            "..####..", ".######.", ".##..##.", "###..###", "##....##", "########", "########",
            "##....##", "###..###",
        ],
        Style::Italic => [
            "....###..",
            "...##.##.",
            "..##...#.",
            ".##....#.",
            ".#.....#.",
            ".#######.",
            ".#....##.",
            "##....#..",
            "##...##..",
        ],
        Style::BoldItalic => [
            "....####..",
            "...######.",
            "..###..##.",
            ".###...##.",
            ".##....##.",
            ".########.",
            ".########.",
            "###...##..",
            "###..###..",
        ],
    };
    let blank = ".".repeat(cap[0].len());
    let mut rows = [blank.as_str(); 16];
    rows[3..12].copy_from_slice(&cap);
    json!({"A":rows})
}

/// Start a private project with a blank space in each cut. The example A
/// in changes.json stays separate until the artist proposes and applies it.
/// The italic examples follow the default slope of [1, 4] in family.json.
pub fn init(dir: &Path, family: &str, styles: &[Style]) -> Result<Value, String> {
    use std::collections::BTreeMap;
    let mut cuts = BTreeMap::new();
    let mut changes = BTreeMap::new();
    for &style in styles {
        let mut cut = json!({"art":{" ":vec!["...";16]}});
        if style.italic() {
            cut["slope"] = json!([1, 4]);
        }
        if cuts.insert(style, cut).is_some() {
            return Err("duplicate style".into());
        }
        changes.insert(style, starter_a(style));
    }
    source::repertoire(&cuts)?;
    let names = cuts
        .keys()
        .map(|style| format!("`{style:?}`"))
        .collect::<Vec<_>>()
        .join(", ");
    let draft = Draft {
        source: json!(cuts),
        changes: json!(changes),
        readme: include_str!("family/DRAFT.md").replace("{{styles}}", &names),
    };
    crate::start(dir, family, Some(draft))
}

impl Preview {
    /// Draw all cuts at three sizes in a single SVG. The labels name the
    /// styles. The sample appears only as outlines from the proposed fonts.
    pub fn proof(
        &self,
        text: &str,
        options: crate::label::Options<'_>,
    ) -> Result<(String, Value), String> {
        use std::fmt::Write;
        let mut report = self.report();
        let mut body = String::new();
        let mut width = 160;
        let mut height = 0;
        for (&style, font) in &self.fonts {
            let (svg, sample, w, h) =
                crate::proof::panel(font, text, options.clone(), &format!("{style:?}-"))?;
            report["styles"][format!("{style:?}")]["sample"] = serde_json::json!(sample);
            width = width.max(w);
            let baseline = height + 25;
            height += 36;
            write!(body,r##"<text x="16" y="{baseline}" font-family="sans-serif" font-size="16" fill="#fff7df">{}</text><g transform="translate(0 {height})">{svg}</g>"##,style.label()).unwrap();
            height += h;
        }
        let svg = format!(
            r##"<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="{width}" height="{height}" fill="#183038"/>{body}</svg>"##
        );
        Ok((svg, report))
    }
}
