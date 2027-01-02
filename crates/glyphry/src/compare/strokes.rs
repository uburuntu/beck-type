//! Measure sections through the final ink. A tall value may be the
//! intended junction of two strokes. This deliberately makes no verdict.
use crate::{digest, outline, sfnt};
use kurbo::{BezPath, Line, ParamCurve, ParamCurveDeriv, PathSeg, Point, Rect, Shape, Vec2};
use serde::Serialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;
use ttf_parser::{Face, name_id};

type Check<T> = Result<T, String>;

pub struct Study {
    pub report: Value,
    pub html: Option<String>,
}

#[derive(Serialize)]
struct Section {
    segment: usize,
    t: f64,
    opposite: usize,
    from: [f64; 2],
    to: [f64; 2],
    units: f64,
    per_thousand: f64,
    angle: f64,
    divergence: f64,
}

fn tangent(s: PathSeg, t: f64) -> Option<Vec2> {
    let v = match s {
        PathSeg::Line(l) => l.p1 - l.p0,
        PathSeg::Quad(q) => q.deriv().eval(t).to_vec2(),
        PathSeg::Cubic(c) => c.deriv().eval(t).to_vec2(),
    };
    (v.hypot() > 1e-7).then(|| v.normalize())
}

struct Ink<'a> {
    paths: &'a [BezPath],
    edges: Vec<PathSeg>,
    bounds: Rect,
    em: f64,
}

impl<'a> Ink<'a> {
    fn new(paths: &'a [BezPath], em: f64) -> Option<Self> {
        let bounds = paths
            .iter()
            .map(Shape::bounding_box)
            .reduce(|a, b| a.union(b))?;
        let edges = paths.iter().flat_map(|p| p.segments()).collect();
        Some(Self {
            paths,
            edges,
            bounds,
            em,
        })
    }

    fn inside(&self, p: Point) -> bool {
        self.paths.iter().map(|path| path.winding(p)).sum::<i32>() != 0
    }

    fn section(&self, i: usize, t: f64) -> Option<Section> {
        let p = self.edges[i].eval(t);
        let v = tangent(self.edges[i], t)?;
        let n = Vec2::new(-v.y, v.x);
        let epsilon = 0.00001 * self.em;
        let inward = match (self.inside(p + n * epsilon), self.inside(p - n * epsilon)) {
            (true, false) => n,
            (false, true) => -n,
            _ => return None, // a covered edge, cusp or zero-width feature
        };
        let reach = self.bounds.width().hypot(self.bounds.height()) + 1.;
        let ray = Line::new(p, p + inward * reach);
        let mut hits = Vec::new();
        for (j, edge) in self.edges.iter().enumerate() {
            for hit in edge.intersect_line(ray) {
                let distance = hit.line_t * reach;
                if distance > epsilon {
                    hits.push((distance, j, hit.segment_t));
                }
            }
        }
        hits.sort_by(|a, b| a.0.total_cmp(&b.0));
        for (units, j, u) in hits {
            let q = p + inward * units;
            // A tangent or overlapping contour can meet the ray without
            // leaving ink. A vertex has no unique opposing tangent.
            if self.inside(q + inward * epsilon) {
                continue;
            }
            if !(1e-7..1. - 1e-7).contains(&u) || !self.inside(q - inward * epsilon) {
                return None;
            }
            let other = tangent(self.edges[j], u)?;
            let divergence = v.cross(other).abs().atan2(v.dot(other).abs()).to_degrees();
            let angle = v.y.atan2(v.x).to_degrees().rem_euclid(180.);
            return Some(Section {
                segment: i + 1,
                t,
                opposite: j + 1,
                from: [p.x, p.y],
                to: [q.x, q.y],
                units,
                per_thousand: units * 1000. / self.em,
                angle,
                divergence,
            });
        }
        None
    }

    fn sections(&self, budget: &mut usize) -> Check<Vec<Section>> {
        let count = self.edges.len();
        *budget=budget.checked_sub(count.saturating_mul(count).saturating_mul(3))
          .ok_or("too many outline segments for one stroke comparison. Select fewer or simpler glyphs")?;
        let mut data = Vec::new();
        for i in 0..count {
            for t in [0.25, 0.5, 0.75] {
                if let Some(s) = self.section(i, t) {
                    data.push(s)
                }
            }
        }
        Ok(data)
    }
}

