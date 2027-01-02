//! Compare the placement of shaped text even when glyph numbering differs.
use crate::{
    label::{self, Glyph, Instance, LineMetrics},
    sfnt,
};
use rustybuzz::Face;
use serde::Serialize;
use std::collections::BTreeMap;

/// Each pair of measurements is in [before, after] order.
#[derive(Debug, Serialize)]
pub struct Placement {
    pub before_sha256: String,
    pub after_sha256: String,
    pub upem: i32,
    pub language: Option<String>,
    pub features: BTreeMap<String, u32>,
    pub axes: [BTreeMap<String, label::Axis>; 2],
    pub line_metrics: [LineMetrics; 2],
    pub matches: bool,
    pub checked: usize,
    /// Advance pairs in sample order, including unchanged labels.
    pub advances: Vec<[i64; 2]>,
    /// Only samples where the visual cluster sequence or positioning changed.
    pub changes: Vec<Sample>,
}

#[derive(Debug, Serialize)]
pub struct Sample {
    pub index: usize,
    pub direction: label::Direction,
    pub glyph_count: [usize; 2],
    pub differences: Differences,
}

#[derive(Debug, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Differences {
    /// UTF-8 cluster ranges match at every visual glyph index.
    Aligned { changes: Vec<PositionChange> },
    /// First mismatch only. E.g. a ligature split, extra mark, or changed order.
    /// Avoid pairing unrelated glyphs at every subsequent index.
    DifferentClusters {
        visual_index: usize,
        bytes: [Option<[usize; 2]>; 2],
    },
}

#[derive(Debug, Serialize)]
pub struct PositionChange {
    pub visual_index: usize,
    pub bytes: [usize; 2],
    pub advance: [i32; 2],
    pub x_offset: [i32; 2],
    pub y_offset: [i32; 2],
}

fn positions(a: &[Glyph], b: &[Glyph]) -> Differences {
    let span = |g: &Glyph| [g.byte, g.byte_end];
    let mut changes = Vec::new();
    for i in 0..a.len().max(b.len()) {
        // Keep the order of multiple glyphs sharing one cluster. Never sort by GID
        // or logical byte, and never truncate comparison to the shorter sequence.
        let bytes = [a.get(i).map(span), b.get(i).map(span)];
        if bytes[0] != bytes[1] {
            return Differences::DifferentClusters {
                visual_index: i,
                bytes,
            };
        }
        let (x, y) = (&a[i], &b[i]);
        // Absolute x follows from preceding advances plus this offset.
        if (x.advance, x.x_offset, x.y_offset) != (y.advance, y.x_offset, y.y_offset) {
            changes.push(PositionChange {
                visual_index: i,
                bytes: span(x),
                advance: [x.advance, y.advance],
                x_offset: [x.x_offset, y.x_offset],
                y_offset: [x.y_offset, y.y_offset],
            });
        }
    }
    Differences::Aligned { changes }
}

/// Compare cluster ranges, advances, offsets and line metrics with the same
/// options applied to each font. Outline-only changes and glyph renumbering
/// do not count. The caller retains the labels, indexed from zero.
pub fn placement(
    before: &[u8],
    after: &[u8],
    samples: &[impl AsRef<str>],
    options: label::Options<'_>,
) -> Result<Placement, String> {
    let mut advances = Vec::with_capacity(samples.len());
    let mut changes = Vec::new();
    let [left, right] = with_pair(before, after, options, |pair| {
        walk(pair, samples, |index, outcome| match outcome {
            Outcome::Compared { widths, change } => {
                advances.push(widths);
                changes.extend(change);
                Ok(())
            }
            Outcome::Incomplete { before, .. } => {
                let side = if before { "before" } else { "after" };
                Err(format!(
                    "sample {index} in {side} font is incomplete. Inspect this label"
                ))
            }
        })
    })?;
    let lines = [left.line_metrics, right.line_metrics];
    Ok(Placement {
        before_sha256: left.sha256,
        after_sha256: right.sha256,
        upem: left.upem,
        language: left.language,
        features: left.features,
        axes: [left.axes, right.axes],
        line_metrics: lines,
        matches: lines[0] == lines[1] && changes.is_empty(),
        checked: samples.len(),
        advances,
        changes,
    })
}

pub(super) enum Outcome {
    Compared {
        widths: [i64; 2],
        change: Option<Sample>,
    },
    Incomplete {
        before: bool,
        after: bool,
    },
}

// Prepare both shapers once. Callers choose whether to stop on the first
// missing drawing or keep checking the other labels in a revision.
pub(super) fn with_pair<R>(
    before: &[u8],
    after: &[u8],
    options: label::Options<'_>,
    run: impl FnOnce(&[Instance<'_, '_>; 2]) -> Result<R, String>,
) -> Result<R, String> {
    let old = sfnt(before)?;
    let new = sfnt(after)?;
    let mut a = Face::from_slice(&old, 0).ok_or("invalid baseline")?;
    let mut b = Face::from_slice(&new, 0).ok_or("invalid candidate")?;
    if a.units_per_em() != b.units_per_em() {
        return Err("different units per em".into());
    }
    let a =
        Instance::new(&mut a, before, options.clone()).map_err(|e| format!("before font: {e}"))?;
    let b = Instance::new(&mut b, after, options).map_err(|e| format!("after font: {e}"))?;
    run(&[a, b])
}

