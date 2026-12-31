//! Minimum Euclidean separation of two validated, rounded TrueType drawings.
mod topology;
use kurbo::{
    BezPath, Line, ParamCurve, ParamCurveNearest, PathEl, PathSeg, Point, QuadBez, Rect, Shape,
    Vec2,
};
use topology::Ink;

// Ordinary gaps need sub-unit accuracy. Resolve potential contact more finely.
const EPS: f64 = 0.001;
pub(super) const TOUCH: f64 = 1e-8;

#[derive(Debug, Copy, Clone, PartialEq, Eq, serde::Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Relation {
    Separate,
    Touch,
    Overlap,
    Uncertain,
}

pub(super) fn measure(
    left: &[BezPath],
    right: &[BezPath],
    offset: Vec2,
) -> Option<(Relation, Gap)> {
    let mut gap = nearest(left, right, offset)?;
    let relation = if gap.distance > 0. {
        Relation::Separate
    } else {
        match topology::overlap(left, right, offset) {
            Ink::Overlap(point) => {
                gap.left = point;
                gap.right = point;
                Relation::Overlap
            }
            Ink::NoOverlap => Relation::Touch,
            Ink::Uncertain => Relation::Uncertain,
        }
    };
    Some((relation, gap))
}

#[derive(Debug, Copy, Clone)]
pub(super) struct Gap {
    pub distance: f64,
    pub left: Point,
    pub right: Point,
}

/// The offset is the right origin minus the left. Both points are relative to
/// the left origin. A blank has no gap. If ink touches or overlaps (within
/// 1e-8 font units), the distance is zero. Containment gives one common ink
/// point, since disjoint boundaries have no crossing to mark.
fn nearest(left: &[BezPath], right: &[BezPath], offset: Vec2) -> Option<Gap> {
    let mut best = Gap {
        distance: f64::INFINITY,
        left: Point::ZERO,
        right: Point::ZERO,
    };
    // Start at the facing edges. One close candidate can then exclude
    // large portions of either drawing from the rest of the search.
    let ordered = |paths: &[BezPath], delta: Vec2, key: fn(Rect) -> f64| {
        let mut edges: Vec<_> = paths
            .iter()
            .flat_map(BezPath::segments)
            .map(|s| {
                let q = quad(s, delta);
                (key(bounds(q)), q)
            })
            .collect();
        edges.sort_unstable_by(|a, b| a.0.total_cmp(&b.0));
        edges
    };
    let l = ordered(left, Vec2::ZERO, |r| r.x1);
    let r = ordered(right, offset, |r| r.x0);
    let min_right = r.first()?.0;
    let max_left = l.last()?.0;
    // A single pair can already contain millions of pairs of segments.
    // Never report a clear gap when the search has to stop early.
    let mut budget = 4_000_000;
    for &(x, a) in l.iter().rev() {
        if min_right - x >= best.distance {
            break;
        }
        for &(y, b) in &r {
            if y - x >= best.distance {
                break;
            }
            search(a, b, &mut best, &mut budget, 60)?;
            if best.distance <= TOUCH {
                best.distance = 0.;
                return Some(best);
            }
        }
    }
    if min_right > max_left {
        return Some(best);
    }
    // Without boundary intersections each contour has constant winding in
    // the other drawing. Check a point per contour, including detached dots.
    let inside = |paths: &[BezPath], other: &[BezPath], delta: Vec2| {
        paths.iter().find_map(|path| {
            let PathEl::MoveTo(p) = path.elements()[0] else {
                unreachable!()
            };
            (other.iter().map(|q| q.winding(p + delta)).sum::<i32>() != 0).then_some(p)
        })
    };
    if let Some(p) =
        inside(left, right, -offset).or_else(|| inside(right, left, offset).map(|p| p + offset))
    {
        return Some(Gap {
            distance: 0.,
            left: p,
            right: p,
        });
    }
    Some(best)
}

