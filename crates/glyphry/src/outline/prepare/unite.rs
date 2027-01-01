//! Expand a stroke in its own coordinates, then paint closed ink and
//! explicit cutouts in document order. Each SVG object has its own fill
//! rule. Reflected shapes still paint even when their winding is reversed.
use super::{Check, Layer, NS, Scene, Style, contours::validate, geometry::round};
use i_curve::{
    CurveBuilder, FillRule, FloatCurveOverlay, FloatCurveSegment as Part, FloatCurveShape,
    OverlayRule,
};
use kurbo::{Affine, BezPath, Cap, Join, PathEl, PathSeg, Point, Rect, Stroke, StrokeOpts, Vec2};

type Shape = FloatCurveShape<[f64; 2]>;
const LIMIT: usize = 2048;
const COMPLEX: &str = "simplify the artwork before uniting these objects";
const COORDS: Rect = Rect::new(-16000., -16000., 16000., 16000.);

// Max singular value of the 2×2 linear part. Scale tolerance so an
// enlarged stroke or ellipse keeps its accuracy on the final page.
pub(super) fn tolerance(matrix: Affine) -> Check<f64> {
    let [a, b, c, d, ..] = matrix.as_coeffs();
    let scale = ((a + d).hypot(b - c) + (a - d).hypot(b + c)) * 0.5;
    if !scale.is_finite() || scale > 256. {
        return Err("apply the large transform to your points before preparing the SVG".into());
    }
    Ok(0.025 / scale.max(1.))
}

// An inner bevel can run *backwards* across two very short segments,
// cancelling ink in the middle of a heavy stroke. Trace the two inner
// offsets through their common vertex instead. Match only a straight
// chord between the actual offset endpoints. The outer corner, caps,
// existing miter joins and the artist's centerline stay untouched.
fn inner_joins(path: &BezPath, radius: f64) -> Vec<(Point, Point, Point)> {
    fn normal(seg: PathSeg, end: bool) -> Option<Vec2> {
        let c = seg.to_cubic();
        let directions = if end {
            [c.p3 - c.p2, c.p3 - c.p1, c.p3 - c.p0]
        } else {
            [c.p1 - c.p0, c.p2 - c.p0, c.p3 - c.p0]
        };
        let d = directions.into_iter().find(|d| d.hypot() > 1e-12)?;
        Some(Vec2::new(-d.y, d.x).normalize())
    }

    let mut result = Vec::new();
    for sub in path.subpaths() {
        let mut segments = kurbo::segments(sub.iter().copied())
            .filter_map(|s| Some((s.to_cubic().p0, normal(s, false)?, normal(s, true)?)))
            .peekable();
        let first = segments.peek().copied();
        while let Some((_, _, before)) = segments.next() {
            let next = segments.peek().copied().or_else(|| {
                if sub.last() == Some(&PathEl::ClosePath) {
                    first
                } else {
                    None
                }
            });
            let Some((p, after, _)) = next else { break };
            let turn = before.cross(after);
            if turn.abs() > 1e-10 {
                let (a, b) = if turn > 0. {
                    (after, before)
                } else {
                    (-before, -after)
                };
                result.push((p + a * radius, p, p + b * radius));
            }
        }
    }
    result
}

fn expand(style: &Style, path: &BezPath, matrix: Affine) -> Check<BezPath> {
    let cap = match style.get("stroke-linecap", "butt") {
        "round" => Cap::Round,
        "square" => Cap::Square,
        "butt" => Cap::Butt,
        _ => return Err("unsupported stroke cap".into()),
    };
    let join = match style.get("stroke-linejoin", "miter") {
        "bevel" => Join::Bevel,
        "round" => Join::Round,
        "miter" => Join::Miter,
        _ => return Err("unsupported stroke join".into()),
    };
    let width = style
        .get("stroke-width", "1")
        .parse()
        .map_err(|_| "invalid stroke width")?;
    let miter = style
        .get("stroke-miterlimit", "4")
        .parse()
        .map_err(|_| "invalid miter limit")?;
    let pen = Stroke::new(width)
        .with_caps(cap)
        .with_join(join)
        .with_miter_limit(miter);
    let expanded = kurbo::stroke(
        path.iter(),
        &pen,
        &StrokeOpts::default(),
        tolerance(matrix)?,
    );
    if expanded.elements().is_empty() {
        return Err("the stroke has no visible extent".into());
    }
    if expanded.elements().len() > LIMIT {
        return Err(COMPLEX.into());
    }
    let joins = inner_joins(path, width * 0.5);
    // Kurbo's round caps return to their starting point without a Z.
    // Close only generated stroke contours, never an artist's open fill.
    let mut result = BezPath::new();
    let mut start = Point::ZERO;
    let mut iter = expanded.iter().peekable();
    while let Some(mut el) = iter.next() {
        if let PathEl::MoveTo(p) = el {
            start = p;
        }
        let close = !matches!(el, PathEl::ClosePath)
            && matches!(iter.peek(), None | Some(PathEl::MoveTo(_)));
        // An explicit Z can also follow a round join with floating-point
        // noise at the seam. Avoid an artificial, near-zero closing edge.
        if close || matches!(iter.peek(), Some(PathEl::ClosePath)) {
            match &mut el {
                PathEl::LineTo(to) | PathEl::QuadTo(_, to) | PathEl::CurveTo(_, _, to)
                    if to.distance(start) < 1e-9 =>
                {
                    *to = start
                }
                _ => (),
            }
        }
        if let PathEl::LineTo(q) = el
            && let Some(p) = result.current_position()
            && let Some(&(_, center, _)) = joins
                .iter()
                .find(|(a, _, b)| a.distance(p) < 1e-8 && b.distance(q) < 1e-8)
        {
            result.line_to(center);
        }
        result.push(el);
        if close {
            result.close_path();
        }
    }
    Ok(result)
}

