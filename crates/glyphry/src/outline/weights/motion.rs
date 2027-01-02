//! Check separate contours between the usual quarter positions. A point of
//! a quadratic varies linearly between the two staged drawings. If two
//! control boxes are ordered in the same direction at both ends of an
//! interval, their curves stay separated throughout that interval.
//!
//! Recursively split uncertain regions in time and on the curves. Always
//! run the existing validator on an actual drawing before reporting a
//! contact. Use the positive F2DOT14 grid of our one-sided linear axes.
use super::{Drawing, contours};
use kurbo::{BezPath, CubicBez, ParamCurve, PathEl, Rect};

pub(super) const STEPS: u16 = 1 << 14;

pub(super) struct Issue {
    pub tick: Option<u16>,
    pub svg: Option<[f64; 2]>,
    pub message: String,
}

impl From<&str> for Issue {
    fn from(message: &str) -> Self {
        Self {
            tick: None,
            svg: None,
            message: message.to_string(),
        }
    }
}

impl Issue {
    pub fn percent(&self) -> Option<f64> {
        self.tick.map(|t| 100. * f64::from(t) / f64::from(STEPS))
    }
    pub fn description(&self) -> String {
        match self.percent() {
            Some(p) => format!("{p}%: {}", self.message),
            None => self.message.clone(),
        }
    }
}

type Check<T> = Result<T, Issue>;

fn mix(a: &[BezPath], b: &[BezPath], t: f64) -> Check<Vec<BezPath>> {
    let mut drawings = Vec::new();
    let mix = |x: kurbo::Point, y| x.lerp(y, t);
    for (l, r) in a.iter().zip(b) {
        use PathEl::*;
        let mut path = BezPath::new();
        if l.elements().len() != r.elements().len() {
            return Err("different closing edges".into());
        }
        for (x, y) in l.iter().zip(r.iter()) {
            match (x, y) {
                (MoveTo(p), MoveTo(q)) => path.move_to(mix(p, q)),
                (LineTo(p), LineTo(q)) => path.line_to(mix(p, q)),
                (QuadTo(p, end), QuadTo(q, to)) => path.quad_to(mix(p, q), mix(end, to)),
                (ClosePath, ClosePath) => path.close_path(),
                _ => return Err("different segment types".into()),
            }
        }
        drawings.push(path);
    }
    Ok(drawings)
}

// Compare the same edge at the start and end of a time interval.
#[derive(Clone, Copy)]
struct Edge(CubicBez, CubicBez);
impl Edge {
    fn split(self) -> [Self; 2] {
        let (p, q) = self.0.subdivide();
        let (r, s) = self.1.subdivide();
        [Self(p, r), Self(q, s)]
    }
    fn bounds(self) -> [Rect; 2] {
        [self.0, self.1].map(|c| Rect::from_points(c.p0, c.p3).union_pt(c.p1).union_pt(c.p2))
    }
}

fn separated([p, q]: [Rect; 2], [r, s]: [Rect; 2]) -> bool {
    let order = |a: Rect, b: Rect| {
        let e = 1e-7;
        [
            a.x1 + e < b.x0,
            b.x1 + e < a.x0,
            a.y1 + e < b.y0,
            b.y1 + e < a.y0,
        ]
    };
    order(p, r)
        .into_iter()
        .zip(order(q, s))
        .any(|(a, b)| a && b)
}

fn clear(a: Edge, b: Edge, depth: u8, budget: &mut usize) -> Check<bool> {
    *budget = budget
        .checked_sub(1)
        .ok_or("contour motion too complex to resolve. Simplify the moving contours")?;
    let x = a.bounds();
    let y = b.bounds();
    if separated(x, y) {
        return Ok(true);
    }
    if depth == 0 {
        return Ok(false);
    }
    // Try the longer edge first. An inconclusive result at the depth
    // limit sends this interval back for subdivision on the axis.
    let span = |bs: [Rect; 2]| {
        bs.into_iter()
            .map(|r| r.width() + r.height())
            .fold(0., f64::max)
    };
    let (large, small) = if span(x) > span(y) { (a, b) } else { (b, a) };
    let [l, r] = large.split();
    Ok(clear(l, small, depth - 1, budget)? && clear(r, small, depth - 1, budget)?)
}

