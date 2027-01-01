//! Position real nonspacing glyphs on letters and on other marks.
//! Coordinates are in font units, y up. No user-supplied feature code
//! crosses the serialization boundary.
use super::{Drawing, Item, Source, edit, manifest, source::Design, spacing};
use crate::{Project, parse, project};
use kurbo::Vec2;
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};
use unicode_properties::{GeneralCategory, UnicodeGeneralCategory};
use unicode_script::{Script, UnicodeScript};

type Check<T> = Result<T, String>;

/// One anchor on a combining mark and its matching seat on a host.
#[derive(Clone, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Position {
    pub mark: char,
    pub anchor: [i16; 2],
    pub on: char,
    pub at: [i16; 2],
}

/// An explicit replacement for all mark positions. Empty positions
/// restore the ordinary advance of each former mark drawing.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Change {
    pub source_sha256: String,
    pub attachments: Vec<Position>,
}

/// Check a complete set of anchors, optionally together with new drawings.
/// The same proposal is accepted by preview, sketch --review and apply.
pub fn propose(dir: &Path, recipe: &[u8], pending: Option<&[u8]>) -> Check<Vec<Item>> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let mut items = pending.map(edit::items).transpose()?.unwrap_or_default();
    let attachments = parse(recipe, "attachment positions")?;
    items.push(Item::Attachment(Change {
        source_sha256: source.fingerprint.clone(),
        attachments,
    }));
    let plan = edit::Plan::new(dir, &p, source, &items)?;
    let font = super::compile(&plan.project, &plan.source)?;
    plan.verify(&font)?;
    plan.source.confirm(dir, &p)?;
    Ok(items)
}

impl Change {
    pub(super) fn revise(&self, source: &Source, data: &[u8]) -> Check<Vec<u8>> {
        if source.fingerprint != self.source_sha256 {
            return Err(
                "conflict: outline inputs changed. Recreate the attachment proposal".into(),
            );
        }
        if self.attachments == source.design.attachments {
            return Err("unchanged attachment positions".into());
        }
        manifest::put(data, "attachments", &self.attachments)
    }
}

fn combining(c: char) -> bool {
    c.general_category() == GeneralCategory::NonspacingMark
        && crate::label::visible(c)
        && unicode_normalization::char::canonical_combining_class(c) > 0
}

impl Design {
    pub(super) fn attached(&self, c: char) -> bool {
        self.attachments.iter().any(|a| a.mark == c)
    }
    pub(super) fn check_attachments(&self, all: &BTreeSet<char>, p: &Project) -> Check<()> {
        let rules = &self.attachments;
        if rules.len() > 2048 {
            return Err("use at most 2048 mark positions".into());
        }
        let mut seen = BTreeSet::new();
        let mut anchors = BTreeMap::new();
        let mut total = 0;
        for a in rules {
            let (m, c) = (a.mark, a.on);
            if !combining(m)
                || !all.contains(&m)
                || p.tabular.contains(m)
                || self
                    .kern
                    .as_ref()
                    .is_some_and(|k| k.0.keys().any(|pair| pair.contains(m)))
            {
                return Err(format!(
                    "U+{:04X} must be a mapped nonspacing mark outside tabular groups and kerning",
                    m as u32
                ));
            }
            if !all.contains(&c)
                || c == m
                || !(combining(c)
                    || c.is_alphabetic()
                        && matches!(c.script(), Script::Latin | Script::Greek | Script::Cyrillic))
            {
                return Err(format!(
                    "choose a mapped Latin, Greek or Cyrillic letter or another mark as host, check U+{:04X}",
                    c as u32
                ));
            }
            if !seen.insert((c, m))
                || anchors
                    .insert(m, a.anchor)
                    .is_some_and(|old| old != a.anchor)
            {
                return Err(
                    "use one anchor per mark and one position per host and mark combination".into(),
                );
            }
            if a.anchor
                .into_iter()
                .chain(a.at)
                .any(|n| n.unsigned_abs() > 4000)
            {
                return Err("keep attachment coordinates within 4000 units".into());
            }
            if combining(c) {
                let hosts = rules.iter().filter(|r| r.mark == c).collect::<Vec<_>>();
                if hosts.is_empty() || hosts.iter().any(|r| combining(r.on)) {
                    return Err(
                        "start a stack on a letter and attach at most one further mark".into(),
                    );
                }
                total += hosts.len();
            } else {
                total += 1;
            }
        }
        if total > 4096 {
            return Err("split the design into at most 4096 attachment checks".into());
        }
        Ok(())
    }
}

