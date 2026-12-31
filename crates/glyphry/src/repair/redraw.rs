//! Recut an independent glyph in a static TrueType repair. Preserve the
//! original slot, advance, side bearing, control bounds and layout tables.
mod edit;
mod page;
pub use edit::{Proposal, propose};
pub use page::{Sheet, export};

use crate::{
    compare,
    outline::{self, Drawing, Page},
};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use ttf_parser::{Face, GlyphId};

/// Full, editable Plain SVG. Stored as a UTF-8 string inside additions.json.
#[derive(Deserialize, Serialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Edit {
    pub character: char,
    pub svg: String,
}

pub(crate) fn source_face(source: &[u8]) -> Result<Face<'_>, String> {
    let face = Face::parse(source, 0).map_err(|_| "invalid TrueType source")?;
    if source.starts_with(b"ttcf")
        || face.tables().glyf.is_none()
        || face.is_variable()
        || face
            .raw_face()
            .table(ttf_parser::Tag::from_bytes(b"fvar"))
            .is_some()
    {
        return Err("redraw requires a static, single-face TrueType source. Use the exported Regular TTF for a variable project".into());
    }
    Ok(face)
}

fn page(face: &Face<'_>) -> Result<Page, String> {
    let h = face.tables().hhea;
    let height = i32::from(h.ascender) - i32::from(h.descender);
    if !(1..=4000).contains(&height) {
        return Err("the font's horizontal header needs a page height from 1 to 4000".into());
    }
    Ok(Page {
        top: 0,
        height: height as u16,
        baseline: h.ascender,
    })
}

fn target(face: &Face<'_>, c: char) -> Result<GlyphId, String> {
    face.glyph_index(c).ok_or_else(|| {
        format!(
            "choose an existing source character. U+{:04X} is missing from base.ttf",
            c as u32
        )
    })
}

fn adapter(input: &[u8], drawings: &impl Serialize) -> Result<Vec<u8>, String> {
    let mut request = serde_json::to_vec(drawings).unwrap();
    request.push(b'\n');
    request.extend_from_slice(input);
    let result = crate::python(include_str!("redraw.py"), &request)?;
    if result.starts_with(b"{") {
        #[derive(Deserialize)]
        struct Diagnostic {
            error: String,
        }
        let diagnostic: Diagnostic = crate::parse(&result, "redraw diagnostic")?;
        return Err(diagnostic.error);
    }
    Ok(result)
}

// Read all original mappings from the pinned input. In particular, a copy
// added by an earlier repair is never eligible for a source redraw.
pub(super) fn compile(original: &[u8], base: Vec<u8>, edits: &[Edit]) -> Result<Vec<u8>, String> {
    let face = source_face(original)?;
    if edits.is_empty() {
        return Ok(base);
    }
    let page = page(&face)?;
    let mut drawings = BTreeMap::new();
    for edit in edits {
        let c = edit.character;
        let id = target(&face, c)?;
        let drawing =
            outline::parse_svg(&page, &edit.svg).map_err(|e| format!("U+{:04X} {e}", c as u32))?;
        if face.glyph_hor_advance(id) != Some(drawing.width)
            || face.glyph_hor_side_bearing(id) != Some(drawing.left)
        {
            return Err(format!(
                "U+{:04X} must keep the original advance and left bearing",
                c as u32
            ));
        }
        if drawings.insert(c, drawing).is_some() {
            return Err(format!("duplicate redraw of U+{:04X}", c as u32));
        }
    }
    let output = adapter(&base, &drawings)?;
    verify(&base, &output, &drawings)?;
    Ok(output)
}

fn verify(base: &[u8], output: &[u8], drawings: &BTreeMap<char, Drawing>) -> Result<(), String> {
    let before = source_face(base)?;
    let after = source_face(output)?;
    let mut edited = BTreeSet::new();
    for (&c, drawing) in drawings {
        let id = target(&before, c)?;
        edited.insert(id);
        if target(&after, c)? != id
            || before.glyph_bounding_box(id) != after.glyph_bounding_box(id)
            || outline::paths(&after, id) != drawing.paths
        {
            return Err(format!(
                "unexpected glyph ID, control bounds or outline after redrawing U+{:04X}",
                c as u32
            ));
        }
    }
    let delta = compare::fonts(base, output)?;
    let mut changes = delta.changes;
    changes.redrawn.retain(|c| !drawings.contains_key(c));
    if changes != compare::Changes::default() || delta.line_metrics.is_some() {
        return Err("redraw changed an unrelated drawing, mapping or metric".into());
    }
    protect(&before, &after, &edited)
}

// The same invariants apply between two accepted builds of a static face
// and between two exports of the same web selection.
pub(crate) fn protect(
    before: &Face<'_>,
    after: &Face<'_>,
    edited: &BTreeSet<GlyphId>,
) -> Result<(), String> {
    verify_slots(before, after, edited)?;
    // Only the packed drawings, offsets, maxima and font checksum can change.
    let a = before.raw_face();
    let b = after.raw_face();
    if a.table_records.len() != b.table_records.len() {
        return Err("redraw changed the number of font tables".into());
    }
    for record in a.table_records {
        let tag = record.tag;
        let old = a.table(tag).ok_or("missing source table")?;
        let new = b.table(tag).ok_or("missing table after redraw")?;
        let same = match &tag.to_bytes() {
            b"glyf" | b"loca" => true,
            // maxPoints and maxContours may grow for a more detailed drawing.
            b"maxp" => {
                old.len() >= 10 && new.len() >= 10 && old[..6] == new[..6] && old[10..] == new[10..]
            }
            // The loca offsets can grow beyond the short format.
            b"head" => old[..8] == new[..8] && old[12..50] == new[12..50] && old[52..] == new[52..],
            _ => old == new,
        };
        if !same {
            return Err(format!("unexpected change to {tag} after redraw"));
        }
    }
    Ok(())
}

// compare::fonts covers direct mappings. Compare packed records as well to
// protect unmapped alternates, instructions, components and glyph order.
fn verify_slots(
    before: &Face<'_>,
    after: &Face<'_>,
    edited: &BTreeSet<GlyphId>,
) -> Result<(), String> {
    fn slots<'a>(face: &Face<'a>) -> Result<Vec<&'a [u8]>, String> {
        use ttf_parser::{Tag, loca};
        let raw = face.raw_face();
        let glyf = raw.table(Tag::from_bytes(b"glyf")).ok_or("missing glyf")?;
        let entries = loca::Table::parse(
            face.tables().maxp.number_of_glyphs,
            face.tables().head.index_to_location_format,
            raw.table(Tag::from_bytes(b"loca")).ok_or("missing loca")?,
        )
        .ok_or("invalid loca")?;
        (0..face.number_of_glyphs())
            .map(|i| {
                let range = entries.glyph_range(GlyphId(i)).unwrap_or_default();
                glyf.get(range).ok_or_else(|| "invalid glyph offset".into())
            })
            .collect()
    }
    let old = slots(before)?;
    let new = slots(after)?;
    if old.len() != new.len()
        || old
            .iter()
            .zip(new)
            .enumerate()
            .any(|(i, (a, b))| !edited.contains(&GlyphId(i as u16)) && *a != b)
    {
        return Err("redraw would change a protected glyph record".into());
    }
    Ok(())
}

pub(super) use edit::prepare;

#[cfg(test)]
mod tests;
