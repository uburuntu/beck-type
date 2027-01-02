//! Shape one horizontal label in a single face, without system fallback.
//! Byte offsets always refer to the original UTF-8 input. Runs and glyphs
//! are in visual order. All ranges are half-open.
pub mod batch;
mod blanks;
mod drawing;
pub use drawing::{Drawing, paths};
pub(crate) mod placement;
pub use placement::{MarkReview, Reason};
pub(crate) mod samples;
pub use samples::sample_texts;
mod scripts;
pub(crate) mod settings;
mod variation;
pub use settings::Axis;
use std::collections::{BTreeMap, BTreeSet};
#[cfg(test)]
mod tests;
use rustybuzz::{Face, UnicodeBuffer};
use scripts::Scripts;
use serde::Serialize;
use std::ops::Range;
use ttf_parser::GlyphId;
use unicode_bidi::{BidiClass, Level, ParagraphBidiInfo};
use unicode_properties::{GeneralCategory, UnicodeGeneralCategory};
use unicode_script::Script;

#[derive(Debug, Copy, Clone, Serialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum Direction {
    Ltr,
    Rtl,
}

impl From<Level> for Direction {
    fn from(level: Level) -> Self {
        if level.is_rtl() { Self::Rtl } else { Self::Ltr }
    }
}