fn clear_interval(left: &[BezPath], right: &[BezPath], budget: &mut usize) -> Check<bool> {
    let mut previous = Vec::new();
    for (start, end) in left.iter().zip(right) {
        let before = previous.len();
        // Kurbo may omit a zero-length line from ClosePath. All
        // implicit closing edges are last, so never drop a moving one.
        let mut first = start.segments();
        let mut last = end.segments();
        loop {
            let current = match (first.next(), last.next()) {
                (Some(a), Some(b)) => Edge(a.to_cubic(), b.to_cubic()),
                (None, None) => break,
                _ => return Ok(false),
            };
            for &other in &previous[..before] {
                if !clear(current, other, 18, budget)? {
                    return Ok(false);
                }
            }
            previous.push(current);
        }
    }
    Ok(true)
}

struct Scan {
    baseline: i16,
    original: Vec<contours::Orientation>,
    budget: usize,
}

impl Scan {
    fn validate(&self, tick: u16, paths: &[BezPath]) -> Check<()> {
        let (message, svg) = match contours::validate(paths, false) {
            Ok(state) if state == self.original => return Ok(()),
            Ok(_) => ("nesting or direction changed".to_owned(), None),
            Err(e) => {
                let svg = e.location(self.baseline);
                (e.svg(self.baseline), svg)
            }
        };
        Err(Issue {
            tick: Some(tick),
            svg,
            message,
        })
    }

    fn between(&mut self, lo: u16, hi: u16, left: &[BezPath], right: &[BezPath]) -> Check<()> {
        if hi - lo <= 1 || clear_interval(left, right, &mut self.budget)? {
            return Ok(());
        }
        let tick = (hi + lo) / 2;
        let middle = mix(left, right, 0.5)?;
        self.validate(tick, &middle)?;
        self.between(lo, tick, left, &middle)?;
        self.between(tick, hi, &middle, right)
    }
}

pub(super) fn check(a: &Drawing, b: &Drawing, baseline: i16) -> Check<()> {
    if a.paths == b.paths {
        return Ok(());
    }
    let mut scan = Scan {
        baseline,
        original: contours::validate(&a.paths, false).map_err(|_| "invalid first master")?,
        budget: 2_000_000,
    };
    // Retain the existing whole-drawing checks, including self-intersection.
    let mut inner = Vec::new();
    for quarter in 1..4 {
        let paths = mix(&a.paths, &b.paths, f64::from(quarter) / 4.)?;
        scan.validate(quarter * (STEPS / 4), &paths)?;
        inner.push(paths);
    }
    if a.paths.len() > 1 {
        let drawings = [&a.paths, &inner[0], &inner[1], &inner[2], &b.paths];
        for (i, pair) in drawings.windows(2).enumerate() {
            let lo = i as u16 * (STEPS / 4);
            scan.between(lo, lo + STEPS / 4, pair[0], pair[1])?;
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use kurbo::Shape;

    fn shape(x: f64, y: f64) -> Drawing {
        let moving = Rect::new(x, y, x + 2., y + 2.).to_path(0.1);
        let fixed = Rect::new(127., 10., 129., 12.).to_path(0.1);
        Drawing {
            paths: vec![fixed, moving],
            ..Default::default()
        }
    }

    #[test]
    fn find_a_contact_between_consecutive_whole_percentages() {
        // Contact occurs from 12.55 to 12.95 percent. The endpoints
        // use the half units available at implied quadratic points.
        let a = shape(-0.5, 11.);
        let b = shape(999.5, 11.);
        let issue = check(&a, &b, 700).unwrap_err();
        let p = issue.percent().unwrap();
        assert!((12.55..=12.95).contains(&p), "{p}");
        assert!(issue.svg.is_some());
        // The same motion with one unit of daylight should be safe.
        assert!(check(&shape(-0.5, 13.), &shape(999.5, 13.), 700).is_ok());
    }

    #[test]
    fn control_boxes_need_not_be_disjoint_for_safe_motion() {
        let moving = |x: f64| {
            let arch = BezPath::from_svg("M0 10Q100 200 200 10L200 0L0 0Z").unwrap();
            let dot = Rect::new(x, 110., x + 8., 136.).to_path(0.1);
            Drawing {
                paths: vec![arch, dot],
                ..Default::default()
            }
        };
        assert!(check(&moving(0.), &moving(190.), 700).is_ok());
    }
}
