//! Basic SVG shapes in local coordinates, before any stroke expansion or transform.
use kurbo::{Arc, BezPath, ParamCurve, PathEl, Point, Rect, Shape};
use roxmltree::Node;
use std::f64::consts::FRAC_PI_2;
use svgtypes::{Length, LengthUnit, Number};

// Match the limits for a source path. A dimension can span both sides of zero.
const MAX_COORD: f64 = 16000.;
const MAX_ELEMENTS: usize = 2048;

fn attributes(tag: &str) -> &'static [&'static str] {
    match tag {
        "circle" => &["cx", "cy", "r"],
        "ellipse" => &["cx", "cy", "rx", "ry"],
        "rect" => &["x", "y", "width", "height", "rx", "ry"],
        "polygon" | "polyline" => &["points"],
        "line" => &["x1", "y1", "x2", "y2"],
        _ => &[],
    }
}

pub(super) fn attribute(tag: &str, key: &str) -> bool {
    attributes(tag).contains(&key)
}

pub(super) fn supported(tag: &str) -> bool {
    !attributes(tag).is_empty()
}

pub(super) fn length(node: Node, key: &str) -> Result<f64, String> {
    let value = node.attribute(key).unwrap_or("0").trim_ascii();
    if let Ok(Length {
        number,
        unit: LengthUnit::None | LengthUnit::Px,
    }) = value.parse()
        && number.abs() <= 2. * MAX_COORD
    {
        return Ok(number);
    }
    Err(format!(
        "invalid {key}. Use a number in SVG user units or px"
    ))
}

pub(super) fn path(node: Node, stroke: bool, tolerance: f64) -> Result<BezPath, String> {
    let tag = node.tag_name().name();
    let get = |key| length(node, key);
    // Omitted radii inherit the other axis before any rectangle clamping.
    let radii = || -> Result<_, String> {
        let (rx, ry) = (get("rx")?, get("ry")?);
        Ok(match (node.has_attribute("rx"), node.has_attribute("ry")) {
            (true, false) => (rx, rx),
            (false, true) => (ry, ry),
            _ => (rx, ry),
        })
    };
    let p = match tag {
        "circle" | "ellipse" => {
            let (x, y) = (get("cx")?, get("cy")?);
            let (rx, ry) = if tag == "circle" {
                let r = get("r")?;
                (r, r)
            } else {
                radii()?
            };
            if rx <= 0. || ry <= 0. {
                return Err(format!("{tag} needs positive radii"));
            }
            rounded(Rect::new(x, y, x, y), rx, ry, tolerance)?
        }
        "rect" => {
            let (x, y) = (get("x")?, get("y")?);
            let (w, h) = (get("width")?, get("height")?);
            let (rx, ry) = radii()?;
            if w <= 0. || h <= 0. || rx < 0. || ry < 0. {
                return Err("rect needs positive dimensions and nonnegative radii".into());
            }
            if rx == 0. || ry == 0. {
                Rect::new(x, y, x + w, y + h).to_path(tolerance)
            } else {
                let (rx, ry) = (rx.min(w * 0.5), ry.min(h * 0.5));
                let centers = Rect::new(x + rx, y + ry, x + (w - rx), y + (h - ry));
                rounded(centers, rx, ry, tolerance)?
            }
        }
        "line" | "polyline" if !stroke => return Err(format!("{tag} requires a stroke")),
        "line" => {
            let mut p = BezPath::new();
            p.move_to((get("x1")?, get("y1")?));
            p.line_to((get("x2")?, get("y2")?));
            p
        }
        "polygon" | "polyline" => points(
            node.attribute("points").ok_or("missing points")?,
            tag == "polygon",
        )?,
        _ => return Err("unsupported SVG shape".into()),
    };
    let bounds = p.control_box();
    if p.elements().len() > MAX_ELEMENTS
        || !p.is_finite()
        || !Rect::new(-MAX_COORD, -MAX_COORD, MAX_COORD, MAX_COORD).contains_rect(bounds)
    {
        return Err("too complex or out-of-range shape".into());
    }
    if p.segments().any(|s| s.start() == s.end())
        || (p.elements().last() == Some(&PathEl::ClosePath)
            && (bounds.area() == 0. || p.area() == 0.))
    {
        return Err(format!("collapsed {tag}"));
    }
    Ok(p)
}

