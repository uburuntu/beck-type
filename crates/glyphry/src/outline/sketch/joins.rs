//! Review visual joins after boolean composition and TrueType rounding.
//! Preserve the evidence separately from fatal drawing errors.
use super::related;
use super::{Art, Drawing, TrialPanel, Value, json, svg};
use crate::outline::{
    Page,
    lint::{self, Rule},
};
use kurbo::{Affine, BezPath, ParamCurve, ParamCurveNearest, Point, Rect, Shape, Vec2};
use serde::Serialize;
use std::collections::BTreeMap;
use std::path::Path;

mod breaks;
mod edges;

#[derive(Default, Serialize)]
pub(super) struct Audit {
    pub findings: Vec<Finding>,
    pub truncated: bool,
    // Keep the original wire field for clients of --guard-outlines.
    pub blocked: bool,
    #[serde(skip)]
    pub lint: lint::Report,
    #[serde(skip)]
    pub bars: Vec<related::Row>,
    pub shared_layers: usize,
}

#[derive(Serialize)]
pub(super) struct Finding {
    pub group: String,
    pub kind: Rule,
    #[serde(skip)]
    pub accepted: bool,
    #[serde(skip)]
    pub peers: Vec<char>,
    pub svg_bounds: [f64; 4],
    pub measurement: Value,
    message: &'static str,
    #[serde(skip)]
    pub bounds: Rect,
    #[serde(skip)]
    pub overlay: Option<BezPath>,
}

impl Finding {
    fn new(
        group: &str,
        kind: Rule,
        bounds: Rect,
        measurement: Value,
        message: &'static str,
    ) -> Self {
        Self {
            group: group.into(),
            kind,
            accepted: false,
            peers: Vec::new(),
            bounds,
            measurement,
            message,
            svg_bounds: [0.; 4],
            overlay: None,
        }
    }
}

// Sample along the transformed edge, probing on opposite sides. Merely
// checking the part's bounding box cannot tell whether its outline survived.
fn exposure(path: &BezPath, d: &Drawing) -> f64 {
    let mut visible = 0.;
    let mut length = 0.;
    for seg in path.segments() {
        let mut a = seg.start();
        for i in 1..=8 {
            let b = seg.eval(i as f64 / 8.);
            let delta = b - a;
            let len = delta.hypot();
            if len > 0.001 {
                let n = Vec2::new(-delta.y, delta.x) * (1.5 / len);
                let middle = seg.eval((i as f64 - 0.5) / 8.);
                let inside = |p| d.paths.iter().map(|path| path.winding(p)).sum::<i32>() != 0;
                if inside(middle + n) != inside(middle - n) {
                    visible += len;
                }
                length += len;
            }
            a = b;
        }
    }
    if length > 0. { visible / length } else { 0. }
}

// Compare tangents only at a transition from the letter onto the part,
// never at a corner drawn entirely within the ornament.
fn turn(path: &BezPath, d: &Drawing) -> f64 {
    let near = |p: Point| {
        path.segments()
            .any(|s| s.nearest(p, 0.1).distance_sq <= 1.5 * 1.5)
    };
    let mut worst: f64 = 0.;
    for outline in &d.paths {
        let segments: Vec<_> = outline
            .segments()
            .filter(|s| s.start() != s.end())
            .collect();
        for (i, a) in segments.iter().enumerate() {
            let b = segments[(i + 1) % segments.len()];
            let p = a.end();
            if !near(p) || near(a.eval(0.5)) == near(b.eval(0.5)) {
                continue;
            }
            let before = p - a.eval(0.99);
            let after = b.eval(0.01) - p;
            worst = worst.max(
                before
                    .cross(after)
                    .atan2(before.dot(after))
                    .abs()
                    .to_degrees(),
            );
        }
    }
    worst
}

fn exported_turns(group: &str, drawing: &Drawing, out: &mut Vec<Finding>) {
    for turn in &drawing.round_turns {
        let p = turn.at;
        let r = Rect::new(p.x - 6., p.y - 6., p.x + 6., p.y + 6.);
        out.push(Finding::new(
            group,
            Rule::RoundedTurn,
            r,
            json!({"point":[p.x,p.y],"source_degrees":turn.source_degrees,"turn_degrees":turn.turn_degrees}),
            "Inspect the tangent in the exported outline. Review this join at reading size before adjusting its control points",
        ));
    }
}

struct Instance {
    group: String,
    part: String,
    bounds: Rect,
    ratio: f64,
    path: BezPath,
}

struct Foot {
    group: String,
    width: f64,
    slope: f64,
    center: Point,
    parts: Vec<String>,
}

