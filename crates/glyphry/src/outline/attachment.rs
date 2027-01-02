//! Position real nonspacing glyphs on letters and on other marks.
//! Coordinates are in font units, y up. No user-supplied feature code
//! crosses the serialization boundary.
mod inventory;
mod mixed;
pub use mixed::{Mixed, Variant};
mod recompose;
use super::{Drawing, Item, Source, edit, manifest, source::Design, spacing};
use crate::{Project, parse, project};
pub use inventory::{Inventory, Pair, inventory};
use kurbo::{Rect, Shape, Vec2};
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
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub compositions: Option<Vec<String>>,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Extension {
    #[serde(default)]
    pub extend: Vec<Group>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub compose: Option<Vec<String>>,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Group {
    pub on: String,
    pub marks: String,
    pub gap: u16,
    #[serde(default)]
    pub shift: i16,
}

fn bounds(art: &BTreeMap<char, Drawing>, c: char) -> Check<Rect> {
    art.get(&c)
        .and_then(|d| {
            d.paths
                .iter()
                .map(Shape::bounding_box)
                .reduce(|a, b| a.union(b))
        })
        .ok_or_else(|| format!("draw U+{:04X} before extending mark positions", c as u32))
}

fn above(mark: char) -> Check<bool> {
    match unicode_normalization::char::canonical_combining_class(mark) {
        230 => Ok(true),
        220 => Ok(false),
        _ => Err(format!(
            "U+{:04X} needs an explicit position. Only above and below marks can be centred",
            mark as u32
        )),
    }
}

impl Position {
    fn centred(
        (on, mark): (char, char),
        (host, ink): (Rect, Rect),
        upper: bool,
        anchor: Option<[i16; 2]>,
        group: &Group,
    ) -> Self {
        let edge = if upper { ink.y0.floor() } else { ink.y1.ceil() };
        let anchor = anchor.unwrap_or([ink.center().x.round() as i16, edge as i16]);
        let x = (host.center().x - ink.center().x).round() + f64::from(group.shift);
        let y = if upper {
            host.y1.ceil() + f64::from(group.gap)
        } else {
            host.y0.floor() - f64::from(group.gap)
        };
        // Only the relative translation matters when reusing a hand-set anchor.
        let at = [
            (x + f64::from(anchor[0])) as i16,
            (y - edge + f64::from(anchor[1])) as i16,
        ];
        Self {
            on,
            mark,
            anchor,
            at,
        }
    }
}

impl Extension {
    fn expand(self, source: &Source) -> Check<Vec<Position>> {
        let art = source.drawings()?;
        let mut composed = Vec::new();
        let mut rules = source.design.attachments.clone();
        let mut seen: BTreeSet<_> = rules.iter().map(|a| (a.on, a.mark)).collect();
        let mut anchors: BTreeMap<_, _> = rules.iter().map(|a| (a.mark, a.anchor)).collect();
        for group in self.extend {
            if group.on.is_empty()
                || group.marks.is_empty()
                || !(1..=1000).contains(&group.gap)
                || group.shift.unsigned_abs() > 1000
            {
                return Err(
                    "choose hosts, marks, a gap of 1–1000 and a horizontal shift within 1000"
                        .into(),
                );
            }
            for mark in group.marks.chars() {
                let upper = above(mark)?;
                let ink = bounds(&art, mark)?;
                for on in group.on.chars() {
                    if !seen.insert((on, mark)) {
                        return Err(format!(
                            "U+{:04X} on U+{:04X} already has a position. Omit it or supply a full replacement",
                            mark as u32, on as u32
                        ));
                    }
                    if rules.len() >= 2048 {
                        return Err("use at most 2048 mark positions".into());
                    }
                    let host = bounds(&art, on)?;
                    if let Some(c) = unicode_normalization::char::compose(on, mark)
                        && art.contains_key(&c)
                        && !combining(on)
                    {
                        composed.push(format!(
                            "U+{:04X} + U+{:04X} → U+{:04X}",
                            on as u32, mark as u32, c as u32
                        ));
                    }
                    let position = Position::centred(
                        (on, mark),
                        (host, ink),
                        upper,
                        anchors.get(&mark).copied(),
                        &group,
                    );
                    anchors.entry(mark).or_insert(position.anchor);
                    rules.push(position);
                }
            }
        }
        if !composed.is_empty() {
            let count = composed.len();
            composed.truncate(12);
            return Err(format!(
                "omit {count} combinations with mapped precomposed forms from the extension. Check {}",
                composed.join(", ")
            ));
        }
        Ok(rules)
    }
}

/// Check a complete set of anchors, optionally together with new drawings.
/// The same proposal is accepted by preview, sketch --review and apply.
pub fn propose(dir: &Path, recipe: &[u8], pending: Option<&[u8]>) -> Check<Vec<Item>> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let mut items = pending.map(edit::items).transpose()?.unwrap_or_default();
    let mut cache = Default::default();
    let mut compositions = None;
    let attachments = if recipe.iter().find(|b| !b.is_ascii_whitespace()) == Some(&b'{') {
        let mut groups: Extension = parse(recipe, "attachment groups")?;
        compositions = groups.compose.take();
        if groups.extend.is_empty() && compositions.is_none() {
            return Err("provide a nonempty extend list or a compose list".into());
        }
        if items.is_empty() {
            groups.expand(&source)?
        } else {
            let pending_source = Source::load(dir, &p)?;
            if pending_source.fingerprint != source.fingerprint {
                return Err("conflict: outline inputs changed while extending marks".into());
            }
            let staged = edit::Plan::assemble(dir, &p, pending_source, &items, &mut cache)?;
            groups.expand(&staged.source)?
        }
    } else {
        parse(recipe, "attachment positions")?
    };
    items.push(Item::Attachment(Change {
        source_sha256: source.fingerprint.clone(),
        attachments,
        compositions,
    }));
    let plan = edit::Plan::assemble(dir, &p, source, &items, &mut cache)?;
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
        let mut result = data.to_vec();
        if self.attachments != source.design.attachments {
            result = manifest::put(data, "attachments", &self.attachments)?;
        }
        if let Some(pairs) = &self.compositions
            && *pairs != source.design.compositions
        {
            result = manifest::put(&result, "compositions", pairs)?;
        }
        if result == data {
            return Err("unchanged attachment positions and compositions".into());
        }
        Ok(result)
    }
}