// Each quarter has exact endpoints. Adjacent centers coincide for an ellipse
// or a fully rounded side, so there is no tiny extra line at a join or close.
fn rounded(centers: Rect, rx: f64, ry: f64, tolerance: f64) -> Result<BezPath, String> {
    if !tolerance.is_finite() || tolerance <= 0. {
        return Err("invalid curve tolerance".into());
    }
    let Rect { x0, y0, x1, y1 } = centers;
    let mut p = BezPath::new();
    p.move_to((x0, y0 - ry));
    for (i, (center, start, end)) in [
        ((x1, y0), (x1, y0 - ry), (x1 + rx, y0)),
        ((x1, y1), (x1 + rx, y1), (x1, y1 + ry)),
        ((x0, y1), (x0, y1 + ry), (x0 - rx, y1)),
        ((x0, y0), (x0 - rx, y0), (x0, y0 - ry)),
    ]
    .into_iter()
    .enumerate()
    {
        if p.current_position() != Some(start.into()) {
            p.line_to(start);
        }
        let angle = (i as f64 - 1.) * FRAC_PI_2;
        let arc = Arc::new(center, (rx, ry), angle, FRAC_PI_2, 0.);
        p.extend(arc.append_iter(tolerance).take(MAX_ELEMENTS));
        if p.elements().len() > MAX_ELEMENTS {
            return Err("too many curve segments".into());
        }
        if let Some(PathEl::CurveTo(_, _, endpoint)) = p.elements_mut().last_mut() {
            *endpoint = end.into();
        }
    }
    p.close_path();
    Ok(p)
}