fn operand(path: BezPath) -> Check<Shape> {
    let mut builder = CurveBuilder::new();
    let xy = |p: Point| [p.x, p.y];
    for (i, el) in path.iter().enumerate() {
        match el {
            PathEl::MoveTo(p) => builder.move_to(xy(p)),
            PathEl::LineTo(p) => builder.line_to(xy(p)),
            PathEl::QuadTo(q, p) => builder.quad_to(xy(q), xy(p)),
            PathEl::CurveTo(q, r, p) => builder.cubic_to(xy(q), xy(r), xy(p)),
            PathEl::ClosePath => builder.close_contour(),
        }
        .map_err(|_| format!("check the outline near segment {}", i + 1))?;
    }
    builder
        .build()
        .map_err(|_| "expected nonempty closed contours".into())
}

pub(super) fn painted(layer: &Layer) -> Check<(BezPath, bool)> {
    let stroke = layer.style.get("stroke", "none") != "none";
    let local = if stroke {
        expand(&layer.style, &layer.path, layer.matrix)?
    } else {
        layer.path.clone()
    };
    let path = layer.matrix * local;
    if path.elements().len() > LIMIT {
        return Err(COMPLEX.into());
    }
    if !path.is_finite() || !COORDS.contains_rect(path.control_box()) {
        return Err("check the transformed coordinates and stroke width".into());
    }
    Ok((
        path,
        !stroke && layer.style.get("fill-rule", "nonzero") == "evenodd",
    ))
}

// i_curve reports totals per operand. On failure only, repeat the
// conversion with the same combined bounds and locate the first lost
// edge. Never blame a segment on the incoming layer for prior ink.
fn collapsed_at(ink: &[Shape], shape: &Shape, subject: bool, scale: f64) -> Option<String> {
    use i_curve::float::CurveConverter;
    let all = ink.iter().chain([shape]).cloned().collect::<Vec<_>>();
    let converter = CurveConverter::<[f64; 2], i32>::try_new(&all).ok()?;
    if converter.scale() != scale {
        return None;
    }
    let grid = converter.adapter();
    let operand = if subject {
        ink
    } else {
        std::slice::from_ref(shape)
    };
    for (i, path) in operand.iter().flat_map(|shape| shape.iter()).enumerate() {
        let mut from = path.start();
        for (j, part) in path.iter().enumerate() {
            let start = grid.float_to_int(&from);
            let end = match *part {
                Part::Line { to } | Part::Quad { to, .. } => Some(to),
                Part::Cubic { ctrl0, ctrl1, to } => {
                    // A cubic returning to its start can form a real loop.
                    let a = grid.float_to_int(&ctrl0);
                    let b = grid.float_to_int(&ctrl1);
                    if start != a && start != b && a != b {
                        from = to;
                        continue;
                    }
                    Some(to)
                }
                Part::Arc { .. } => None,
            }?;
            if start == grid.float_to_int(&end) {
                return Some(format!(
                    "contour {}, segment {} near local SVG ({:.4}, {:.4})",
                    i + 1,
                    j + 1,
                    from[0],
                    from[1]
                ));
            }
            from = end;
        }
    }
    None
}

fn draw(ink: &[Shape], layer: &Layer) -> Check<Vec<Shape>> {
    let (path, even_odd) = painted(layer)?;
    let shape = operand(path)?;
    let rule = if even_odd {
        FillRule::EvenOdd
    } else {
        FillRule::NonZero
    };
    let op = FloatCurveOverlay::<[f64; 2], i32>::try_new(&ink, &shape)
        .map_err(|_| "cannot resolve the coordinates of this object")?;
    let report = op.conversion_report();
    if report.has_degeneracies() {
        let mut faults = Vec::new();
        for (name, subject, part) in [
            ("accumulated ink", true, Some(report.subject)),
            ("new object", false, report.clip),
        ] {
            if let Some(part) = part
                && part.has_degeneracies()
            {
                let location = collapsed_at(ink, &shape, subject, op.scale())
                    .map(|p| format!(", {p}"))
                    .unwrap_or_default();
                faults.push(format!(
                    "{name} ({} contours, {} segments collapsed){location}",
                    part.collapsed_contour_count, part.collapsed_segment_count
                ));
            }
        }
        return Err(format!(
            "an outline collapsed during conversion in {}. Check for tiny segments or duplicate points",
            faults.join(" and ")
        ));
    }
    // The prior silhouette has disjoint faces with alternating winding,
    // so either fill rule gives the same region on the left.
    let next = op.overlay(
        if layer.cutter {
            OverlayRule::Difference
        } else {
            OverlayRule::Union
        },
        rule,
    );
    if next
        .iter()
        .flat_map(|shape| shape.iter())
        .map(|path| path.len())
        .sum::<usize>()
        > LIMIT
    {
        return Err(COMPLEX.into());
    }
    Ok(next)
}

