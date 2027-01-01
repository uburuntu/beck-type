//! Exit strokes that can be compared without assuming a writing system.
//! Only unshared, open, round-ended strokes at the baseline qualify.
use super::Scene;
use kurbo::{ParamCurve, PathEl, Point};

pub(in crate::outline) struct End {
    pub center: Point,
    pub width: f64,
    pub slope: f64,
}

pub(super) fn ends(scene: &Scene) -> Vec<End> {
    let mut out = vec![];
    for layer in &scene.layers {
        if layer.shared.is_some()
            || layer.cutter
            || layer.style.get("stroke", "none") == "none"
            || layer.style.get("stroke-linecap", "butt") != "round"
        {
            continue;
        }
        let Some(diameter) = layer.style.get("stroke-width", "1").parse::<f64>().ok() else {
            continue;
        };
        let [a, _, c, _, ..] = layer.matrix.as_coeffs();
        let width = diameter * a.hypot(c);
        for sub in layer.path.subpaths() {
            if matches!(sub.last(), Some(PathEl::ClosePath)) {
                continue;
            }
            let mut segments = kurbo::segments(sub.iter().copied());
            let Some(first) = segments.next() else {
                continue;
            };
            let last = segments.last().unwrap_or(first);
            for (s, t, u) in [(first, 0., 0.1), (last, 1., 0.9)] {
                let center = layer.matrix * s.eval(t);
                let delta = center - layer.matrix * s.eval(u);
                if delta.y < 6. || delta.x.abs() > delta.y * 0.15 {
                    continue;
                }
                let offset = f64::from(scene.page.baseline) - center.y;
                if !(0.15 * width..=0.8 * width).contains(&offset) {
                    continue;
                }
                out.push(End {
                    center,
                    width,
                    slope: delta.x / delta.y,
                });
            }
        }
    }
    out
}
