//! Preserve the fractional implied midpoints between consecutive TrueType
//! controls. Rounding each such midpoint separately changes the drawing.
use super::{Page, contours};
use kurbo::{BezPath, CubicBez, ParamCurve, PathEl, PathSeg, Point, QuadSpline, Shape};
use serde::Serialize;
use std::collections::BTreeMap;
use svgtypes::{PathSegment as Raw, SimplePathSegment as Segment};

type Coord = [i16; 2];
// The first record is moveTo. Then one point means lineTo, more than one
// means qCurveTo with one or more controls and a final on-curve point.
pub(super) type Pen = Vec<Vec<Coord>>;

#[derive(Default, Clone, Serialize)]
pub(crate) struct Drawing {
    pub width: u16,
    pub left: i16,
    pub contours: Vec<Pen>,
    #[serde(skip)]
    pub paths: Vec<BezPath>,
    #[serde(skip)]
    pub round_turns: Vec<RoundedTurn>,
}

#[derive(Clone)]
pub(crate) struct RoundedTurn {
    pub at: Point,
    pub source_degrees: f64,
    pub turn_degrees: f64,
}

fn quadratic_joins(path: &BezPath) -> impl Iterator<Item = [Point; 3]> + '_ {
    let mut before = path.segments().last();
    path.segments().filter_map(move |after| {
        let previous = before.replace(after)?;
        let (PathSeg::Quad(a), PathSeg::Quad(b)) = (previous, after) else {
            return None;
        };
        (a.end() == b.start()).then_some([a.p1, a.p2, b.p1])
    })
}

fn turn([before, at, after]: [Point; 3]) -> Option<f64> {
    let a = at - before;
    let b = after - at;
    (a.hypot() > 1e-8 && b.hypot() > 1e-8).then(|| a.cross(b).atan2(a.dot(b)).abs().to_degrees())
}

fn rounded_turns(source: &BezPath, output: &BezPath) -> Vec<RoundedTurn> {
    // Compare matching explicit quadratic joins. The two rounded control
    // points identify the same join even when the contour starts there.
    // A TrueType implied midpoint that survives conversion stays smooth.
    let smooth: BTreeMap<_, _> = quadratic_joins(source)
        .filter_map(|pts| turn(pts).filter(|&n| n <= 0.5).map(|n| (pts.map(round), n)))
        .collect();
    quadratic_joins(output)
        .filter_map(|pts| {
            let &source_degrees = smooth.get(&pts.map(round))?;
            let turn_degrees = turn(pts).filter(|&n| n >= 12.)?;
            Some(RoundedTurn {
                at: pts[1],
                source_degrees,
                turn_degrees,
            })
        })
        .collect()
}

/// Measure in local SVG coordinates at both the raw and final ink stages.
pub(super) fn excess(page: Page, width: u16, ink: kurbo::Rect) -> Vec<(&'static str, f64)> {
    let top = f64::from(page.top);
    [
        ("top", top - ink.y0),
        ("bottom", ink.y1 - top - f64::from(page.height)),
        ("left", -ink.x0),
        ("right", ink.x1 - f64::from(width)),
    ]
    .into_iter()
    .filter(|(_, amount)| *amount > 1e-6)
    .collect()
}

pub(super) fn check_bounds(page: Page, width: u16, paths: &[BezPath]) -> Result<(), String> {
    let Some(b) = paths
        .iter()
        .map(Shape::bounding_box)
        .reduce(|a, b| a.union(b))
    else {
        return Ok(());
    };
    let base = f64::from(page.baseline);
    let ink = kurbo::Rect::new(b.x0, base - b.y1, b.x1, base - b.y0);
    let outside = excess(page, width, ink);
    if outside.is_empty() {
        return Ok(());
    }
    let sides = outside
        .iter()
        .map(|(side, amount)| format!("{side} by {amount:.6}"))
        .collect::<Vec<_>>()
        .join(", ");
    Err(format!(
        "ink extends outside the SVG page ({sides} units). Check local x {:.2} to {:.2}, y {:.2} to {:.2} and advance {width}",
        ink.x0, ink.x1, ink.y0, ink.y1
    ))
}

