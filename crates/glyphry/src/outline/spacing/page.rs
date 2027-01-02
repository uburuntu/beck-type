//! Make a standalone review of a freshly compiled outline project. The
//! browser moves direct glyphs by eye. Only the SDK installs spacing.
use super::{Source, compile, labels::Layout, verify};
use crate::{
    outline::{self, Item, edit},
    project,
};
use base64::{Engine, engine::general_purpose::STANDARD};
use kurbo::PathEl;
use serde_json::json;
use std::{collections::BTreeMap, path::Path};
use ttf_parser::Face;

/// Render a private, self-contained spacing review with the actual TTF.
/// Supply a JSON array of strings, or use objects such as
/// `{"text":"TIME 08:30","guard":true}` for fixed score positions.
/// The HTML includes these labels. The downloaded patch does not.
pub fn page(dir: &Path, samples: Option<&[u8]>) -> Result<String, String> {
    snapshot(dir, samples, None)
}

/// Reopen a proposal including new drawings, pair edits or both. The
/// original outlines and positions remain available for comparison.
/// A downloaded revision carries the drawings forward with any edits.
pub fn review(dir: &Path, samples: Option<&[u8]>, patch: &[u8]) -> Result<String, String> {
    snapshot(dir, samples, Some(patch))
}

fn snapshot(dir: &Path, samples: Option<&[u8]>, patch: Option<&[u8]>) -> Result<String, String> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let fingerprint = source.fingerprint.clone();
    let mut drawings = patch.map(edit::items).transpose()?.unwrap_or_default();
    let super::Baseline {
        mut bytes,
        mut layout,
        added,
        tabular,
    } = super::baseline(
        dir,
        &p,
        &source,
        &drawings,
        super::labels::Input::Editor(samples),
    )?;
    // A redraw keeps the advance. Embed the actual earlier shapes
    // separately so the artist can compare spacing and artwork.
    let mut names = source.design.icon_names.clone();
    let mut pending = BTreeMap::new();
    let mut original_ink = None;
    let mut baseline = String::new();
    if patch.is_some() {
        let plan = edit::Plan::new(dir, &p, source, &drawings)?;
        names = plan.source.design.icon_names.clone();
        pending = plan.pairs;
        let targets = plan
            .edited
            .iter()
            .copied()
            .chain(pending.keys().flat_map(|key| key.chars()));
        for c in targets {
            if !layout.advance.contains_key(&c) {
                return Err(format!(
                    "the spacing page cannot show U+{:04X}. Review the proposed export with preview",
                    c as u32
                ));
            }
        }
        if samples.is_none() {
            layout.include_edits(&bytes, &plan.edited, &pending)?;
        }
        let candidate = compile(&plan.project, &plan.source)?;
        verify(&candidate, &pending)?;
        plan.source.confirm(dir, &p)?;
        drawings.retain(|item| !matches!(item, Item::Spacing(_)));
        if !drawings.is_empty() {
            original_ink = Some(ink(&bytes, layout.advance.keys().copied())?);
            baseline = format!(
                "@font-face{{font-family:Baseline;src:url(data:font/ttf;base64,{}) format('truetype')}}",
                STANDARD.encode(bytes)
            );
            bytes = candidate;
        }
    }
    let Layout {
        forms,
        advance,
        scripts,
        scores,
        pairs,
        labels,
        ..
    } = layout;
    let ink = ink(&bytes, advance.keys().copied())?;
    let data = json!({"forms":forms,"icons":names,"ink":ink,"originalInk":original_ink,"drawings":drawings,"pending":pending,"name":p.family,"tabular":tabular,"added":added,"scripts":scripts,"scores":scores,
        "advance":advance,"kern":pairs,"labels":labels,"upem":1000,"source_sha256":fingerprint});
    Ok(include_str!("page.html")
        .replacen("{{BASELINE}}", &baseline, 1)
        .replacen("{{FONT}}", &STANDARD.encode(bytes), 1)
        .replacen(
            "{{SCRIPT}}",
            concat!(include_str!("gap.js"), "\n", include_str!("ui.js")),
            1,
        )
        .replacen("{{DATA}}", &data.to_string().replace('<', "\\u003c"), 1))
}

// The loupe follows the compiled TrueType curves, including implied
// on-curve points. Keep the same contours available for newly typed text.
type Contours = Vec<Vec<Vec<f64>>>;

fn ink(
    bytes: &[u8],
    characters: impl Iterator<Item = char>,
) -> Result<BTreeMap<char, Contours>, String> {
    let face = Face::parse(bytes, 0).map_err(|_| "invalid spacing font")?;
    let mut result = BTreeMap::new();
    for c in characters.filter(|&c| !c.is_whitespace()) {
        let id = face.glyph_index(c).ok_or("missing spacing glyph")?;
        let mut contours = vec![];
        for path in outline::paths(&face, id) {
            let mut commands = vec![];
            for el in path.elements() {
                commands.push(match el {
                    PathEl::MoveTo(p) | PathEl::LineTo(p) => vec![p.x, p.y],
                    PathEl::QuadTo(q, p) => vec![q.x, q.y, p.x, p.y],
                    PathEl::CurveTo(..) => return Err("expected quadratic contours".into()),
                    PathEl::ClosePath => continue,
                });
            }
            if !commands.is_empty() {
                contours.push(commands);
            }
        }
        result.insert(c, contours);
    }
    Ok(result)
}
