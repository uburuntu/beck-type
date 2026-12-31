//! Positive area in the intersection of two nonzero fills, after nearest
//! found contact. Each glyph has simple, pairwise disjoint contours.
//! Split into open horizontal bands at every vertex and y extremum.
//! Within one band each edge is x(y), and validation fixes the order
//! of edges from the same glyph. Horizontal edges cannot add area.
use super::quad;
use kurbo::{BezPath, ParamCurveNearest, Point, QuadBez, Shape, Vec2};

// Separate the order comparison from the more conservative witness check.
const ORDER_EPS: f64 = 1e-10;
const TOL: f64 = 1e-8;

#[derive(Debug, Clone, Copy, PartialEq)]
pub(super) enum Ink {
    /// Interior witness in both fills, relative to the left origin.
    Overlap(Point),
    /// No positive area resolved above the numerical tolerance.
    NoOverlap,
    /// Inconclusive witness, exhausted precision, or work limit.
    Uncertain,
}

#[derive(Clone, Copy)]
struct Edge {
    q: QuadBez,
    side: usize,
    sign: i32,
}

// Each non-horizontal piece has strictly increasing y after reversal.
// Split only at the (possible) interior horizontal tangent.
fn append(edges: &mut Vec<Edge>, mut q: QuadBez, side: usize, shift: Vec2) {
    let a = q.p1.y - q.p0.y;
    let b = q.p2.y - q.p1.y;
    if a * b < 0. {
        let t = a / (a - b);
        let v = q.p0.lerp(q.p1, t);
        let w = q.p1.lerp(q.p2, t);
        // Rounded TrueType coordinates are integral or half-integral. A
        // single rounded division keeps coincident, resegmented extrema
        // at the same y. Translate only after splitting.
        let y = (q.p0.y * q.p2.y - q.p1.y * q.p1.y) / (b - a);
        let p = Point::new(v.lerp(w, t).x, y);
        let first = QuadBez::new(q.p0, Point::new(v.x, y), p);
        append(edges, first, side, shift);
        q = QuadBez::new(p, Point::new(w.x, p.y), q.p2);
    }
    if q.p0.y == q.p2.y {
        return;
    }
    let sign = if q.p0.y < q.p2.y {
        1
    } else {
        std::mem::swap(&mut q.p0, &mut q.p2);
        -1
    };
    q.p0 += shift;
    q.p1 += shift;
    q.p2 += shift;
    edges.push(Edge { q, side, sign });
}

impl Edge {
    // Rationalized quadratic root. The discriminant interpolates
    // between the squared y derivatives at the endpoints.
    fn parameter(self, y: f64) -> f64 {
        let q = self.q;
        if y <= q.p0.y {
            return 0.;
        }
        if y >= q.p2.y {
            return 1.;
        }
        let a = q.p1.y - q.p0.y;
        let b = q.p2.y - q.p1.y;
        let d = y - q.p0.y;
        let disc = ((q.p2.y - y) * a * a + d * b * b) / (q.p2.y - q.p0.y);
        d / (a + disc.sqrt())
    }

    fn sample(self, lo: f64, y: f64, hi: f64) -> Sample {
        let q = self.q;
        let t0 = self.parameter(lo);
        let t1 = self.parameter(hi);
        let a = (q.p2 - q.p1) - (q.p1 - q.p0);
        let x = |t: f64| q.p0.x + t * (2. * (q.p1.x - q.p0.x) + a.x * t);
        let x0 = x(t0);
        let x1 = x(t1);
        // Relative to the line joining the endpoints, horizontal error
        // x(t) - chord_x(y(t)) is quadratic with roots at t0 and t1.
        // Its signed extremum is at their midpoint.
        let dt2 = (t1 - t0).powi(2);
        let skew = a.y * dt2 / (hi - lo);
        let deviation = 0.25 * (skew * (x1 - x0) - dt2 * a.x);
        Sample {
            side: self.side,
            sign: self.sign,
            x0,
            x1,
            deviation,
            skew,
            x: x(self.parameter(y)),
        }
    }
}

