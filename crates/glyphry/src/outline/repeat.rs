//! Alternate every second letter in a run using contextual substitution.
//! Alternate pages stay in the manifest, outside the character map, and
//! travel with a normal editable handoff.
use super::{Drawing, Item, Source, edit, manifest, source::Design, spacing, svg};
use crate::project;
use kurbo::{Shape, Vec2};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};
use unicode_script::{Script, UnicodeScript};
type Check<T> = Result<T, String>;
type Art = BTreeMap<char, Drawing>;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields, untagged)]
pub enum Edit {
    Draw { letter: char, svg: String },
    Remove { remove: char },
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Change {
    pub source_sha256: String,
    pub repeats: Vec<Edit>,
}

impl Change {
    pub(super) fn revise(
        &self,
        source: &Source,
        data: &[u8],
        edited: &mut BTreeSet<char>,
    ) -> Check<Vec<u8>> {
        if self.source_sha256 != source.fingerprint {
            return Err("conflict: redraw repeats against the current source".into());
        }
        if self.repeats.is_empty() {
            return Err("expected a repeat drawing or removal".into());
        }
        let mut pages = source
            .design
            .repeats
            .as_ref()
            .map(|r| r.0.clone())
            .unwrap_or_default();
        let mut seen = BTreeSet::new();
        for item in &self.repeats {
            let c = match item {
                Edit::Draw { letter, svg } => {
                    if pages.get(letter) == Some(svg) {
                        return Err(format!("unchanged repeat drawing for {letter}"));
                    }
                    pages.insert(*letter, svg.clone());
                    *letter
                }
                Edit::Remove { remove } => {
                    pages
                        .remove(remove)
                        .ok_or_else(|| format!("no repeat drawing for {remove}"))?;
                    *remove
                }
            };
            if !seen.insert(c) {
                return Err(format!("change the repeat drawing for {c} only once"));
            }
            edited.insert(c);
        }
        manifest::put(data, "repeats", &pages)
    }
}

/// Propose alternate artwork with optional pending base drawings or pair
/// edits. No input files are modified.
pub fn propose(dir: &Path, repeats: Vec<Edit>, pending: Option<&[u8]>) -> Check<Vec<Item>> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let mut items = pending.map(edit::items).transpose()?.unwrap_or_default();
    items.push(Item::Repeat(Change {
        source_sha256: source.fingerprint.clone(),
        repeats,
    }));
    let plan = edit::Plan::new(dir, &p, source, &items)?;
    let font = super::compile(&plan.project, &plan.source)?;
    plan.verify(&font)?;
    plan.source.confirm(dir, &p)?;
    Ok(items)
}

/// Retrieve the accepted alternate, preserving its exact SVG source.
pub fn original(dir: &Path, c: char) -> Check<String> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let svg = source
        .design
        .repeats
        .as_ref()
        .and_then(|r| r.0.get(&c))
        .ok_or_else(|| format!("no repeat drawing for {c}"))?;
    svg::parse(&source.design.page, svg)?;
    source.confirm(dir, &p)?;
    Ok(svg.clone())
}

pub(super) fn drawings(d: &Design, art: &Art) -> Check<Art> {
    let mut result = Art::new();
    let Some(records) = &d.repeats else {
        return Ok(result);
    };
    if art.len() + records.0.len() + 1 > 65535 {
        return Err("too many glyphs for a TrueType font".into());
    }
    for (&c, page) in &records.0 {
        let normal = art
            .get(&c)
            .ok_or_else(|| format!("unmapped repeat letter {c}"))?;
        if page.len() > 256 * 1024
            || !c.is_alphabetic()
            || !matches!(c.script(), Script::Latin | Script::Greek | Script::Cyrillic)
            || d.attachments.iter().any(|p| p.on == c || p.mark == c)
        {
            return Err(format!(
                "repeat {c} needs a Latin, Greek or Cyrillic letter without anchor rules and an SVG up to 256 KiB"
            ));
        }
        let alternate = svg::parse(&d.page, page).map_err(|e| format!("repeat {c}: {e}"))?;
        if alternate.width != normal.width {
            return Err(format!(
                "repeat {c} advance {} must match {}",
                alternate.width, normal.width
            ));
        }
        if alternate.paths == normal.paths {
            return Err(format!("repeat {c} needs visibly different ink"));
        }
        if alternate.paths.iter().any(|p| {
            let b = p.bounding_box();
            b.y0 < f64::from(d.descent()) - 1e-6 || b.y1 > f64::from(d.ascent) + 1e-6
        }) {
            return Err(format!("repeat {c} exceeds the project line"));
        }
        result.insert(c, alternate);
    }
    Ok(result)
}

