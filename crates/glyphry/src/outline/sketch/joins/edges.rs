//! Find a short excursion between two lengths of the same straight edge.
//! Work in coordinates along that edge so a sloped pen works too.
use super::{Drawing, Finding, json};
use crate::outline::lint::Rule;
use kurbo::{Affine, BezPath, ParamCurve, PathSeg, Point, Shape, Vec2};

fn inside(d: &Drawing, point: Point) -> bool {
    d.paths.iter().map(|p| p.winding(point)).sum::<i32>() != 0
}

pub(super) fn check(group: &str, d: &Drawing, out: &mut Vec<Finding>) {
    for path in &d.paths {
        let edges: Vec<_> = path.segments().filter(|s| s.start() != s.end()).collect();
        for (i, seg) in edges.iter().enumerate() {
            let PathSeg::Line(line) = seg else { continue };
            let delta = line.p1 - line.p0;
            if delta.hypot() < 24. {
                continue;
            }
            let along = delta.normalize();
            let cross = Vec2::new(-along.y, along.x);
            let origin = line.p1;
            let local = Affine::new([along.x, cross.x, along.y, cross.y, 0., 0.])
                * Affine::translate(-origin.to_vec2());
            let mut detour = BezPath::new();
            detour.move_to(origin);
            for j in 1..edges.len().min(14) {
                let s = edges[(i + j) % edges.len()];
                let p = local * s.start();
                if p.x > 100. || p.x < -1. || p.y.abs() > 24. {
                    break;
                }
                if let PathSeg::Line(next) = s {
                    let end = local * next.p1;
                    if end.x - p.x >= 24. && p.y.abs() < 0.01 && end.y.abs() < 0.01 {
                        if j > 1 && p.x >= 2. {
                            let b = (local * &detour).bounding_box();
                            let sign = if b.y1 > -b.y0 { 1. } else { -1. };
                            let peak = b.y1.max(-b.y0);
                            let normal = cross * sign;
                            let middle = line.midpoint();
                            if (1.0..=24.0).contains(&peak)
                                && b.y1.min(-b.y0) < 0.01
                                && b.x0 >= -1.
                                && b.x1 <= p.x + 1.
                                && inside(d, middle - normal)
                                && !inside(d, middle + normal)
                            {
                                out.push(Finding::new(
                                    group,
                                    Rule::EdgeProjection,
                                    detour.bounding_box(),
                                    json!({"excess":peak,"span":p.x,"svg_outward":[normal.x,-normal.y]}),
                                    "Check where another stroke crosses this straight edge",
                                ));
                            }
                        }
                        break;
                    }
                }
                match s {
                    PathSeg::Line(l) => detour.line_to(l.p1),
                    PathSeg::Quad(q) => detour.quad_to(q.p1, q.p2),
                    PathSeg::Cubic(c) => detour.curve_to(c.p1, c.p2, c.p3),
                }
            }
        }
    }
}
