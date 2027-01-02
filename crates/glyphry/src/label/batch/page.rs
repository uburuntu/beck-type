//! Optional private inspection surface. Collect from the same shaped runs
//! as the public report, including the exact variation instance.
use super::{Batch, Options, Report};
use crate::path::Path;
use base64::{Engine, engine::general_purpose::STANDARD};
use serde::Serialize;
use std::collections::{BTreeMap, btree_map::Entry};
use ttf_parser::{Face, GlyphId, name_id};

const LARGE: &str = "choose a smaller inspection proof or omit --proof";

#[derive(Serialize)]
struct Line {
    text: String,
    // Glyph ID, positioned origins, advance, logical UTF-8 cluster.
    glyphs: Vec<(u16, i64, i32, i32, usize, usize)>,
}

#[derive(Default, Serialize)]
pub(super) struct Sheet {
    family: String,
    paths: BTreeMap<u16, String>,
    lines: Vec<Vec<Line>>,
    #[serde(skip)]
    glyph_count: usize,
    #[serde(skip)]
    path_bytes: usize,
}

impl Sheet {
    pub(super) fn push(
        &mut self,
        face: &Face<'_>,
        text: &str,
        report: &Report,
        first: bool,
    ) -> Result<(), String> {
        if first {
            if self.lines.is_empty() {
                self.family = face
                    .names()
                    .into_iter()
                    .filter(|n| n.name_id == name_id::FAMILY)
                    .find_map(|n| n.to_string())
                    .unwrap_or_else(|| "Unnamed font".into());
            }
            self.lines.push(vec![]);
        }
        self.glyph_count += report.glyphs.len();
        if self.glyph_count > 150_000 {
            return Err(LARGE.into());
        }
        let mut glyphs = Vec::new();
        for g in &report.glyphs {
            if g.id != 0
                && g.ink.is_some()
                && let Entry::Vacant(entry) = self.paths.entry(g.id)
            {
                let mut path = Path::default();
                face.outline_glyph(GlyphId(g.id), &mut path)
                    .ok_or("could not read inspection outline")?;
                self.path_bytes += path.0.len();
                if self.path_bytes > 16 * 1024 * 1024 {
                    return Err(LARGE.into());
                }
                entry.insert(path.0);
            }
            glyphs.push((g.id, g.x, g.y_offset, g.advance, g.byte, g.byte_end));
        }
        self.lines.last_mut().unwrap().push(Line {
            text: text.into(),
            glyphs,
        });
        Ok(())
    }
}

/// Return the ordinary inspection report and a private offline HTML proof.
/// Only the HTML includes the submitted labels, paths and embedded font.
pub fn proof(
    bytes: &[u8],
    samples: &[u8],
    options: Options<'_>,
) -> Result<(Batch, String), String> {
    let mut sheet = Sheet::default();
    let data = crate::sfnt(bytes)?;
    if data.len() > 16 * 1024 * 1024 || data.starts_with(b"ttcf") {
        return Err("choose one individual font up to 16 MiB decoded or omit --proof".into());
    }
    let report = super::collect(bytes, &data, samples, options, Some(&mut sheet))?;
    let model =
        serde_json::to_string(&(&report, sheet)).map_err(|_| "cannot encode inspection proof")?;
    if model.len() > 32 * 1024 * 1024 {
        return Err(LARGE.into());
    }
    let html = include_str!("page.html")
        .replacen("{{FONT}}", &STANDARD.encode(data), 1)
        .replacen("{{SCRIPT}}", include_str!("page.js"), 1)
        .replacen("{{DATA}}", &model.replace('<', "\\u003c"), 1);
    Ok((report, html))
}
