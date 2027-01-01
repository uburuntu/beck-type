//! Visual prompts, independent of acceptance. A terminal below the line
//! should not hide a raised crossbar in a box-based measurement.
use super::{Art, Drawing};
use kurbo::{BezPath, PathSeg, Shape};
use serde::Serialize;

#[derive(Serialize)]
pub(super) struct Row {
    pub bars: Vec<Bar>,
    pub spread: f64,
    pub review: bool,
    #[serde(skip)]
    pub accepted: bool,
}
#[derive(Serialize)]
pub(super) struct Bar {
    pub character: char,
    /// Signed height of the underside relative to the baseline.
    pub height: f64,
    pub span: [f64; 2],
}

fn underside(d: &Drawing, cap: f64) -> Option<(f64, [f64; 2])> {
    let bounds = d
        .paths
        .iter()
        .map(Shape::bounding_box)
        .reduce(|a, b| a.union(b))?;
    let inside = |x: f64, y: f64| {
        d.paths
            .iter()
            .map(|p| p.winding((x, y).into()))
            .sum::<i32>()
            != 0
    };
    d.paths
        .iter()
        .flat_map(BezPath::segments)
        .filter_map(|segment| {
            let PathSeg::Line(line) = segment else {
                return None;
            };
            let y = line.p0.y;
            if (y - line.p1.y).abs() > 0.01 || !(-0.08 * cap..=0.35 * cap).contains(&y) {
                return None;
            }
            let a = line.p0.x.min(line.p1.x);
            let b = line.p0.x.max(line.p1.x);
            let x = (a + b) * 0.5;
            // Exclude short feet and the upper edge of the same stroke.
            (b - a >= 0.32 * bounds.width() && inside(x, y + 0.5) && !inside(x, y - 0.5))
                .then_some((y, [a, b]))
        })
        .max_by(|a, b| (a.1[1] - a.1[0]).total_cmp(&(b.1[1] - b.1[0])))
}

pub(super) fn rows(art: &Art, cap: f64) -> Vec<Row> {
    ["ШЩЦ", "шщц"]
        .into_iter()
        .filter_map(|group| {
            let bars: Vec<_> = group
                .chars()
                .filter_map(|character| {
                    let (height, span) = underside(art.get(&character)?, cap)?;
                    Some(Bar {
                        character,
                        height,
                        span,
                    })
                })
                .collect();
            if bars.len() < 2 {
                return None;
            }
            let high = bars.iter().map(|b| b.height).reduce(f64::max)?;
            let low = bars.iter().map(|b| b.height).reduce(f64::min)?;
            let spread = high - low;
            Some(Row {
                bars,
                spread,
                accepted: false,
                review: spread > cap / 40.,
            })
        })
        .collect()
}
