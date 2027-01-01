//! Horizontal sections of the final, rounded quadratic contours. Values
//! are in font units. An empty row contributes no imaginary ink edge.
use crate::outline::Drawing;
use kurbo::{BezPath, Line, Shape};
use serde::Serialize;

#[derive(Clone, Copy)]
struct Slice {
    left: f64,
    right: f64,
}

#[derive(Serialize)]
pub(in crate::outline) struct Profile {
    pub advance: u16,
    pub left: f64,
    pub right: f64,
    /// Width of all voids inside the silhouette, averaged over occupied rows.
    pub interior: f64,
    pub ink_area: f64,
    /// Mean side space, giving less weight to deep recesses.
    pub optical_left: f64,
    pub optical_right: f64,
    #[serde(skip)]
    rows: Vec<Option<Slice>>,
}

fn clean(n: f64) -> f64 {
    (n * 100.).round() / 100.
}

// Use the distance from the closest row, so moving the whole drawing
// changes the result by exactly the translation. Remote recesses under
// a T matter less than the edge of the crossbar.
fn weighted(samples: impl Iterator<Item = f64> + Clone, scale: f64) -> Option<f64> {
    let near = samples.clone().reduce(f64::min)?;
    let mut sum = 0.;
    let mut total = 0.;
    for value in samples {
        let weight = 1. / (1. + ((value - near) / scale).powi(2));
        sum += value * weight;
        total += weight;
    }
    Some(sum / total)
}

impl Profile {
    pub fn measure(d: &Drawing, cap: f64) -> Option<Self> {
        let width = f64::from(d.width);
        let bounds = d
            .paths
            .iter()
            .map(Shape::bounding_box)
            .reduce(|a, b| a.union(b))?;
        // 96 evenly spaced samples from baseline to cap height. Avoid
        // integer vertices and exact tangencies at TrueType grid points.
        let mut rows = Vec::with_capacity(96);
        let mut interior = 0.;
        let mut count = 0;
        let mut xs = vec![];
        for i in 0..96 {
            let y = (i as f64 + 0.5) * cap / 96. + 0.0001;
            let scan = Line::new((-1., y), (width + 1., y));
            xs.clear();
            for edge in d.paths.iter().flat_map(BezPath::segments) {
                for cross in edge.intersect_line(scan) {
                    xs.push(cross.line_t * (width + 2.) - 1.);
                }
            }
            xs.sort_by(f64::total_cmp);
            if xs.len() < 2 || !xs.len().is_multiple_of(2) {
                rows.push(None);
                continue;
            }
            count += 1;
            let left = xs[0];
            let right = xs[xs.len() - 1];
            let ink = xs
                .as_chunks::<2>()
                .0
                .iter()
                .map(|s| s[1] - s[0])
                .sum::<f64>();
            interior += right - left - ink;
            rows.push(Some(Slice { left, right }));
        }
        let scale = cap * 0.06;
        Some(Self {
            advance: d.width,
            left: clean(bounds.x0),
            right: clean(width - bounds.x1),
            optical_left: clean(weighted(rows.iter().flatten().map(|row| row.left), scale)?),
            optical_right: clean(weighted(
                rows.iter().flatten().map(|row| width - row.right),
                scale,
            )?),
            interior: clean(interior / f64::from(count)),
            ink_area: clean(d.paths.iter().map(Shape::area).sum::<f64>().abs()),
            rows,
        })
    }
    pub fn separation(&self, next: &Self, cap: f64) -> Option<(f64, f64)> {
        let width = f64::from(self.advance);
        let separations = self
            .rows
            .iter()
            .zip(&next.rows)
            .filter_map(|(left, right)| Some(width - left.as_ref()?.right + right.as_ref()?.left));
        if separations.clone().count() < 12 {
            return None;
        }
        let nearest = separations.clone().reduce(f64::min)?;
        Some((clean(weighted(separations, cap * 0.06)?), nearest))
    }
}
