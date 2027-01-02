//! Simple, disjoint closed contours in font coordinates (y increases upwards).
//! Validate the source and the rounded outline in the same order. Require equal
//! results before applying the reversals. Fail closed on unresolved near contacts.

use kurbo::{BezPath, CubicBez, ParamCurve, PathEl, Point, Rect, Shape};

// Comparisons use font units. The importer imposes tighter page bounds.
const EPS: f64 = 1e-7;
const LIMITS: Rect = Rect::new(-32768., -32768., 32767., 32767.);
const MAX_PIECES: usize = 2048;
const TOO_COMPLEX: &str = "outline too complex to check for intersections";
type Check<T> = Result<T, Problem>;

#[derive(Debug, PartialEq)]
pub(super) struct Problem {
    reason: &'static str,
    at: Option<Point>,
}
impl From<&'static str> for Problem {
    fn from(reason: &'static str) -> Self {
        Self { reason, at: None }
    }
}

impl Problem {
    fn near(reason: &'static str, point: Point) -> Self {
        Self {
            reason,
            at: Some(point),
        }
    }

    pub(super) fn location(&self, baseline: i16) -> Option<[f64; 2]> {
        self.at.map(|p| [p.x, f64::from(baseline) - p.y])
    }

    pub(super) fn svg(self, baseline: i16) -> String {
        match self.at {
            None => self.reason.to_string(),
            Some(p) => format!(
                "{} near SVG x={:.2}, y={:.2}",
                self.reason,
                p.x,
                f64::from(baseline) - p.y
            ),
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Orientation {
    pub reverse: bool,
    // Changing the parent of a hole can leave its depth unchanged.
    inside: u32,
}

pub(super) fn validate(paths: &[BezPath], even_odd: bool) -> Check<Vec<Orientation>> {
    if !(1..=32).contains(&paths.len()) {
        return Err("expected 1 to 32 contours".into());
    }
    let mut pieces = Vec::new();
    let mut starts = Vec::new();
    for path in paths {
        let [PathEl::MoveTo(p), body @ .., PathEl::ClosePath] = path.elements() else {
            return Err("close each contour".into());
        };
        if body.len() > MAX_PIECES {
            return Err(TOO_COMPLEX.into());
        }
        if body
            .iter()
            .any(|e| matches!(e, PathEl::MoveTo(_) | PathEl::ClosePath))
        {
            return Err("expected one subpath per contour".into());
        }
        if !path.is_finite() || !LIMITS.contains_rect(path.control_box()) {
            return Err("contour coordinates outside the font range".into());
        }
        let area = path.area();
        if area.abs() < 1.0 {
            return Err(Problem::near("contour area below one square font unit", *p));
        }
        starts.push((*p, area > 0.));
        let first = pieces.len();
        for seg in path.segments() {
            split(seg.to_cubic(), 20, &mut pieces)?;
        }
        // Make adjacency explicit, including a closing line supplied by Z.
        pieces.last_mut().ok_or("empty contour")?.1 = first;
    }
    let mut budget = 3_000_000;
    for (i, &(a, next)) in pieces.iter().enumerate() {
        for (j, &(b, other)) in pieces[..i].iter().enumerate() {
            separate(a, b, next == j, other == i, 64, &mut budget)?;
        }
    }

    // Disjoint simple boundaries: a single point now identifies all ancestors.
    let mut result = Vec::new();
    for (i, (p, ccw)) in starts.into_iter().enumerate() {
        let mut inside = 0_u32;
        let mut outside = 0;
        for (j, path) in paths.iter().enumerate() {
            if i != j {
                let w = path.winding(p);
                if w != 0 {
                    inside |= 1 << j;
                    outside += w;
                }
            }
        }
        let sign = if ccw { 1 } else { -1 };
        if !even_odd && outside != 0 && outside + sign != 0 {
            return Err(Problem::near(
                "nonzero fill inks both sides of a contour. Unite the shapes or correct the winding",
                p,
            ));
        }
        // TrueType uses clockwise exteriors and counterclockwise holes.
        result.push(Orientation {
            reverse: ccw == inside.count_ones().is_multiple_of(2),
            inside,
        });
    }
    Ok(result)
}

// Ordered control points along the chord imply strictly monotone projection,
// ruling out a loop even within one cubic. Refine when this test is inconclusive.
fn split(c: CubicBez, depth: u8, pieces: &mut Vec<(CubicBez, usize)>) -> Check<()> {
    if pieces.len() >= MAX_PIECES {
        return Err(TOO_COMPLEX.into());
    }
    let d = c.p3 - c.p0;
    let steps = [c.p1 - c.p0, c.p2 - c.p1, c.p3 - c.p2];
    if d.hypot() > EPS && steps.iter().all(|v| d.dot(*v) >= 0.) {
        pieces.push((c, pieces.len() + 1));
        return Ok(());
    }
    if depth == 0 || steps.iter().all(|v| v.hypot() <= EPS) {
        return Err(Problem::near("collapsed or ambiguous curve", c.p0));
    }
    let (a, b) = c.subdivide();
    split(a, depth - 1, pieces)?;
    split(b, depth - 1, pieces)
}

// An adjacent pair may share exactly its join. Look for a line through that
// point with the two control hulls strictly to opposite sides except at the join.
fn clean_join(a: CubicBez, b: CubicBez) -> bool {
    let p = a.p3;
    if p.distance(a.p0) <= EPS || p.distance(b.p3) <= EPS {
        return false;
    }
    let n = (p - a.p0).normalize() + (b.p3 - p).normalize();
    [a.p0, a.p1, a.p2]
        .iter()
        .all(|&q| q == p || n.dot(p - q) > EPS)
        && [b.p1, b.p2, b.p3]
            .iter()
            .all(|&q| q == p || n.dot(q - p) > EPS)
}

fn bounds(c: CubicBez) -> Rect {
    Rect::from_points(c.p0, c.p3).union_pt(c.p1).union_pt(c.p2)
}

// A Bézier cannot leave its control hull. Subdivide the larger box until we
// establish separation. Only the child retaining the join may still share it.
fn separate(
    a: CubicBez,
    b: CubicBez,
    ab: bool,
    ba: bool,
    depth: u8,
    budget: &mut usize,
) -> Check<()> {
    *budget = budget.checked_sub(1).ok_or(TOO_COMPLEX)?;
    let x = bounds(a);
    let y = bounds(b);
    if x.x1 + EPS < y.x0
        || y.x1 + EPS < x.x0
        || x.y1 + EPS < y.y0
        || y.y1 + EPS < x.y0
        || (ab && clean_join(a, b))
        || (ba && clean_join(b, a))
    {
        return Ok(());
    }
    if depth == 0 {
        return Err(Problem::near(
            "contours cross, touch, or come too close to distinguish",
            x.center(),
        ));
    }
    let (a, b, ab, ba) = if x.width() + x.height() > y.width() + y.height() {
        (a, b, ab, ba)
    } else {
        (b, a, ba, ab)
    };
    let (left, right) = a.subdivide();
    separate(left, b, false, ba, depth - 1, budget)?;
    separate(right, b, ab, false, depth - 1, budget)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn path(d: &str) -> BezPath {
        BezPath::from_svg(d).unwrap()
    }

    #[test]
    fn preserve_islands_and_respect_fill_rule() {
        let mut paths = [
            path("M3 3H7V7H3Z"),
            path("M4 4H6V6H4Z"),
            path("M0 0H10V10H0Z"),
            path("M20 0V4H24V0Z"),
        ];
        assert!(validate(&paths, false).is_err()); // The counter is ink under nonzero.
        let plan = validate(&paths, true).unwrap();
        let flips = |plan: &[Orientation]| plan.iter().map(|o| o.reverse).collect::<Vec<_>>();
        assert_eq!(flips(&plan), [false, true, true, false]);
        for (p, o) in paths.iter_mut().zip(plan) {
            if o.reverse {
                *p = p.reverse_subpaths();
            }
        }
        assert_eq!(flips(&validate(&paths, false).unwrap()), [false; 4]);
        assert_eq!(validate(&paths, true), validate(&paths, false));
    }

    #[test]
    fn changing_the_parent_changes_the_plan_at_constant_depth() {
        let mut paths = [
            path("M0 0H10V10H0Z"),
            path("M20 0H30V10H20Z"),
            path("M2 2V8H8V2Z"),
        ];
        let old = validate(&paths, false).unwrap();
        paths[2] = path("M22 2V8H28V2Z");
        let new = validate(&paths, false).unwrap();
        assert_eq!(old[2].reverse, new[2].reverse);
        assert_ne!(old, new);
    }

    #[test]
    fn allow_smooth_joins_and_implicit_close() {
        for d in [
            "M0 0C100 100 -100 100 0 0Z",
            "M0 0Q50 50 100 0Q50 -50 0 0Z",
            "M0 0C0 0 0 50 50 50H100V0Z",
            "M0 0Q10 20 20 0Z",
            "M0 0H10H20V20H0Z",
        ] {
            validate(&[path(d)], false).unwrap_or_else(|e| panic!("{d}: {e:?}"));
        }
    }

    #[test]
    fn crossing_and_retracing_can_have_substantial_area() {
        for d in [
            "M0 0L20 20H0L14 0Z",         // asymmetric bow tie
            "M0 0H30H12V20H0Z",           // retraced line
            "M0 0Q20 20 20 0L0 5Z",       // adjacent edges meet twice
            "M0 0C100 100 -80 100 20 0Z", // loop inside one cubic
            "M0 0L0 0H10V10H0Z",          // collapsed segment
            "M0 0Q10 0 5 0V10H0Z",        // backtracking inside a quadratic
            "M0 0H10V10H0L5 0Z",          // closing line retraces first line
        ] {
            let p = path(d);
            assert!(p.area().abs() > 1., "{d}");
            assert!(validate(&[p], true).is_err(), "{d}");
        }
    }

    #[test]
    fn tangencies_and_rounding_collisions() {
        let arch = path("M0 0Q5 10 10 0Z");
        let pair = |d| validate(&[arch.clone(), path(d)], true);
        assert!(pair("M1 5.1H9V9H1Z").is_ok());
        for d in [
            "M1 5H9V9H1Z",      // rounded top touches a line
            "M0 10Q5 0 10 10Z", // two curves kiss
            "M1 4H9V9H1Z",      // crossing
            "M1 0H9V-10H1Z",    // coincident section
            "M10 0H20V10H10Z",  // shared endpoint
            "M0 0Q5 10 10 0Z",  // duplicate
        ] {
            assert!(pair(d).is_err(), "{d}");
        }
        assert!(validate(&[path("M.1 0H.45V9H.1Z")], false).is_ok());
        assert!(validate(&[path("M0 0H0V9H0Z")], false).is_err());
    }

    #[test]
    fn malformed_and_unbounded_inputs() {
        let square = path("M0 0H10V10H0Z");
        assert!(validate(&[], false).is_err());
        assert!(validate(&vec![square.clone(); 33], false).is_err());
        let mut long = square.clone();
        long.pop();
        for _ in 0..MAX_PIECES {
            long.line_to((10., 0.));
        }
        long.close_path();
        assert_eq!(validate(&[long], false), Err(TOO_COMPLEX.into()));
        let mut invalid = square;
        invalid.pop();
        invalid.line_to((f64::NAN, 1.));
        invalid.close_path();
        for p in [
            BezPath::new(),
            invalid,
            path("M0 0Z"),
            path("M0 0H10V10"),
            path("M0 0H10V10ZM2 2H5V5Z"),
            path("M0 0H40000V30Z"),
        ] {
            assert!(validate(&[p], false).is_err());
        }
    }
}