fn contours(ink: &[Shape]) -> Check<Vec<BezPath>> {
    let point = |[x, y]: [f64; 2]| Point::new(x, y);
    let mut paths = Vec::new();
    for shape in ink {
        for path in shape.iter() {
            let mut out = BezPath::new();
            out.move_to(point(path.start()));
            for part in path.iter() {
                match *part {
                    Part::Line { to } => out.line_to(point(to)),
                    Part::Quad { ctrl, to } => out.quad_to(point(ctrl), point(to)),
                    Part::Cubic { ctrl0, ctrl1, to } => {
                        out.curve_to(point(ctrl0), point(ctrl1), point(to))
                    }
                    Part::Arc { .. } => return Err("unexpected arc from polynomial path".into()),
                }
            }
            out.close_path();
            paths.push(out);
        }
    }
    if paths.is_empty() {
        return Err(
            "the combined artwork has no ink. Check your cutout color and paint order".into(),
        );
    }
    Ok(paths)
}

// A miter or boolean intersection can introduce short edges. When every
// point of a segment rounds to one TrueType point, the whole segment is
// redundant on the grid. Only do this on generated ink. Never discard a
// loop by comparing its endpoints alone.
fn condense(path: &BezPath) -> BezPath {
    let mut result = BezPath::new();
    let mut start = Point::ZERO;
    let mut p = Point::ZERO;
    for el in path.iter() {
        let here = |q| round(p) == round(q);
        match el {
            PathEl::MoveTo(q) => {
                start = q;
                p = q;
            }
            PathEl::LineTo(q) if here(q) => continue,
            PathEl::QuadTo(a, q) if here(a) && here(q) => continue,
            PathEl::CurveTo(a, b, q) if here(a) && here(b) && here(q) => continue,
            PathEl::LineTo(q) | PathEl::QuadTo(_, q) | PathEl::CurveTo(_, _, q) => p = q,
            PathEl::ClosePath => {
                if p != start
                    && here(start)
                    && let Some(PathEl::LineTo(q) | PathEl::QuadTo(_, q) | PathEl::CurveTo(_, _, q)) =
                        result.elements_mut().last_mut()
                {
                    *q = start;
                }
            }
        }
        result.push(el);
    }
    result
}

fn compound(scene: &Scene, ink: &[Shape]) -> Check<BezPath> {
    let base = f64::from(scene.page.baseline);
    let flip = Affine::new([1., 0., 0., -1., 0., base]);
    let original: Vec<_> = contours(ink)?.into_iter().map(|p| flip * p).collect();
    let compact: Vec<_> = original.iter().map(condense).collect();
    if original != compact {
        let plan =
            |paths: &[BezPath]| validate(paths, true).map_err(|e| e.svg(scene.page.baseline));
        if plan(&original)? != plan(&compact)? {
            return Err("contour nesting changed while joining repeated points".into());
        }
        super::geometry::check_bounds(scene.page, scene.width, &original)?;
    }
    let mut result = BezPath::new();
    for p in compact {
        result.extend((flip * p).iter());
    }
    Ok(result)
}

pub(super) fn silhouette(scene: &Scene) -> Check<BezPath> {
    let mut ink = Vec::new();
    for (i, layer) in scene.layers.iter().enumerate() {
        ink = draw(&ink, layer).map_err(|err| {
            let step = if layer.cutter { "cutout" } else { "union" };
            format!("object {} ({step} after {i} objects): {err}", i + 1)
        })?;
    }
    compound(scene, &ink)
        .map_err(|err| format!("after combining {} objects: {err}", scene.layers.len()))
}

pub(super) fn finish(scene: &Scene) -> Check<String> {
    Ok(emit(scene, &silhouette(scene)?))
}

pub(super) fn emit(scene: &Scene, path: &BezPath) -> String {
    let d = path.to_svg();
    let (w, h, y, color) = (scene.width, scene.page.height, scene.page.top, &scene.ink);
    let svg = format!(
        r#"<svg xmlns="{NS}" width="{w}" height="{h}" viewBox="0 {y} {w} {h}"><path fill="{color}" fill-rule="evenodd" d="{d}"/></svg>"#
    );
    // Both callers pass this through svg::parse before returning a page.
    svg
}