pub(super) fn walk(
    [a, b]: &[Instance<'_, '_>; 2],
    samples: &[impl AsRef<str>],
    mut visit: impl FnMut(usize, Outcome) -> Result<(), String>,
) -> Result<[label::Report; 2], String> {
    if samples.is_empty() {
        return Err("expected at least one label".into());
    }
    for (index, sample) in samples.iter().enumerate() {
        let text = sample.as_ref();
        if text.is_empty() {
            return Err(format!("sample {index}: expected a nonempty label"));
        }
        let shape = |side: &str, instance: &Instance<'_, '_>| {
            instance
                .shape(text)
                .map_err(|err| format!("sample {index} in {side} font: {err}"))
        };
        let left = shape("before", a)?;
        let right = shape("after", b)?;
        let incomplete =
            |r: &label::Report| r.shaped_missing || !r.unrendered.is_empty() || r.glyphs.is_empty();
        let (before, after) = (incomplete(&left), incomplete(&right));
        if before || after {
            visit(index, Outcome::Incomplete { before, after })?;
            continue;
        }
        let total = |r: &label::Report| r.glyphs.iter().map(|g| i64::from(g.advance)).sum();
        let differences = positions(&left.glyphs, &right.glyphs);
        let same = matches!(&differences, Differences::Aligned { changes } if changes.is_empty());
        visit(
            index,
            Outcome::Compared {
                widths: [total(&left), total(&right)],
                change: (!same).then_some(Sample {
                    index,
                    direction: left.direction,
                    glyph_count: [left.glyphs.len(), right.glyphs.len()],
                    differences,
                }),
            },
        )?;
    }
    // Empty inspection yields the settings of each prepared instance.
    Ok([a.shape("")?, b.shape("")?])
}

#[cfg(test)]
mod tests {
    use super::*;

    fn glyph(id: u16, byte: usize, advance: i32, x: i64) -> Glyph {
        Glyph {
            id,
            byte,
            byte_end: byte + 2,
            advance,
            x_offset: 0,
            y_offset: 0,
            x,
            ink: None,
        }
    }

    #[test]
    fn visual_order_and_repeated_cluster_survive_gid_changes() {
        // Three glyphs in two RTL clusters. The second glyph is a mark on the first.
        let old = [
            glyph(1, 2, 500, 0),
            glyph(2, 2, 0, 500),
            glyph(3, 0, 400, 500),
        ];
        let mut new = [
            glyph(3, 2, 500, 0),
            glyph(7, 2, 0, 500),
            glyph(1, 0, 400, 500),
        ];
        assert!(
            matches!(positions(&old, &new), Differences::Aligned { changes } if changes.is_empty())
        );
        new[1].y_offset = -1;
        let Differences::Aligned { changes } = positions(&old, &new) else {
            panic!()
        };
        assert_eq!(changes.len(), 1);
        assert_eq!(changes[0].visual_index, 1);
        assert_eq!(changes[0].bytes, [2, 4]);
        assert_eq!(changes[0].y_offset, [0, -1]);
    }

    #[test]
    fn report_local_cause_once_even_when_following_origins_move() {
        let old = [glyph(1, 0, 400, 0), glyph(2, 2, 600, 400)];
        let mut new = [glyph(1, 0, 401, 0), glyph(2, 2, 600, 401)];
        let Differences::Aligned { changes } = positions(&old, &new) else {
            panic!()
        };
        assert_eq!(changes.len(), 1);
        assert_eq!(changes[0].advance, [400, 401]);
        new[1].advance -= 1;
        assert!(
            matches!(positions(&old, &new), Differences::Aligned { changes } if changes.len() == 2)
        );
    }

    #[test]
    fn trailing_mark_cannot_disappear_at_equal_width() {
        let all = [glyph(1, 0, 400, 0), glyph(2, 0, 0, 400)];
        assert!(matches!(
            positions(&all, &all[..1]),
            Differences::DifferentClusters {
                visual_index: 1,
                bytes: [Some([0, 2]), None],
            }
        ));
    }

    #[test]
    fn changed_cluster_end_is_a_structural_difference() {
        let mut old = [glyph(1, 0, 300, 0), glyph(2, 2, 300, 300)];
        let mut new = [glyph(3, 0, 300, 0), glyph(4, 4, 300, 300)];
        old[1].byte_end = 6;
        new[0].byte_end = 4;
        assert!(matches!(
            positions(&old, &new),
            Differences::DifferentClusters {
                visual_index: 0,
                bytes: [Some([0, 2]), Some([0, 4])],
            }
        ));
    }
}
