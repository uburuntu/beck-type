//! Make a standalone review of a freshly compiled outline project. The
//! browser moves direct glyphs by eye. Only the SDK installs spacing.
use super::{Source, compile, labels::Layout, prepare};
use crate::{outline, project};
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

/// Reopen the changed pairs from a saved proposal. The page compares
/// them with the unchanged source. Supply the labels separately.
pub fn review(dir: &Path, samples: Option<&[u8]>, patch: &[u8]) -> Result<String, String> {
    snapshot(dir, samples, Some(patch))
}

fn snapshot(dir: &Path, samples: Option<&[u8]>, patch: Option<&[u8]>) -> Result<String, String> {
    let p = project(dir)?;
    let mut source = Source::load(dir, &p)?;
    let bytes = compile(&p, &source)?;
    source.confirm(dir, &p)?;
    let Layout {
        advance,
        scripts,
        scores,
        pairs,
        labels,
        ..
    } = Layout::load(&source, &p, &bytes, samples)?;
    let pending = if let Some(patch) = patch {
        let proposal = crate::parse(patch, "spacing proposal")?;
        let changes = prepare(&mut source, &p, proposal)?.pairs;
        if changes
            .keys()
            .any(|key| !key.chars().all(|c| advance.contains_key(&c)))
        {
            return Err("the spacing page cannot show every proposed character".into());
        }
        source.confirm(dir, &p)?;
        changes
    } else {
        BTreeMap::new()
    };
    let ink = ink(&bytes, advance.keys().copied())?;
    let data = json!({"ink":ink,"pending":pending,"name":p.family,"tabular":p.tabular,"scripts":scripts,"scores":scores,
        "advance":advance,"kern":pairs,"labels":labels,"upem":1000,"source_sha256":source.fingerprint});
    Ok(include_str!("page.html")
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
    for c in characters.filter(|&c| c != ' ') {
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