fn compare_feet(feet: &[Foot], out: &mut Vec<Finding>) {
    let mut seen = std::collections::BTreeSet::new();
    for f in feet {
        for part in &f.parts {
            if seen.contains(&(part, &f.group)) {
                continue;
            }
            let mut applied = Vec::new();
            let mut plain = Vec::new();
            for other in feet {
                if (other.width - f.width).abs() > 2.
                    || (other.slope - f.slope).abs() > 0.03
                    || (other.center.y - f.center.y).abs() > 5.
                {
                    continue;
                }
                if other.parts.contains(part) {
                    seen.insert((part, &other.group));
                    applied.push(other.group.as_str())
                } else {
                    plain.push(other.group.as_str())
                }
            }
            if applied.len() >= 2 && !plain.is_empty() {
                let mut finding = Finding::new(
                    &f.group,
                    Rule::TerminalDistribution,
                    Rect::from_center_size(f.center, (f.width * 2., f.width * 1.5)),
                    json!({"part":part,"with":applied,"without":plain,"width":f.width}),
                    "Compare similar round-ended strokes. Decide which should share this finish",
                );
                finding.peers = applied
                    .iter()
                    .chain(&plain)
                    .filter_map(|g| g.chars().next())
                    .collect();
                out.push(finding);
            }
        }
    }
}

// A gap of zero can vanish in the union. Require evidence of two
// separately named top marks in the source *and* one upper island in
// the rounded export. Skip a mark authored as one continuous shape.
fn fused_accent(
    group: &str,
    drawing: &Drawing,
    cap: f64,
    parts: &[(String, Rect)],
) -> Option<Finding> {
    use unicode_normalization::{UnicodeNormalization, char::canonical_combining_class};
    if parts.len() < 2
        || !group.chars().any(|c| {
            std::iter::once(c)
                .nfd()
                .filter(|&m| canonical_combining_class(m) == 230)
                .count()
                >= 2
        })
    {
        return None;
    }
    let outside: Vec<_> = drawing
        .paths
        .iter()
        .filter(|p| p.area() < 0.)
        .map(|p| p.bounding_box())
        .collect();
    let body = outside
        .iter()
        .max_by(|a, b| a.height().total_cmp(&b.height()))?;
    let above = |b: &&Rect| b.y0 >= body.y1 - cap * 0.03 && b.height() < cap * 0.5;
    let mut tops = outside.iter().filter(above);
    let top = *tops.next()?;
    if tops.next().is_some() {
        return None;
    }
    // Allow for coordinate rounding and curve conversion. Ignore
    // components extending down into the body, such as a horn.
    let covers = top.inflate(2., 2.);
    let mut marks = BTreeMap::new();
    for (id, bounds) in parts {
        if covers.contains(bounds.origin()) && covers.contains(Point::new(bounds.x1, bounds.y1)) {
            marks
                .entry(id)
                .and_modify(|b: &mut Rect| *b = b.union(*bounds))
                .or_insert(*bounds);
        }
    }
    if marks.len() != 2 {
        return None;
    }
    let mut items = marks.iter();
    let (a, first) = items.next()?;
    let (b, second) = items.next()?;
    if first.x0 > second.x1 + 1.
        || second.x0 > first.x1 + 1.
        || first.y0 > second.y1 + 1.
        || second.y0 > first.y1 + 1.
    {
        return None;
    }
    Some(Finding::new(
        group,
        Rule::FusedAccent,
        top,
        json!({"parts":[a,b],"contours":1}),
        "Two upper marks form one outline. Inspect their join and move the parts apart if the marks should read separately",
    ))
}