/// The paragraph direction defaults to Unicode first-strong detection.
/// A BCP 47 language tag, if supplied, applies to the entire label.
#[derive(Default, Debug, Clone)]
pub struct Options<'a> {
    pub direction: Option<Direction>,
    pub language: Option<&'a str>,
    /// Design-space coordinates, e.g. vec![("wght", 650.0), ("opsz", 24.0)].
    pub axes: Vec<(&'a str, f32)>,
    /// Global OpenType settings, e.g. vec![("zero", 1), ("liga", 0)].
    pub features: Vec<(&'a str, u32)>,
}

#[derive(Debug, Serialize)]
pub struct Run {
    pub bytes: [usize; 2],
    pub glyphs: [usize; 2],
    pub direction: Direction,
    pub level: u8,
    pub script: &'static str,
}

/// One positioned glyph. Several glyphs can have the same cluster.
/// Measurements are in font units with positive y pointing upwards.
#[derive(Debug, Serialize)]
pub struct Glyph {
    pub id: u16,
    /// Start and end of the shaper's logical cluster.
    pub byte: usize,
    pub byte_end: usize,
    pub advance: i32,
    pub x_offset: i32,
    pub y_offset: i32,
    /// Actual x origin, including the offset.
    pub x: i64,
    /// Absolute outline bounds [left, bottom, right, top] when available.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub ink: Option<[i64; 4]>,
}

/// Line spacing for the selected instance, in font units. Descents are
/// signed. The Windows clipping bounds come from the OS/2 table if present.
#[derive(Debug, Clone, Copy, Serialize, Eq, PartialEq)]
pub struct LineMetrics {
    pub ascent: i16,
    pub descent: i16,
    pub line_gap: i16,
    pub windows_ascent: Option<i16>,
    pub windows_descent: Option<i16>,
}
impl LineMetrics {
    pub(crate) fn read(face: &ttf_parser::Face<'_>) -> Self {
        let os = face.tables().os2;
        Self {
            ascent: face.ascender(),
            descent: face.descender(),
            line_gap: face.line_gap(),
            windows_ascent: os.map(|t| t.windows_ascender()),
            windows_descent: os.map(|t| t.windows_descender()),
        }
    }
}

#[derive(Debug, Serialize)]
pub struct Report {
    pub line_metrics: LineMetrics,
    pub sha256: String,
    pub upem: i32,
    pub axes: BTreeMap<String, Axis>,
    /// Tags in the GSUB and GPOS feature lists. Actual support varies
    /// by script, language, context and glyph.
    pub available_features: BTreeSet<String>,
    /// Explicitly requested values, excluding unspecified shaper defaults.
    pub features: BTreeMap<String, u32>,
    pub direction: Direction,
    /// First strong character including isolates. A plain HTML text node
    /// with dir=auto may follow this instead of the paragraph direction.
    pub first_strong: Option<Direction>,
    pub language: Option<String>,
    pub runs: Vec<Run>,
    pub glyphs: Vec<Glyph>,
    /// Extended grapheme boundaries including both ends.
    pub grapheme_bytes: Vec<usize>,
    /// Start of each grapheme with disjoint script requirements.
    pub script_conflicts: Vec<usize>,
    /// Locations of explicit Unicode bidi controls, including isolates.
    pub bidi_controls: Vec<usize>,
    pub missing_direct: Vec<String>,
    pub shaped_missing: bool,
    /// Indices of visible, non-.notdef glyphs lacking an outline for SVG.
    pub unrendered: Vec<usize>,
    /// Unencoded blank substitutions covered by a neighboring drawing.
    /// Review these indices when checking multi-cell code ligatures.
    pub covered_blanks: Vec<usize>,
    /// Geometric review of simple above/below marks in Latin, Greek and Cyrillic.
    pub mark_review: Vec<MarkReview>,
    /// Byte ranges of nonzero combining-class sequences outside this check.
    pub unchecked_marks: Vec<[usize; 2]>,
}

/// Shape an explicit label, optionally specifying paragraph direction and
/// language. Empty input is allowed for inspection but not an SVG proof.
pub fn inspect(bytes: &[u8], text: &str, options: Options<'_>) -> Result<Report, String> {
    let data = super::sfnt(bytes)?;
    let mut face = Face::from_slice(&data, 0).ok_or("invalid sfnt font")?;
    layout(&mut face, bytes, text, options)
}

fn layout(
    face: &mut Face<'_>,
    bytes: &[u8],
    text: &str,
    options: Options<'_>,
) -> Result<Report, String> {
    Instance::new(face, bytes, options)?.shape(text)
}

/// One decoded face, variation choice and feature set for a whole list of
/// independent labels. Script segmentation and direction still run per label.
pub(crate) struct Instance<'f, 'b> {
    face: &'f Face<'b>,
    sha256: String,
    forced: Option<Level>,
    language: Option<String>,
    settings: settings::Resolved,
}

impl<'f, 'b> Instance<'f, 'b> {
    pub fn new(face: &'f mut Face<'b>, bytes: &[u8], options: Options<'_>) -> Result<Self, String> {
        let language = options
            .language
            .map(|tag| {
                let parsed = language_tags::LanguageTag::parse(tag)
                    .map_err(|_| "expected a BCP 47 language tag")?;
                parsed
                    .validate()
                    .map_err(|_| "language tag failed BCP 47 validation")?;
                Ok::<_, &str>(parsed.to_string())
            })
            .transpose()?;
        let forced = options.direction.map(|d| match d {
            Direction::Ltr => Level::ltr(),
            Direction::Rtl => Level::rtl(),
        });

        let settings = settings::resolve(face, &options)?;
        Ok(Self {
            face,
            sha256: super::digest(bytes),
            language,
            forced,
            settings,
        })
    }
    pub(crate) fn sha256(&self) -> &str {
        &self.sha256
    }
    pub(crate) fn face(&self) -> &ttf_parser::Face<'b> {
        self.face
    }
    pub fn shape(&self, text: &str) -> Result<Report, String> {
        let face = self.face;
        let settings = &self.settings;
        if text.len() > u32::MAX as usize
            || text
                .chars()
                .any(|c| c.is_control() || matches!(c, '\u{2028}' | '\u{2029}'))
        {
            return Err("expected a single printable label without line breaks".into());
        }
        let bidi = ParagraphBidiInfo::new(text, self.forced);
        let scripts = Scripts::new(text);
        let mut report = Report {
            axes: settings.axes.clone(),
            features: settings.features.clone(),
            available_features: settings.available_features.clone(),
            sha256: self.sha256.clone(),
            line_metrics: LineMetrics::read(face),
            upem: face.units_per_em(),
            direction: bidi.paragraph_level.into(),
            first_strong: bidi.original_classes.iter().find_map(|c| match c {
                BidiClass::L => Some(Direction::Ltr),
                BidiClass::R | BidiClass::AL => Some(Direction::Rtl),
                _ => None,
            }),
            language: self.language.clone(),
            glyphs: Vec::new(),
            runs: Vec::new(),
            grapheme_bytes: scripts.edges,
            script_conflicts: scripts.conflicts,
            bidi_controls: text
                .char_indices()
                .filter_map(|(i, c)| is_bidi_control(c).then_some(i))
                .collect(),
            missing_direct: text
                .chars()
                .filter(|&c| face.glyph_index(c).is_none())
                .map(|c| format!("U+{:04X}", c as u32))
                .collect(),
            shaped_missing: false,
            unrendered: Vec::new(),
            covered_blanks: Vec::new(),
            mark_review: Vec::new(),
            unchecked_marks: placement::unchecked(text),
        };
        if text.is_empty() {
            return Ok(report);
        }
        let (levels, visual) = bidi.visual_runs(0..text.len());
        for slice in visual {
            let level = levels[slice.start];
            let edge = |byte| {
                report
                    .grapheme_bytes
                    .binary_search(&byte)
                    .map_err(|_| "direction change within one grapheme is unsupported")
            };
            let start = edge(slice.start)?;
            let end = edge(slice.end)?;
            let mut spans = Vec::new();
            let mut i = start;
            while i < end {
                let script = scripts.values[i];
                let from = report.grapheme_bytes[i];
                i += 1;
                while i < end && scripts.values[i] == script {
                    i += 1;
                }
                spans.push((from..report.grapheme_bytes[i], script));
            }
            // Rustybuzz orders glyphs inside the span. Reverse only the
            // sequence of script spans within an odd directional run.
            if level.is_rtl() {
                spans.reverse();
            }
            for (range, script) in spans {
                report.append(face, text, range, script, level, &settings.switches)?;
            }
        }
        blanks::distinguish(face, &mut report);
        report.mark_review = placement::review(text, &report.glyphs);
        Ok(report)
    }
}