struct Sample {
    side: usize,
    sign: i32,
    x0: f64,
    x1: f64,
    x: f64,
    deviation: f64,
    skew: f64,
}

impl Sample {
    // Upper bound on self.x(y) - other.x(y) across the entire band.
    fn may_pass(&self, other: &Self, tol: f64) -> bool {
        let gap = (self.x0 - other.x0).max(self.x1 - other.x1);
        let (a, b) = (self.deviation, other.deviation);
        if gap + a.max(0.) - b.min(0.) <= tol {
            return false;
        }
        // Sharpen the bound when two edges nearly coincide. On each
        // subarc normalize t,y to [0,1], giving y = t - skew*t*(1-t).
        // At equal y, |Δt| <= |Δskew| since |dt/dskew| <= 1. Thus
        // their normalized errors 4t(1-t) differ by at most 4|Δskew|.
        let scale = 4. * (self.skew - other.skew).abs();
        gap + (a - b).max(0.) + scale * a.abs().min(b.abs()) > tol
    }
}

pub(super) fn overlap(left: &[BezPath], right: &[BezPath], offset: Vec2) -> Ink {
    let mut edges = Vec::new();
    for (side, (paths, shift)) in [(left, Vec2::ZERO), (right, offset)]
        .into_iter()
        .enumerate()
    {
        for seg in paths.iter().flat_map(BezPath::segments) {
            append(&mut edges, quad(seg, Vec2::ZERO), side, shift);
        }
    }
    let mut ys: Vec<_> = edges.iter().flat_map(|e| [e.q.p0.y, e.q.p2.y]).collect();
    ys.sort_unstable_by(f64::total_cmp);
    ys.dedup();
    let mut todo: Vec<_> = ys.windows(2).map(|w| (w[0], w[1])).collect();
    let mut row = Vec::new();
    // Charge full scans and witness checks, including horizontal segments.
    let cost = left
        .iter()
        .chain(right)
        .map(|p| p.elements().len())
        .sum::<usize>();
    let mut budget = 0..(4_000_000 / cost.max(1));
    let mut result = Ink::NoOverlap;
    while let Some((lo, hi)) = todo.pop() {
        if budget.next().is_none() {
            return Ink::Uncertain;
        }
        let y = lo.midpoint(hi);
        if y <= lo || y >= hi {
            result = Ink::Uncertain;
            continue;
        }
        row.clear();
        row.extend(
            edges
                .iter()
                .filter(|e| e.q.p0.y < y && y < e.q.p2.y)
                .map(|e| e.sample(lo, y, hi)),
        );
        row.sort_unstable_by(|a, b| a.x.total_cmp(&b.x));
        let mut winding = [0, 0];
        let mut split = false;
        for pair in row.windows(2) {
            let (a, b) = (&pair[0], &pair[1]);
            winding[a.side] += a.sign;
            if winding[0] != 0 && winding[1] != 0 {
                if b.x - a.x > 2. * TOL {
                    if budget.next().is_none() {
                        return Ink::Uncertain;
                    }
                    let p = Point::new(a.x.midpoint(b.x), y);
                    if inside(left, p) && inside(right, p - offset) {
                        return Ink::Overlap(p);
                    }
                } else {
                    split |= b.may_pass(a, 2. * TOL);
                }
                if b.x - a.x > ORDER_EPS {
                    result = Ink::Uncertain;
                }
            } else if a.side != b.side {
                split |= a.may_pass(b, ORDER_EPS);
            }
        }
        // Without an order change, the same winding intervals hold
        // everywhere in this band. Refine only a potential inversion.
        if split {
            todo.extend([(lo, y), (y, hi)]);
        }
    }
    result
}

fn inside(paths: &[BezPath], p: Point) -> bool {
    paths.iter().map(|q| q.winding(p)).sum::<i32>() != 0
        && paths
            .iter()
            .flat_map(BezPath::segments)
            .all(|s| s.nearest(p, TOL).distance_sq > TOL * TOL)
}

#[cfg(test)]
mod tests;