fn quad(segment: PathSeg, delta: Vec2) -> QuadBez {
    match segment {
        PathSeg::Line(l) => QuadBez::new(l.p0 + delta, l.midpoint() + delta, l.p1 + delta),
        PathSeg::Quad(q) => QuadBez::new(q.p0 + delta, q.p1 + delta, q.p2 + delta),
        PathSeg::Cubic(_) => unreachable!("rounded outlines are quadratic"),
    }
}

// Segments either cross or attain a minimum at an endpoint of one of them.
// Projection also handles coincident and partially overlapping lines.
fn closest(a: Line, b: Line) -> (f64, f64, f64) {
    // A fixed determinant cutoff treats the tiny chords near a tangency
    // as parallel. The projection below would then overestimate their
    // separation and could prune an actual intersection.
    let u = a.p1 - a.p0;
    let v = b.p1 - b.p0;
    let det = u.cross(v);
    if det != 0. {
        let delta = b.p0 - a.p0;
        let s = delta.cross(v) / det;
        let t = delta.cross(u) / det;
        if (0. ..=1.).contains(&s) && (0. ..=1.).contains(&t) {
            return (0., s, t);
        }
    }
    let p = b.nearest(a.p0, 0.);
    let q = b.nearest(a.p1, 0.);
    let r = a.nearest(b.p0, 0.);
    let s = a.nearest(b.p1, 0.);
    [
        (p.distance_sq, 0., p.t),
        (q.distance_sq, 1., q.t),
        (r.distance_sq, r.t, 0.),
        (s.distance_sq, s.t, 1.),
    ]
    .into_iter()
    .min_by(|x, y| x.0.total_cmp(&y.0))
    .unwrap()
}

fn bounds(q: QuadBez) -> Rect {
    Rect::from_points(q.p0, q.p2).union_pt(q.p1)
}

fn search(a: QuadBez, b: QuadBez, best: &mut Gap, budget: &mut usize, depth: u8) -> Option<()> {
    *budget = budget.checked_sub(1)?;
    let depth = depth.checked_sub(1)?;
    let (x, y) = (bounds(a), bounds(b));
    let dx = (x.x0 - y.x1).max(y.x0 - x.x1).max(0.);
    let dy = (x.y0 - y.y1).max(y.y0 - x.y1).max(0.);
    // min_gap policies use whole font units. Near an integer, refine
    // the bound so rounding a witness up cannot hide a narrow miss.
    let tolerance = |gap: f64| {
        if (gap - gap.round()).abs() <= EPS * 2. {
            TOUCH
        } else {
            EPS
        }
    };
    if dx * dx + dy * dy >= (best.distance - tolerance(best.distance)).powi(2)
        || best.distance <= TOUCH
    {
        return Some(());
    }

    let l = Line::new(a.p0, a.p2);
    let r = Line::new(b.p0, b.p2);
    let (chord_sq, s, t) = closest(l, r);
    let left = a.eval(s);
    let right = b.eval(t);
    let distance = left.distance(right);
    if distance < best.distance {
        *best = Gap {
            distance,
            left,
            right,
        };
    }

    // At parameter t, Q(t) - chord(t) = 2t(1-t) (control - midpoint).
    // Subtract both maximum deviations for a lower bound. Each bisection
    // quarters the subdivided curve's deviation.
    let da = 0.5 * a.p1.distance(l.midpoint());
    let db = 0.5 * b.p1.distance(r.midpoint());
    if da + db == 0.
        || best.distance <= TOUCH
        || best.distance <= chord_sq.sqrt() - da - db + tolerance(best.distance)
    {
        return Some(());
    }
    if da > db {
        let (u, v) = a.subdivide();
        search(u, b, best, budget, depth)?;
        search(v, b, best, budget, depth)?;
    } else {
        let (u, v) = b.subdivide();
        search(a, u, best, budget, depth)?;
        search(a, v, best, budget, depth)?;
    }
    Some(())
}

#[cfg(test)]
mod tests;