pub(super) fn combining(c: char) -> bool {
    c.general_category() == GeneralCategory::NonspacingMark
        && crate::label::visible(c)
        && unicode_normalization::char::canonical_combining_class(c) > 0
}

impl Design {
    pub(super) fn attached(&self, c: char) -> bool {
        self.attachments.iter().any(|a| a.mark == c)
            || self.compositions.iter().any(|s| s.ends_with(c))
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
    let codes = || group_codes(group);
    let mut input = rustybuzz::UnicodeBuffer::new();
    input.push_str(&text);
    input.guess_segment_properties();
    let shaped = rustybuzz::shape(face, &[], input);
    if shaped.len() != group.len() {
        return Err(format!(
            "attachment {} is not a direct stack. Check for a precomposed shortcut or substitution",
            codes()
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
                "attachment {} did not reach its declared position. Check mark order and precomposed forms",
                codes()
            ));
        }
        placed.push((c, origin));
        x += pos.x_advance;
    }
    check_ink(design, drawings, &placed)
}

fn group_codes(group: &[(char, Vec2)]) -> String {
    group
        .iter()
        .map(|(c, _)| format!("U+{:04X}", *c as u32))
        .collect::<Vec<_>>()
        .join(" ")
}

fn check_ink(
    design: &Design,
    drawings: &BTreeMap<char, Drawing>,
    placed: &[(char, Vec2)],
) -> Check<()> {
    let advance = f64::from(drawings[&placed[0].0].width);
    for (i, &(c, origin)) in placed.iter().enumerate().skip(1) {
        for path in &drawings[&c].paths {
            let ink = path.bounding_box() + origin;
            if ink.x0 < 0.
                || ink.x1 > advance
                || ink.y0 < f64::from(design.descent())
                || ink.y1 > f64::from(design.ascent)
            {
                return Err(format!(
                    "attachment {} leaves the advance or line at x={:.1}..{:.1}, y={:.1}..{:.1}. Move its seat or revise the mark",
                    group_codes(placed),
                    ink.x0,
                    ink.x1,
                    ink.y0,
                    ink.y1
                ));
            }
        }
        for &(other, previous) in &placed[..i] {
            if !spacing::detached(&drawings[&other], &drawings[&c], origin - previous) {
                return Err(format!(
                    "attachment {} touches or overlaps U+{:04X}. Move the seat on its host",
                    group_codes(placed),
                    other as u32
                ));
            }
        }
    }
    Ok(())
}