/// Compare directly mapped glyphs in one to six exported font files, at
/// their default locations. Angles follow the departure edge in font
/// space (positive y upwards). Distances also include a common 1000 em
/// scale for comparing different sources.
pub fn measure(fonts: &[&[u8]], letters: &str, page: bool) -> Check<Study> {
    let codes: Vec<_> = letters.chars().collect();
    if !(1..=6).contains(&fonts.len())
        || !(1..=24).contains(&codes.len())
        || codes.iter().collect::<BTreeSet<_>>().len() != codes.len()
    {
        return Err("choose one to six fonts and one to 24 distinct characters".into());
    }
    let mut budget = 8_000_000;
    let mut total = 0;
    let mut reports = Vec::new();
    let mut art = Vec::new();
    let mut names = Vec::new();
    for (f, bytes) in fonts.iter().enumerate() {
        let number = f + 1;
        let data = sfnt(bytes)?;
        total += data.len();
        if total > 32 * 1024 * 1024 || data.starts_with(b"ttcf") {
            return Err("choose individual fonts totalling at most 32 MiB decoded".into());
        }
        let face = Face::parse(&data, 0).map_err(|_| format!("invalid font {number}"))?;
        let em = face.units_per_em();
        let mut glyphs = Vec::new();
        let mut drawings = Vec::new();
        for &c in &codes {
            let code = format!("U+{:04X}", c as u32);
            let missing = || format!("font {number} needs a visible outline for {code}");
            let id = face.glyph_index(c).ok_or_else(missing)?;
            let paths = outline::paths(&face, id);
            let ink = Ink::new(&paths, f64::from(em)).ok_or_else(missing)?;
            let sections = ink.sections(&mut budget)?;
            let r = ink.bounds;
            let segments = ink.edges.len();
            glyphs.push(
                json!({"code":code,"bounds":[r.x0,r.y0,r.x1,r.y1],"segments":segments,
                "sections":sections,"skipped":segments*3-sections.len()}),
            );
            if page {
                drawings.push(paths.iter().map(BezPath::to_svg).collect::<String>())
            }
        }
        reports.push(
            json!({"font":number,"sha256":digest(bytes),"units_per_em":em,
            "weight":face.weight().to_number(),"glyphs":glyphs}),
        );
        if page {
            names.push(
                face.names()
                    .into_iter()
                    .filter(|n| n.name_id == name_id::FULL_NAME)
                    .find_map(|n| n.to_string())
                    .unwrap_or_else(|| format!("Font {number}")),
            );
            art.push(drawings);
        }
    }
    let report =
        json!({"scope":"advisory","method":"inward normal at t = 0.25, 0.5, 0.75","fonts":reports});
    let html = page.then(|| {
        outline::private_html(
            include_str!("strokes.html"),
            &json!({
                "fonts":report["fonts"],"art":art,"names":names,"letters":codes
            }),
        )
    });
    Ok(Study { report, html })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn overlap_internal_edge_and_hole_have_different_exits() {
        let a = BezPath::from_svg("M0 0H100V300H0Z").unwrap();
        let b = BezPath::from_svg("M40 0H150V300H40Z").unwrap();
        let hole = BezPath::from_svg("M70 50V250H90V50Z").unwrap();
        let overlap = [a.clone(), b];
        let joined = Ink::new(&overlap, 1000.).unwrap();
        assert!(joined.section(1, 0.5).is_none()); // inside the other stroke
        let whole = joined.section(3, 0.5).unwrap();
        assert_eq!(whole.from, [0., 150.]);
        assert_eq!(whole.to, [150., 150.]);
        let cutout = [a, hole];
        let ink = Ink::new(&cutout, 2000.).unwrap();
        let section = ink.section(3, 0.5).unwrap();
        assert_eq!(section.to, [70., 150.]);
        assert_eq!(section.per_thousand, 35.);
        assert_eq!(section.divergence, 0.);
        assert!(ink.sections(&mut 10).is_err());
    }

    #[test]
    fn the_bezier_normal_measures_the_curve_and_skips_a_corner_hit() {
        let paths = [BezPath::from_svg("M0 0H20Q60 50 20 100H0Z").unwrap()];
        let ink = Ink::new(&paths, 1000.).unwrap();
        let middle = ink.section(3, 0.5).unwrap();
        assert!((middle.units - 40.).abs() < 1e-8);
        assert!(middle.divergence < 1e-8);
        assert!(ink.section(3, 0.25).unwrap().divergence > 0.);
        assert!((ink.section(1, 0.5).unwrap().units - 40.).abs() < 1e-8);
        let corner = [BezPath::from_svg("M0 0H30L40 50L30 100H0Z").unwrap()];
        let ink = Ink::new(&corner, 1000.).unwrap();
        assert!(ink.section(4, 0.5).is_none());
    }

    #[test]
    fn incomplete_comparisons_never_substitute_another_font() {
        let font = include_bytes!("../../../../arcade/port/PortPicnic.ttf");
        assert!(measure(&[font], "ЗЗ", false).is_err());
        assert!(measure(&[font], "З🌸", true).is_err());
        let study = measure(&[font], "З3", false).unwrap();
        assert!(study.html.is_none());
        assert!(!study.report.to_string().contains('З'));
        assert_eq!(
            study.report["fonts"][0]["glyphs"][0]["sections"],
            study.report["fonts"][0]["glyphs"][1]["sections"]
        );
    }
}
