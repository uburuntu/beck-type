//! Give illustration tools the same paths and positions used by SVG proofs.
use super::{Options, Report, layout};
use crate::path::Path;
use rustybuzz::Face;
use serde::Serialize;
use std::collections::{BTreeMap, btree_map::Entry};
use ttf_parser::GlyphId;

/// The positioned glyphs and their outlines at the same coordinates.
/// The JSON object includes all fields from the inspection report.
#[derive(Debug, Serialize)]
pub struct Drawing {
    #[serde(flatten)]
    pub report: Report,
    /// Keys in JSON are decimal glyph IDs. None is a blank cell.
    pub paths: BTreeMap<u16, Option<String>>,
}

impl Drawing {
    // Diagnostic proofs can include markers for gaps. Callers consuming
    // raw paths need a complete drawing, so paths() checks the report.
    pub(crate) fn for_proof(
        bytes: &[u8],
        text: &str,
        options: Options<'_>,
    ) -> Result<Self, String> {
        if text.is_empty() || text.chars().count() > 256 {
            return Err("expected a single label of 1–256 printable characters".into());
        }
        let data = crate::sfnt(bytes)?;
        let mut face = Face::from_slice(&data, 0).ok_or("invalid sfnt font")?;
        let report = layout(&mut face, bytes, text, options)?;
        let mut paths = BTreeMap::new();
        for g in &report.glyphs {
            let Entry::Vacant(entry) = paths.entry(g.id) else {
                continue;
            };
            if g.id == 0 || g.ink.is_none() {
                entry.insert(None);
                continue;
            }
            let mut path = Path::default();
            if face.outline_glyph(GlyphId(g.id), &mut path).is_none() || path.0.is_empty() {
                return Err("could not draw the complete glyph outline".into());
            }
            entry.insert(Some(path.0));
        }
        Ok(Self { report, paths })
    }
}

/// Return one complete label, preserving visual order and offsets. Place
/// each nonempty path at (x, y_offset) in font units, y increasing upwards.
/// Preserve every advance, including blanks, and treat a cluster as a unit.
/// Use [super::inspect] to diagnose missing glyphs or undrawable outlines.
pub fn paths(bytes: &[u8], text: &str, options: Options<'_>) -> Result<Drawing, String> {
    let drawing = Drawing::for_proof(bytes, text, options)?;
    if drawing.report.shaped_missing || !drawing.report.unrendered.is_empty() {
        return Err("missing glyphs or visible outlines. Check inspect for details".into());
    }
    Ok(drawing)
}

#[cfg(test)]
mod tests {
    use super::*;
    const PIP: &[u8] = include_bytes!("../../../../arcade/pip/revised.ttf");
    #[test]
    fn one_outline_per_id_and_a_blank() {
        let Drawing { report, paths } = paths(PIP, "ОО 00", Options::default()).unwrap();
        assert_eq!(report.glyphs.len(), 5);
        assert_eq!(paths.len(), 3);
        assert!(paths[&report.glyphs[2].id].is_none());
        assert!(report.glyphs[2].advance > 0);
        for g in &report.glyphs {
            assert_eq!(paths[&g.id].is_some(), g.ink.is_some())
        }
    }

    #[test]
    fn only_proofs_get_placeholders() {
        assert!(paths(PIP, "X🪷", Options::default()).is_err());
        let (svg, report) = crate::proof::render(PIP, "X🪷", Options::default()).unwrap();
        assert!(report.shaped_missing && svg.contains("#fa583e"));
        assert!(paths(PIP, &"A".repeat(257), Options::default()).is_err());
    }
}