fn is_bidi_control(c: char) -> bool {
    matches!(c, '\u{061c}' | '\u{200e}' | '\u{200f}' | '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}')
}

pub(crate) fn visible(c: char) -> bool {
    !c.is_whitespace()
        && c.general_category() != GeneralCategory::Format
        && !matches!(c, '\u{034f}' | '\u{180b}'..='\u{180d}' | '\u{180f}' | '\u{fe00}'..='\u{fe0f}' | '\u{e0100}'..='\u{e01ef}')
}

impl Report {
    fn append(
        &mut self,
        face: &Face<'_>,
        text: &str,
        range: Range<usize>,
        script: Script,
        level: Level,
        features: &[rustybuzz::Feature],
    ) -> Result<(), String> {
        let mut buffer = UnicodeBuffer::new();
        for (i, c) in text[range.clone()].char_indices() {
            // Checked the entire input length before itemization.
            buffer.add(c, (range.start + i) as u32);
        }
        buffer.set_pre_context(&text[..range.start]);
        buffer.set_post_context(&text[range.end..]);
        buffer.set_direction(if level.is_rtl() {
            rustybuzz::Direction::RightToLeft
        } else {
            rustybuzz::Direction::LeftToRight
        });
        buffer.set_script(script.short_name().parse()?);
        if let Some(lang) = &self.language {
            buffer.set_language(lang.parse()?);
        }
        let shaped = rustybuzz::shape(face, features, buffer);
        let first = self.glyphs.len();
        let mut x = self
            .glyphs
            .last()
            .map_or(0, |g| g.x - i64::from(g.x_offset) + i64::from(g.advance));
        let mut ends: Vec<_> = shaped
            .glyph_infos()
            .iter()
            .map(|g| g.cluster as usize)
            .collect();
        ends.sort_unstable();
        ends.dedup();
        ends.push(range.end);
        let space = face.glyph_index(' ');
        for (info, p) in shaped.glyph_infos().iter().zip(shaped.glyph_positions()) {
            let byte = info.cluster as usize;
            let byte_end = ends[ends.partition_point(|&b| b <= byte)];
            let id = GlyphId(info.glyph_id as u16);
            let origin = x + i64::from(p.x_offset);
            let y = i64::from(p.y_offset);
            let ink = face.glyph_bounding_box(id).map(|r| {
                [
                    origin + i64::from(r.x_min),
                    y + i64::from(r.y_min),
                    origin + i64::from(r.x_max),
                    y + i64::from(r.y_max),
                ]
            });
            if id.0 == 0 {
                self.shaped_missing = true;
            } else if ink.is_none()
                && !(Some(id) == space && p.x_advance == 0)
                && text[byte..byte_end].chars().any(visible)
            {
                self.unrendered.push(self.glyphs.len());
            }
            self.glyphs.push(Glyph {
                id: id.0,
                byte,
                byte_end,
                advance: p.x_advance,
                x_offset: p.x_offset,
                y_offset: p.y_offset,
                x: origin,
                ink,
            });
            x += i64::from(p.x_advance);
        }
        self.runs.push(Run {
            bytes: [range.start, range.end],
            glyphs: [first, self.glyphs.len()],
            direction: level.into(),
            level: level.number(),
            script: script.short_name(),
        });
        Ok(())
    }
}
