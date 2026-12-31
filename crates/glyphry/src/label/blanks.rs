//! Code ligatures can substitute one or more empty glyphs before a final
//! drawing which spans the operator. Account for those cells separately
//! without suppressing warnings for missing or empty encoded characters.
use super::{Glyph, Report};
use std::collections::BTreeSet;
use ttf_parser::Face;

fn covered(blank: &Glyph, neighbor: &Glyph) -> bool {
    let Some([l, _, r, _]) = neighbor.ink else {
        return false;
    };
    let start = blank.x - i64::from(blank.x_offset);
    let width = i64::from(blank.advance);
    let intersection = r.min(start + width) - l.max(start);
    // Some operators draw only dots at the inner edge of the first
    // cell. Ignore ordinary small overhangs from adjacent drawings.
    width > 0 && intersection * 3 >= width
}

pub(super) fn distinguish(face: &Face<'_>, report: &mut Report) {
    if report.unrendered.is_empty() || face.tables().gsub.is_none() {
        return;
    }
    let Ok(codes) = crate::web::codes(face) else {
        return;
    };
    let direct: BTreeSet<u16> = codes
        .into_iter()
        .filter_map(char::from_u32)
        .filter_map(|c| face.glyph_index(c))
        .map(|id| id.0)
        .collect();
    let mut unresolved = Vec::new();
    for run in &report.runs {
        let [start, end] = run.glyphs;
        let from = report.unrendered.partition_point(|&i| i < start);
        let to = report.unrendered.partition_point(|&i| i < end);
        for group in report.unrendered[from..to].chunk_by(|a, b| *a + 1 == *b) {
            let first = group[0];
            let next = first + group.len();
            let glyphs = &report.glyphs;
            let spans = |index: usize| {
                let neighbor = &glyphs[index];
                neighbor.id != 0
                    && !direct.contains(&neighbor.id)
                    && group
                        .iter()
                        .all(|&i| !direct.contains(&glyphs[i].id) && covered(&glyphs[i], neighbor))
            };
            if (first > start && spans(first - 1)) || (next < end && spans(next)) {
                report.covered_blanks.extend_from_slice(group);
            } else {
                unresolved.extend_from_slice(group);
            }
        }
    }
    report.unrendered = unresolved;
}
