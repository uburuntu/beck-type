//! Compare directly mapped artwork and metrics by Unicode scalar.
//! Does not compare shaping, instructions, names or unencoded alternates.
pub mod audition;
pub mod distinguish;
pub mod review;
pub mod strokes;
pub mod tally;
mod text;
use crate::{digest, label::LineMetrics, path::Path, sfnt, web::codes};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
pub use text::{Differences, Placement, PositionChange, Sample, placement};
use ttf_parser::Face;

#[derive(Debug, Default, Serialize, Deserialize, Eq, PartialEq)]
#[serde(deny_unknown_fields, default)]
pub struct Changes {
    pub added: BTreeSet<char>,
    pub removed: BTreeSet<char>,
    pub redrawn: BTreeSet<char>,
    pub metrics: BTreeSet<char>,
}

/// Horizontal metrics in font units, in `[before, after]` order.
/// An unavailable metric is distinct from a measured zero.
#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct MetricChange {
    pub advance: [Option<u16>; 2],
    pub left_side_bearing: [Option<i16>; 2],
}

#[derive(Debug, Serialize)]
pub struct Report {
    pub before_sha256: String,
    pub after_sha256: String,
    pub unchanged: usize,
    pub changes: Changes,
    /// Before and after line spacing if it changed. The character change
    /// sets above remain scoped to direct mappings, drawings and metrics.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub line_metrics: Option<[LineMetrics; 2]>,
    /// Both measurements for each character in `changes.metrics`.
    #[serde(skip_serializing_if = "BTreeMap::is_empty")]
    pub metric_details: BTreeMap<char, MetricChange>,
}

/// Compare exact decomposed paths, advances and left bearings at default
/// coordinates. Different point ordering can count as a redraw.
pub fn fonts(before: &[u8], after: &[u8]) -> Result<Report, String> {
    let a_data = sfnt(before)?;
    let b_data = sfnt(after)?;
    let a = Face::parse(&a_data, 0).map_err(|_| "invalid baseline")?;
    let b = Face::parse(&b_data, 0).map_err(|_| "invalid candidate")?;
    faces(&a, &b, digest(before), digest(after))
}

fn faces(
    a: &Face<'_>,
    b: &Face<'_>,
    before_sha256: String,
    after_sha256: String,
) -> Result<Report, String> {
    if a.units_per_em() != b.units_per_em() {
        return Err("different units per em".into());
    }
    let left = codes(a)?;
    let right = codes(b)?;
    if left.is_empty() || right.is_empty() {
        return Err("expected mapped characters".into());
    }
    let mut changes = Changes::default();
    let mut metric_details = BTreeMap::new();
    let mut unchanged = 0;
    for &cp in left.union(&right) {
        let c = char::from_u32(cp).ok_or("invalid Unicode mapping")?;
        match (a.glyph_index(c), b.glyph_index(c)) {
            (None, Some(_)) => {
                changes.added.insert(c);
            }
            (Some(_), None) => {
                changes.removed.insert(c);
            }
            (Some(i), Some(j)) => {
                let mut old = Path::default();
                let mut new = Path::default();
                a.outline_glyph(i, &mut old);
                b.outline_glyph(j, &mut new);
                let redrawn = old.0 != new.0;
                let advance = [a.glyph_hor_advance(i), b.glyph_hor_advance(j)];
                let left_side_bearing = [a.glyph_hor_side_bearing(i), b.glyph_hor_side_bearing(j)];
                if redrawn {
                    changes.redrawn.insert(c);
                }
                if advance[0] != advance[1] || left_side_bearing[0] != left_side_bearing[1] {
                    changes.metrics.insert(c);
                    metric_details.insert(
                        c,
                        MetricChange {
                            advance,
                            left_side_bearing,
                        },
                    );
                } else if !redrawn {
                    unchanged += 1
                }
            }
            _ => return Err("unresolved mapping".into()),
        }
    }
    let lines = [LineMetrics::read(a), LineMetrics::read(b)];
    Ok(Report {
        line_metrics: (lines[0] != lines[1]).then_some(lines),
        before_sha256,
        after_sha256,
        unchanged,
        changes,
        metric_details,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn compare_reopened_designs() {
        let result = fonts(
            include_bytes!("../../../arcade/pip/PipOrchard.ttf"),
            include_bytes!("../../../arcade/pip/revised.ttf"),
        )
        .unwrap();
        assert_eq!(result.unchanged, 166);
        assert!(
            serde_json::to_value(&result)
                .unwrap()
                .get("metric_details")
                .is_none()
        );
        assert_eq!(
            result.changes,
            Changes {
                redrawn: BTreeSet::from(['!', '0']),
                ..Default::default()
            }
        );
        let result = fonts(
            include_bytes!("../../../arcade/port/base.ttf"),
            include_bytes!("../../../arcade/port/PortPicnic.ttf"),
        )
        .unwrap();
        assert_eq!(result.unchanged, 574);
        assert_eq!(
            result.changes,
            Changes {
                added: BTreeSet::from(['О', 'П']),
                ..Default::default()
            }
        );
    }
}
