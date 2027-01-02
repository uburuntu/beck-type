//! Account for the actual output of the shaper. One encoded character
//! can expand into three glyphs, and the reverse happens just as often.
use super::{Glyph, Report};
use kurbo::{Rect, Shape, Vec2};
use serde::Serialize;
use std::collections::BTreeMap;
use ttf_parser::{Face, GlyphId};
use unicode_normalization::{UnicodeNormalization, char::canonical_combining_class as class};
use unicode_script::{Script, ScriptExtension, UnicodeScript};

#[derive(Debug, Serialize)]
pub struct Accent {
    pub bytes: [usize; 2],
    /// Half-open indices into the same line in single-label inspect.
    pub glyphs: [usize; 2],
    #[serde(flatten)]
    pub rendering: Rendering,
}

#[derive(Debug, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Rendering {
    SingleGlyph,
    Positioned { measurements: Vec<Measurement> },
    Unresolved,
}

#[derive(Debug, Serialize)]
pub struct Measurement {
    /// The previous glyph on this side, or the base. This is a geometric
    /// reference, independent of which OpenType lookup placed the mark.
    pub reference: usize,
    pub mark: usize,
    /// Verified scalar mappings for the shaped pair. Internal only, so a
    /// measurement never puts the pair itself into the inspection report.
    #[serde(skip)]
    pub(crate) mapping: (char, char),
    pub above: bool,
    pub vertical_gap: f64,
    pub horizontal_overlap: f64,
    pub center_offset: f64,
}

impl Measurement {
    pub(crate) fn needs_review(&self) -> bool {
        self.vertical_gap <= 0. || self.horizontal_overlap <= 0.
    }
}

impl Accent {
    pub(super) fn needs_review(&self) -> bool {
        matches!(&self.rendering,Rendering::Positioned{measurements} if measurements.iter()
            .any(Measurement::needs_review))
    }
}

#[derive(Default)]
pub(super) struct Ink(BTreeMap<u16, Option<Rect>>);
impl Ink {
    fn at(&mut self, face: &Face<'_>, glyph: &Glyph) -> Option<Rect> {
        let rect = (*self.0.entry(glyph.id).or_insert_with(|| {
            crate::outline::paths(face, GlyphId(glyph.id))
                .iter()
                .map(Shape::bounding_box)
                .reduce(|a, b| a.union(b))
        }))?;
        Some(rect + Vec2::new(glyph.x as f64, f64::from(glyph.y_offset)))
    }

    fn measure(
        &mut self,
        face: &Face<'_>,
        chars: &[char],
        cluster: &[Glyph],
        start: usize,
    ) -> Option<Rendering> {
        let base = chars[0];
        if !base.is_alphabetic()
            || !matches!(
                base.script(),
                Script::Latin | Script::Cyrillic | Script::Greek
            )
            || cluster[0].advance <= 0
            || cluster.iter().any(|g| g.id == 0 || g.ink.is_none())
        {
            return None;
        }
        if cluster.len() == 1 {
            return Some(Rendering::SingleGlyph);
        }
        // A shaper can compose a later mark into the base across a mark
        // of a lower combining class (e + dot below + circumflex → ê + dot).
        // Match the surviving marks from the end: among identical marks,
        // normalization can consume an earlier one before a later one.
        let mut unplaced = cluster[1..].iter().rev().peekable();
        let mut marks = Vec::new();
        let mut stem = Vec::new();
        for &c in chars[1..].iter().rev() {
            if unplaced
                .next_if(|g| face.glyph_index(c) == Some(GlyphId(g.id)))
                .is_some()
            {
                marks.push(c);
            } else {
                stem.push(c);
            }
        }
        if unplaced.next().is_some() {
            return None;
        }
        marks.reverse();
        let mut normalized = std::iter::once(base).chain(stem.into_iter().rev()).nfc();
        let first = normalized.next()?;
        if normalized.next().is_some() || face.glyph_index(first) != Some(GlyphId(cluster[0].id)) {
            return None;
        }
        let mut previous = [0, 0];
        let mut measurements = Vec::new();
        for (i, g) in cluster.iter().enumerate().skip(1) {
            let above = match class(marks[i - 1]) {
                220 => false,
                230 => true,
                _ => return None,
            };
            if g.advance != 0 {
                return None;
            }
            let last = &mut previous[usize::from(above)];
            let reference = self.at(face, &cluster[*last])?;
            let mark = self.at(face, g)?;
            measurements.push(Measurement {
                reference: start + *last,
                mark: start + i,
                mapping: (
                    if *last == 0 { first } else { marks[*last - 1] },
                    marks[i - 1],
                ),
                above,
                vertical_gap: if above {
                    mark.y0 - reference.y1
                } else {
                    reference.y0 - mark.y1
                },
                horizontal_overlap: mark.x1.min(reference.x1) - mark.x0.max(reference.x0),
                center_offset: mark.center().x - reference.center().x,
            });
            *last = i;
        }
        Some(Rendering::Positioned { measurements })
    }

    pub(super) fn inspect(&mut self, face: &Face<'_>, text: &str, report: &Report) -> Vec<Accent> {
        let mut index = 0;
        let mut accents = Vec::new();
        for cluster in report.glyphs.chunk_by(|a, b| a.byte == b.byte) {
            let start = index;
            index += cluster.len();
            let g = &cluster[0];
            let raw = &text[g.byte..g.byte_end];
            let chars: Vec<_> = raw.nfd().collect();
            if !chars.iter().any(|&c| class(c) != 0) {
                continue;
            }
            let single = report
                .grapheme_bytes
                .binary_search(&g.byte)
                .ok()
                .is_some_and(|i| report.grapheme_bytes.get(i + 1) == Some(&g.byte_end));
            let rendering = if single && !ScriptExtension::for_str(raw).is_empty() {
                self.measure(face, &chars, cluster, start)
            } else {
                None
            };
            accents.push(Accent {
                bytes: [g.byte, g.byte_end],
                glyphs: [start, index],
                rendering: rendering.unwrap_or(Rendering::Unresolved),
            });
        }
        accents
    }
}
