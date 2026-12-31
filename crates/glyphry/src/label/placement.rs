//! Conservative optical review for a lone combining mark. An OpenType mark
//! can have a positive placement offset and still be centered if the drawing
//! has a negative bearing. Compare positioned ink, never just x_offset.
use super::Glyph;
use serde::Serialize;
use unicode_normalization::char::canonical_combining_class;
use unicode_script::{Script, ScriptExtension, UnicodeScript};

#[derive(Debug, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Reason {
    /// There is no horizontal overlap between base ink and mark ink.
    BesideBase,
    /// An above-mark starts below the top of the base, or vice versa.
    /// Overlapping bounds alone cannot establish an outline collision.
    CheckClearance,
}

/// A cluster to review visually. Glyph indices refer to the report.
#[derive(Debug, Serialize)]
pub struct MarkReview {
    pub bytes: [usize; 2],
    pub base: usize,
    pub mark: usize,
    pub reason: Reason,
}

pub(crate) fn simple_pair(text: &str) -> Option<(char, char)> {
    let mut chars = text.chars();
    let base = chars.next()?;
    let mark = chars.next()?;
    if chars.next().is_none()
        && base.is_alphabetic()
        && matches!(
            base.script(),
            Script::Cyrillic | Script::Greek | Script::Latin
        )
        && matches!(canonical_combining_class(mark), 220 | 230)
        && !ScriptExtension::for_str(text).is_empty()
    {
        Some((base, mark))
    } else {
        None
    }
}

pub(super) fn review(text: &str, glyphs: &[Glyph]) -> Vec<MarkReview> {
    let mut notes = Vec::new();
    let mut index = 0;
    for cluster in glyphs.chunk_by(|a, b| a.byte == b.byte) {
        let base_index = index;
        index += cluster.len();
        let [base, mark] = cluster else { continue };
        if base.id == 0 || mark.id == 0 || base.advance <= 0 || mark.advance != 0 {
            continue;
        }
        let Some((_, c)) = simple_pair(&text[base.byte..base.byte_end]) else {
            continue;
        };
        let (Some([left, bottom, right, top]), Some([l, b, r, t])) = (base.ink, mark.ink) else {
            continue;
        };
        let above = canonical_combining_class(c) == 230;
        let reason = if r <= left || l >= right {
            Reason::BesideBase
        } else if (above && b < top) || (!above && t > bottom) {
            Reason::CheckClearance
        } else {
            continue;
        };
        notes.push(MarkReview {
            bytes: [base.byte, base.byte_end],
            base: base_index,
            mark: base_index + 1,
            reason,
        });
    }
    notes
}

/// Ranges of combining sequences outside the two-glyph placement check.
/// A missing mark and a composed result are reported separately.
pub(crate) fn unchecked(text: &str) -> Vec<[usize; 2]> {
    use unicode_segmentation::UnicodeSegmentation;
    text.grapheme_indices(true)
        .filter(|(_, g)| {
            g.chars().any(|c| canonical_combining_class(c) != 0) && simple_pair(g).is_none()
        })
        .map(|(i, g)| [i, i + g.len()])
        .collect()
}