pub(super) fn inspect(
    dir: &Path,
    art: &Art,
    panels: &[TrialPanel],
    page: Page,
    cap: u16,
    strict: bool,
) -> Result<Audit, String> {
    let mut policy = lint::Policy::load(dir, strict)?;
    let mut audit = Audit::default();
    let mut seen = std::collections::BTreeSet::new();
    let mut layers: BTreeMap<usize, Vec<Instance>> = BTreeMap::new();
    let mut feet = Vec::new();
    let baseline = f64::from(page.baseline);
    let flip = Affine::new([1., 0., 0., -1., 0., baseline]);
    let mut budget = 3_000_000usize;
    let mut scan = 3_000_000usize;
    for panel in panels {
        let Ok(prepared) = &panel.page else { continue };
        // Never blame a master for a detached or independently edited page.
        let Ok(master) = svg::parse(&page, &prepared.svg) else {
            audit.truncated = true;
            continue;
        };
        let group: String = panel
            .group
            .chars()
            .filter(|c| art.get(c).is_some_and(|g| g.paths == master.paths))
            .collect();
        if group.is_empty() {
            continue;
        }
        let d = &master;
        seen.extend(group.chars());
        edges::check(&group, d, &mut audit.findings);
        exported_turns(&group, d, &mut audit.findings);
        breaks::check(&group, d, cap, &mut audit, &mut scan);
        audit.truncated |= panel.truncated;
        let segments = d.paths.iter().map(|p| p.elements().len()).sum::<usize>();
        let right = d.paths.iter().map(|p| p.bounding_box().x1).reduce(f64::max);
        let foot = panel
            .ends
            .iter()
            .filter(|e| right.is_some_and(|right| right - e.center.x <= e.width * 1.2))
            .max_by(|a, b| a.center.x.total_cmp(&b.center.x));
        let mut parts = vec![];
        let mut sources = vec![];
        for (id, offset, source) in &panel.shared {
            let work = segments.saturating_mul(source.elements().len());
            if work > budget {
                audit.truncated = true;
                continue;
            }
            budget -= work;
            let path = flip * source;
            let bounds = path.bounding_box();
            sources.push((id.clone(), bounds));
            let ratio = exposure(&path, d);
            audit.shared_layers += 1;
            layers.entry(*offset).or_default().push(Instance {
                group: group.clone(),
                part: id.clone(),
                bounds,
                ratio,
                path: path.clone(),
            });
            if let Some(end) = foot {
                let center = flip * end.center;
                let width = end.width;
                if bounds.width() > 1.6 * width
                    || bounds.height() > 1.6 * width
                    || bounds.center().distance(center) > width
                {
                    continue;
                }
                if !parts.contains(id) {
                    parts.push(id.clone());
                }
                let angle = turn(&path, d);
                if angle >= 35. {
                    audit.findings.push(Finding::new(
                        &group,
                        Rule::AbruptTerminal,
                        bounds,
                        json!({"part":id,"turn_degrees":angle}),
                        "Inspect both sides of the join. Check that the finishing stroke follows the stem",
                    ));
                }
            }
        }
        audit
            .findings
            .extend(fused_accent(&group, d, cap.into(), &sources));
        if let Some(end) = foot {
            feet.push(Foot {
                group,
                width: end.width,
                slope: end.slope,
                center: flip * end.center,
                parts,
            });
        }
    }
    for (&c, d) in art {
        if !seen.contains(&c) {
            edges::check(&c.to_string(), d, &mut audit.findings);
            exported_turns(&c.to_string(), d, &mut audit.findings);
            breaks::check(&c.to_string(), d, cap, &mut audit, &mut scan);
        }
    }
    for instances in layers.values() {
        let Some(best) = instances.iter().max_by(|a, b| a.ratio.total_cmp(&b.ratio)) else {
            continue;
        };
        for item in instances {
            if item.group != best.group && best.ratio >= 0.5 && item.ratio < 0.1 {
                let mut finding = Finding::new(
                    &item.group,
                    Rule::HiddenLayer,
                    item.bounds,
                    json!({"part":item.part,"exposed_fraction":item.ratio,"peer":best.group,"peer_fraction":best.ratio}),
                    "Compare this shared outline with its peer. Check whether overlapping strokes cover the detail",
                );
                finding.peers.extend(best.group.chars().take(1));
                finding.overlay = Some(item.path.clone());
                audit.findings.push(finding);
            }
        }
    }
    compare_feet(&feet, &mut audit.findings);
    // Include the actual contours, so redrawing the same group at the
    // same bounds reopens a decision. Kerning and other glyphs are irrelevant.
    let mut hashes = BTreeMap::new();
    let mut drawing = |c: char| {
        hashes
            .entry(c)
            .or_insert_with(|| crate::digest(&serde_json::to_vec(&art[&c].contours).unwrap()))
            .clone()
    };
    for (i, finding) in audit.findings.iter_mut().enumerate() {
        let r = finding.bounds;
        finding.svg_bounds = [r.x0, baseline - r.y1, r.x1, baseline - r.y0];
        let evidence = (
            &finding.measurement,
            finding.svg_bounds,
            drawing(finding.group.chars().next().unwrap()),
            finding
                .peers
                .iter()
                .copied()
                .map(&mut drawing)
                .collect::<Vec<_>>(),
            finding.overlay.as_ref().map(BezPath::to_svg),
        );
        finding.accepted = policy.record(
            finding.kind,
            &finding.group,
            evidence,
            format!("/outline_review/findings/{i}"),
        );
    }
    audit.bars = related::rows(art, cap.into());
    for (i, row) in audit.bars.iter_mut().enumerate().filter(|(_, r)| r.review) {
        let group: String = row.bars.iter().map(|b| b.character).collect();
        let hashes: Vec<_> = group.chars().map(&mut drawing).collect();
        row.accepted = policy.record(
            Rule::LowerBarSpread,
            &group,
            (&row.bars, cap, hashes),
            format!("/lower_bars/{i}"),
        );
    }
    audit.lint = policy.finish(audit.truncated);
    audit.blocked = audit.lint.blocked;
    Ok(audit)
}