pub(super) fn round(p: Point) -> Coord {
    [(p.x + 0.5).floor() as i16, (p.y + 0.5).floor() as i16]
}
fn point([x, y]: Coord) -> Point {
    Point::new(f64::from(x), f64::from(y))
}

fn reverse(pen: &Pen) -> Pen {
    let start = pen[0][0];
    let mut result = vec![vec![start]];
    let end = *pen.last().unwrap().last().unwrap();
    if end != start {
        result.push(vec![end]);
    }
    for pair in pen.windows(2).rev() {
        let mut op: Vec<_> = pair[1].iter().rev().skip(1).copied().collect();
        op.push(*pair[0].last().unwrap());
        result.push(op);
    }
    result
}

// Reconstruct what a TrueType rasterizer will see, including the closing edge.
pub(super) fn outline(pen: &Pen) -> BezPath {
    let mut path = BezPath::new();
    let start = point(pen[0][0]);
    let mut current = start;
    path.move_to(start);
    for op in &pen[1..] {
        if op.len() == 1 {
            path.line_to(point(op[0]));
        } else {
            let points = std::iter::once(current)
                .chain(op.iter().copied().map(point))
                .collect();
            for q in QuadSpline::new(points).to_quads() {
                path.quad_to(q.p1, q.p2);
            }
        }
        current = point(*op.last().unwrap());
    }
    if current != start {
        path.line_to(start);
    }
    path.close_path();
    path
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum PathMode {
    Filled,
    StraightStroke,
    Stroke,
}

pub(super) fn check_commands(d: &str, mode: PathMode) -> Result<(), String> {
    // svgtypes accepts some trailing commas and inserts implicit moves after
    // closePath. A malformed inner contour must not turn into a filled glyph.
    if d.split(',').skip(1).any(|s| {
        !s.trim_start()
            .starts_with(|c: char| c.is_ascii_digit() || matches!(c, '+' | '-' | '.'))
    }) {
        return Err("stray comma in path data".into());
    }
    let mut open = false;
    for (i, op) in svgtypes::PathParser::from(d).enumerate() {
        if i >= 2048 {
            return Err("too many path commands".into());
        }
        let raw = op.map_err(|_| "invalid SVG path data")?;
        if open == matches!(raw, Raw::MoveTo { .. }) && !(open && mode == PathMode::Stroke) {
            return Err("start each contour with M and close it with Z".into());
        }
        if mode == PathMode::StraightStroke
            && (matches!(raw, Raw::MoveTo { .. }) && i > 0
                || !matches!(
                    raw,
                    Raw::MoveTo { .. }
                        | Raw::LineTo { .. }
                        | Raw::HorizontalLineTo { .. }
                        | Raw::VerticalLineTo { .. }
                        | Raw::ClosePath { .. }
                ))
        {
            return Err("use one straight-segment centerline per stroke. Use --unite for curved strokes or convert them to paths in the editor".into());
        }
        if let Raw::EllipticalArc {
            rx,
            ry,
            x_axis_rotation,
            x,
            y,
            ..
        } = raw
            && (!(0.01..=16000.).contains(&rx)
                || !(0.01..=16000.).contains(&ry)
                || !x_axis_rotation.is_finite()
                || !(x.abs() <= 16000. && y.abs() <= 16000.))
        {
            return Err("invalid or out-of-range ellipse in SVG path".into());
        }
        open = !matches!(raw, Raw::ClosePath { .. });
    }
    if open && mode == PathMode::Filled {
        return Err("close each path with Z".into());
    }
    Ok(())
}

pub(super) fn parse(page: &Page, width: u16, d: &str, even_odd: bool) -> Result<Drawing, String> {
    check_commands(d, PathMode::Filled)?;
    let convert = |x: f64, y: f64| -> Result<Point, String> {
        let p = Point::new(x, f64::from(page.baseline) - y);
        if !p.is_finite() || p.x.abs() > 16000. || p.y.abs() > 16000. {
            return Err("SVG coordinates out of range".into());
        }
        Ok(p)
    };
    let mut exact = Vec::new();
    let mut pens = Vec::new();
    let mut curve = BezPath::new();
    let mut pen = Pen::new();
    let mut current = Point::ZERO;
    let mut start = Point::ZERO;
    for (i, item) in svgtypes::SimplifyingPathParser::from(d).enumerate() {
        if i >= 2048 || pens.len() >= 32 {
            return Err("simplify the outline to 32 contours and 2048 segments".into());
        }
        let op = item.map_err(|_| "invalid SVG path data")?;
        if pen.is_empty() != matches!(op, Segment::MoveTo { .. }) {
            return Err("start each contour with M and close it with Z".into());
        }
        match op {
            Segment::MoveTo { x, y } => {
                current = convert(x, y)?;
                curve.move_to(current);
                start = current;
                pen.push(vec![round(current)]);
            }
            Segment::LineTo { x, y } => {
                current = convert(x, y)?;
                curve.line_to(current);
                pen.push(vec![round(current)]);
            }
            Segment::Quadratic { x1, y1, x, y } => {
                let control = convert(x1, y1)?;
                let end = convert(x, y)?;
                // In a decomposed TrueType outline, the point between two
                // integer controls can fall on a half unit. Rejoin those
                // controls instead of snapping the implied point to the grid.
                if let Some(PathEl::QuadTo(previous, _)) = curve.elements().last()
                    && current != point(round(current))
                    && *previous == point(round(*previous))
                    && control == point(round(control))
                    && current == previous.midpoint(control)
                {
                    let spline = pen.last_mut().unwrap();
                    spline.pop();
                    spline.extend([round(control), round(end)]);
                } else {
                    pen.push(vec![round(control), round(end)]);
                }
                current = end;
                curve.quad_to(control, current);
            }
            Segment::CurveTo {
                x1,
                y1,
                x2,
                y2,
                x,
                y,
            } => {
                let a = convert(x1, y1)?;
                let b = convert(x2, y2)?;
                let end = convert(x, y)?;
                let spline = CubicBez::new(current, a, b, end)
                    .approx_spline(0.65)
                    .ok_or("cannot approximate cubic curve")?;
                if spline
                    .points()
                    .iter()
                    .any(|p| !p.is_finite() || p.x.abs() > 16000. || p.y.abs() > 16000.)
                {
                    return Err("quadratic control out of range".into());
                }
                curve.curve_to(a, b, end);
                current = end;
                pen.push(spline.points()[1..].iter().copied().map(round).collect());
            }
            Segment::ClosePath => {
                if pen.len() < 2 {
                    return Err("empty contour".into());
                }
                // Arc expansion and relative commands can leave a microscopic
                // closing edge at an otherwise identical endpoint.
                if current.distance(start) <= 1e-9 {
                    let end = match curve.elements_mut().last_mut().unwrap() {
                        PathEl::LineTo(p) | PathEl::QuadTo(_, p) | PathEl::CurveTo(_, _, p) => p,
                        _ => unreachable!(),
                    };
                    *end = start;
                    *pen.last_mut().unwrap().last_mut().unwrap() = round(start);
                }
                curve.close_path();
                exact.push(std::mem::take(&mut curve));
                pens.push(std::mem::take(&mut pen));
            }
        }
    }
    let check =
        |paths: &[BezPath], rule| contours::validate(paths, rule).map_err(|e| e.svg(page.baseline));
    let before = check(&exact, even_odd)?;
    let mut paths: Vec<_> = pens.iter().map(outline).collect();
    let after = check(&paths, even_odd).map_err(|e| format!("after rounding: {e}"))?;
    if before != after {
        return Err("contour nesting changed after rounding".into());
    }
    let round_turns = exact
        .iter()
        .zip(&paths)
        .flat_map(|(a, b)| rounded_turns(a, b))
        .collect();
    check_bounds(*page, width, &exact)?;
    for (i, info) in before.into_iter().enumerate() {
        if info.reverse {
            pens[i] = reverse(&pens[i]);
            paths[i] = outline(&pens[i]);
        }
    }
    if check(&paths, false)?.iter().any(|c| c.reverse) {
        return Err("cannot normalize contour direction".into());
    }
    let left = pens
        .iter()
        .flatten()
        .flatten()
        .map(|p| p[0])
        .min()
        .ok_or("missing ink")?;
    Ok(Drawing {
        width,
        left,
        contours: pens,
        paths,
        round_turns,
    })
}