fn delta(a: &Position) -> Vec2 {
    Vec2::new(
        f64::from(a.at[0] - a.anchor[0]),
        f64::from(a.at[1] - a.anchor[1]),
    )
}

pub(super) fn verify(
    design: &Design,
    drawings: &BTreeMap<char, Drawing>,
    bytes: &[u8],
) -> Check<()> {
    if design.attachments.is_empty() {
        return Ok(());
    }
    let face = rustybuzz::Face::from_slice(bytes, 0).ok_or("invalid attachment font")?;
    verify_positions(design, drawings, &face, &design.attachments, 0.)
}

pub(super) fn verify_positions(
    design: &Design,
    drawings: &BTreeMap<char, Drawing>,
    face: &rustybuzz::Face<'_>,
    rules: &[Position],
    tolerance: f64,
) -> Check<()> {
    for first in rules.iter().filter(|a| !combining(a.on)) {
        let mut group = vec![(first.on, Vec2::ZERO), (first.mark, delta(first))];
        check_group(face, design, drawings, &group, tolerance)?;
        for next in rules.iter().filter(|a| a.on == first.mark) {
            group.push((next.mark, delta(first) + delta(next)));
            check_group(face, design, drawings, &group, tolerance)?;
            group.pop();
        }
    }
    Ok(())
}

fn check_group(
    face: &rustybuzz::Face<'_>,
    design: &Design,
    drawings: &BTreeMap<char, Drawing>,
    group: &[(char, Vec2)],
    tolerance: f64,
) -> Check<()> {
    let text: String = group.iter().map(|(c, _)| c).collect();
    let codes = group
        .iter()
        .map(|(c, _)| format!("U+{:04X}", *c as u32))
        .collect::<Vec<_>>()
        .join(" ");
    let mut input = rustybuzz::UnicodeBuffer::new();
    input.push_str(&text);
    input.guess_segment_properties();
    let shaped = rustybuzz::shape(face, &[], input);
    if shaped.len() != group.len() {
        return Err(format!(
            "attachment {codes} is not a direct stack. Check for a precomposed shortcut or substitution"
        ));
    }
    let advance = i32::from(drawings[&group[0].0].width);
    let mut x = 0;
    let mut placed = Vec::new();
    for (i, &(c, expected)) in group.iter().enumerate() {
        let glyph = shaped.glyph_infos()[i].glyph_id;
        let pos = shaped.glyph_positions()[i];
        let origin = Vec2::new(f64::from(x + pos.x_offset), f64::from(pos.y_offset));
        if face
            .glyph_index(c)
            .is_none_or(|id| u32::from(id.0) != glyph)
            || (origin.x - expected.x)
                .abs()
                .max((origin.y - expected.y).abs())
                > tolerance
            || pos.x_advance != if i == 0 { advance } else { 0 }
        {
            return Err(format!(
                "attachment {codes} did not reach its declared position. Check mark order and precomposed forms"
            ));
        }
        placed.push((c, origin));
        x += pos.x_advance;
        if i == 0 {
            continue;
        }
        use kurbo::Shape;
        for path in &drawings[&c].paths {
            let ink = path.bounding_box() + origin;
            if ink.x0 < 0.
                || ink.x1 > f64::from(advance)
                || ink.y0 < f64::from(design.descent())
                || ink.y1 > f64::from(design.ascent)
            {
                return Err(format!(
                    "attachment {codes} leaves the advance or line at x={:.1}..{:.1}, y={:.1}..{:.1}. Move its seat or revise the mark",
                    ink.x0, ink.x1, ink.y0, ink.y1
                ));
            }
        }
        for &(other, previous) in &placed[..i] {
            if !spacing::detached(&drawings[&other], &drawings[&c], origin - previous) {
                return Err(format!(
                    "attachment {codes} touches or overlaps U+{:04X}. Move the seat on its host",
                    other as u32
                ));
            }
        }
    }
    Ok(())
}