pub(super) fn verify(d: &Design, art: &Art, alts: &Art, bytes: &[u8]) -> Check<()> {
    if alts.is_empty() {
        return Ok(());
    }
    let face = rustybuzz::Face::from_slice(bytes, 0).ok_or("invalid repeat font")?;
    let mut tests = BTreeSet::new();
    for &c in alts.keys() {
        tests.insert(c.to_string().repeat(5));
        tests.insert(format!("{c}{c} {c}"));
    }
    for pair in d.kern.iter().flat_map(|k| k.0.keys()) {
        let mut it = pair.chars();
        let (a, b) = (it.next().unwrap(), it.next().unwrap());
        if alts.contains_key(&a) || alts.contains_key(&b) {
            tests.insert(format!("{a}{a}{b}{b}"));
        }
    }
    for text in tests {
        let shape = |features: &[rustybuzz::Feature]| {
            let mut buf = rustybuzz::UnicodeBuffer::new();
            buf.push_str(&text);
            buf.guess_segment_properties();
            rustybuzz::shape(&face, features, buf)
        };
        let off = shape(&[rustybuzz::Feature::new(
            ttf_parser::Tag::from_bytes(b"calt"),
            0,
            ..,
        )]);
        let on = shape(&[]);
        if on.len() != text.chars().count() || off.len() != on.len() {
            return Err(format!("unexpected substitution in {text:?}"));
        }
        let mut prior = None;
        let mut odd = false;
        for (i, c) in text.chars().enumerate() {
            let id = ttf_parser::GlyphId(on.glyph_infos()[i].glyph_id as u16);
            let default = face.glyph_index(c).ok_or("missing repeat base")?;
            odd = prior != Some(c) || !odd;
            let alt = (!odd).then(|| alts.get(&c)).flatten();
            let ink = alt.unwrap_or(&art[&c]);
            let (a, b) = (&on.glyph_positions()[i], &off.glyph_positions()[i]);
            if off.glyph_infos()[i].glyph_id != u32::from(default.0)
                || (id != default) != alt.is_some()
                || super::paths(&face, id) != ink.paths
                || face.glyph_hor_advance(id) != Some(ink.width)
                || a.x_advance != b.x_advance
                || a.x_offset != b.x_offset
                || a.y_offset != b.y_offset
                || on.glyph_infos()[i].cluster != off.glyph_infos()[i].cluster
            {
                return Err(format!(
                    "repeat substitution or spacing changed unexpectedly for {c} in {text:?}"
                ));
            }
            if let Some(left) = prior
                && !c.is_whitespace()
                && !left.is_whitespace()
            {
                let prev = &on.glyph_infos()[i - 1];
                let previous = if prev.glyph_id == u32::from(face.glyph_index(left).unwrap().0) {
                    &art[&left]
                } else {
                    &alts[&left]
                };
                let shift = Vec2::new(f64::from(on.glyph_positions()[i - 1].x_advance), 0.);
                if (alt.is_some() || previous.paths != art[&left].paths)
                    && !spacing::detached(previous, ink, shift)
                    && spacing::detached(&art[&left], &art[&c], shift)
                {
                    return Err(format!(
                        "repeat drawing introduces contact at {left}{c}. Adjust the ink or review that pair together"
                    ));
                }
            }
            prior = Some(c);
        }
    }
    Ok(())
}