fn points(raw: &str, polygon: bool) -> Result<BezPath, String> {
    // svgtypes::PointsParser silently ignores a dangling coordinate or invalid suffix.
    if raw.split(',').any(|s| s.trim_ascii().is_empty()) {
        return Err("empty point or invalid separator".into());
    }
    let mut coords = raw.split(',').flat_map(str::split_ascii_whitespace);
    let parse = |s: &str| {
        s.parse::<Number>()
            .map(|n| n.0)
            .map_err(|_| "invalid coordinate")
    };
    let mut p = BezPath::new();
    let mut first = None;
    while let Some(x) = coords.next() {
        let y = coords.next().ok_or("incomplete coordinate pair")?;
        let pt = Point::new(parse(x)?, parse(y)?);
        if p.current_position() == Some(pt) {
            return Err("repeated consecutive point".into());
        }
        if first.is_none() {
            p.move_to(pt);
            first = Some(pt);
        } else {
            p.line_to(pt);
        }
        if p.elements().len() > MAX_ELEMENTS {
            return Err("simplify the points list".into());
        }
    }
    if polygon && p.current_position() == first {
        p.pop();
    }
    let minimum = if polygon { 3 } else { 2 };
    if p.elements().len() < minimum {
        return Err("too few points".into());
    }
    if polygon {
        p.close_path();
    }
    Ok(p)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn draw(xml: &str, stroke: bool) -> Result<BezPath, String> {
        let doc = roxmltree::Document::parse(xml).unwrap();
        path(doc.root_element(), stroke, 0.01)
    }

    #[test]
    fn only_geometry_for_this_shape() {
        for (tag, valid, invalid) in [
            ("rect", "width", "cx"),
            ("circle", "r", "rx"),
            ("ellipse", "ry", "r"),
            ("polygon", "points", "x"),
            ("polyline", "points", "x1"),
            ("line", "x1", "points"),
        ] {
            assert!(supported(tag) && attribute(tag, valid));
            assert!(!attribute(tag, invalid) && !attribute(tag, "style"));
        }
        assert!(!supported("path") && !supported("image"));
    }

    #[test]
    fn ellipses_have_exact_joins_and_follow_svg_defaults() {
        let circle = draw("<circle r='12px'/>", false).unwrap();
        assert_eq!(circle, draw("<ellipse ry='12'/>", true).unwrap());
        assert_eq!(circle, draw("<ellipse rx='12'/>", false).unwrap());
        let oval = draw("<ellipse cx='106' cy='83' rx='26' ry='50'/>", false).unwrap();
        assert_eq!(oval.bounding_box(), Rect::new(80., 33., 132., 133.));
        assert!((oval.area() - 26. * 50. * std::f64::consts::PI).abs() < 0.1);
        for p in [circle, oval] {
            let el = p.elements();
            assert_eq!(el.last(), Some(&PathEl::ClosePath));
            assert_eq!(el[0].end_point(), el[el.len() - 2].end_point());
            assert!(
                el[1..el.len() - 1]
                    .iter()
                    .all(|e| matches!(e, PathEl::CurveTo(..)))
            );
        }
    }

    #[test]
    fn round_rect_copies_then_clamps_each_radius() {
        let pill = draw("<rect x='0.1' width='18.2' height='50' ry='13'/>", false).unwrap();
        assert_eq!(
            pill,
            draw(
                "<rect x='.1' width='18.2' height='50' rx='9.1' ry='13'/>",
                true
            )
            .unwrap()
        );
        assert_eq!(
            pill.elements()
                .iter()
                .filter(|e| matches!(e, PathEl::LineTo(_)))
                .count(),
            2
        );
        let card = draw("<rect width='40' height='70' rx='12' ry='4'/>", false).unwrap();
        assert!((card.area() - (2800. - 48. * (4. - std::f64::consts::PI))).abs() < 0.1);
        let square = draw("<rect width='30' height='30' rx='10' ry='0'/>", false).unwrap();
        assert_eq!(
            square,
            draw("<rect width='30' height='30'/>", false).unwrap()
        );
        assert_eq!(square.area(), 900.);
    }

    #[test]
    fn close_polygons_once_and_preserve_open_strokes() {
        let p = draw("<polygon points='0,0  30, 0 0 2e1, 0 0'/>", false).unwrap();
        assert_eq!(p.elements().len(), 4);
        assert_eq!(p.area(), 300.);
        assert_eq!(p.elements().last(), Some(&PathEl::ClosePath));
        let line = draw("<line x2='30px' y2='-2.5'/>", true).unwrap();
        assert_eq!(
            line,
            draw("<polyline points='0 0,30 -2.5'/>", true).unwrap()
        );
        assert_eq!(line.elements().len(), 2);
        let returning = draw("<polyline points='0 0 30 0 0 20 0 0'/>", true).unwrap();
        assert_eq!(
            returning.elements().last(),
            Some(&PathEl::LineTo(Point::ZERO))
        );
        assert!(draw("<line y2='50'/>", false).is_err());
        assert!(draw("<polyline points='0 0 30 0 0 20'/>", false).is_err());
    }

    #[test]
    fn reject_bad_geometry_instead_of_losing_detail() {
        for xml in [
            "<ellipse/>",
            "<ellipse rx='0' ry='12'/>",
            "<ellipse rx='1e-99' ry='10' cx='100'/>",
            "<ellipse rx='-2'/>",
            "<circle/>",
            "<circle cx='' r='10'/>",
            "<circle r='NaN'/>",
            "<circle r='10%'/>",
            "<circle r='10 px'/>",
            "<circle r='1e99'/>",
            "<circle cx='15999' r='2'/>",
            "<circle cy='20' r='1e-100'/>",
            "<rect width='3'/>",
            "<rect width='8' height='-4'/>",
            "<rect width='3' height='4' rx='-5'/>",
            "<line/>",
            "<line x1='3' x2='3'/>",
            "<line x2='2mm'/>",
            "<polygon/>",
            "<polygon points='0 0 3 3'/>",
            "<polygon points='0 0 3 3 5 5'/>",
            "<polygon points='0 0 3 0 3 3 0 0 0 0'/>",
            "<polyline points='0 1 0 1'/>",
        ] {
            assert!(draw(xml, true).is_err(), "{xml}");
        }
        for raw in [
            "",
            " ",
            "1 1",
            "1 0 3 4 5",
            "1 2 3 4 5 6 garbage",
            "1 0 3 4 5 6,",
            ",1 0 3 4 5 6",
            "1 0,,3 4",
            "1 0 , , 3 4",
            "1 0 3-4",
            "1 0 3.5.4",
            "1 0 3 4px",
            "0 0 4 5 6 7e999",
        ] {
            assert!(points(raw, false).is_err(), "{raw:?}");
        }
        assert!(points(&"1 2 3 4 ".repeat(MAX_ELEMENTS / 2), false).is_ok());
        assert!(points(&"1 2 3 4 ".repeat(MAX_ELEMENTS / 2 + 1), false).is_err());
    }
}
