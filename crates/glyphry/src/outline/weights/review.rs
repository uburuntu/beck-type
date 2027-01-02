//! Check corresponding contours before invoking the family compiler.
//! An incompatible drawing should not hide other letters on the sheet.
use super::{
    BTreeMap, BTreeSet, Check, Drawing, Master, Path, Value, align, compatible, contours, digest,
    json, mismatch,
};
use crate::outline::{Page, parse_svg, prepare, proof};
use kurbo::{BezPath, PathEl};

type Pages = BTreeMap<char, Drawing>;

pub struct Review {
    pub report: Value,
    pub html: Option<String>,
}

fn load(page: Page, svg: &str, cutout: Option<&str>) -> Check<Pages> {
    let mut drawings = BTreeMap::new();
    for (group, panel) in prepare::sheet(page, svg, cutout)? {
        let shape = parse_svg(&page, &panel.page.svg)?;
        for c in group.chars() {
            drawings.insert(c, shape.clone());
        }
    }
    Ok(drawings)
}

/// Compare two raw sheets on a project's page grid. This checks only
/// supplied drawings, without inherited exceptions, kerning or marks.
pub fn sheets(
    dir: &Path,
    first: &str,
    second: &str,
    cutout: Option<&str>,
    html: bool,
) -> Check<Review> {
    let project = crate::project(dir)?;
    let source = super::Source::load(dir, &project)?;
    let page = source.design.page;
    let mut a = load(page, first, cutout).map_err(|e| format!("first sheet: {e}"))?;
    let mut b = load(page, second, cutout).map_err(|e| format!("second sheet: {e}"))?;
    let alignment = align::drawings(&mut a, &mut b, true);
    let issue = (a.len() == b.len()
        && a.iter()
            .all(|(c, d)| b.get(c).is_some_and(|other| d.paths == other.paths)))
    .then_some("draw two different masters".to_owned());
    let inputs = json!({"scope":"sheets","source_sha256":[digest(first.as_bytes()),digest(second.as_bytes())]});
    source.confirm(dir, &project)?;
    Ok(inspect(&a, &b, page, inputs, alignment, issue, html))
}

/// Check two accepted outline projects, including mapping agreement and
/// any implicit zero pairs. A compatible review still requires an actual export.
pub fn projects(first: &Path, second: &Path, html: bool) -> Check<Review> {
    let mut a = Master::load(first).map_err(|e| format!("first project: {e}"))?;
    let mut b = Master::load(second).map_err(|e| format!("second project: {e}"))?;
    let alignment = align::drawings(&mut a.art, &mut b.art, true);
    let reason = compatible(&a, &b, false, super::WEIGHT).err();
    let mut inputs =
        json!({"scope":"projects","source_sha256":[a.src.fingerprint,b.src.fingerprint]});
    if reason.is_none()
        && let Some(zeros) = super::stage_pairs(&mut a, &mut b)
    {
        inputs["implicit_zero_pairs"] = zeros;
    }
    for m in [&a, &b] {
        m.src.confirm(m.dir, &m.p)?;
    }
    Ok(inspect(
        &a.art,
        &b.art,
        a.design().page,
        inputs,
        alignment,
        reason,
        html,
    ))
}

// Interpolate the actual quadratic segments, including implied midpoints.
// Preserve the original orientation and parent relationship for each hole.
fn between(a: &Drawing, b: &Drawing, baseline: i16) -> Option<String> {
    let original = contours::validate(&a.paths, false).ok()?;
    for percent in [25, 50, 75] {
        let mut drawings = Vec::new();
        let mix = |x: kurbo::Point, y| x.lerp(y, f64::from(percent) / 100.);
        for (l, r) in a.paths.iter().zip(&b.paths) {
            use PathEl::*;
            let mut path = BezPath::new();
            if l.elements().len() != r.elements().len() {
                return Some("different closing edges".into());
            }
            for (x, y) in l.iter().zip(r.iter()) {
                match (x, y) {
                    (MoveTo(p), MoveTo(q)) => path.move_to(mix(p, q)),
                    (LineTo(p), LineTo(q)) => path.line_to(mix(p, q)),
                    (QuadTo(p, end), QuadTo(q, to)) => path.quad_to(mix(p, q), mix(end, to)),
                    (ClosePath, ClosePath) => path.close_path(),
                    _ => return Some("different segment types".into()),
                }
            }
            drawings.push(path);
        }
        match contours::validate(&drawings, false) {
            Ok(state) if state == original => (),
            Ok(_) => return Some(format!("{percent}%: nesting or direction changed")),
            Err(e) => return Some(format!("{percent}%: {}", e.svg(baseline))),
        }
    }
    None
}

// Report the first differing command in local SVG coordinates. In a
// shorter contour the last existing point is useful as a reference.
fn location(first: &Drawing, second: &Drawing, baseline: i16) -> Option<Value> {
    for (i, (a, b)) in first.contours.iter().zip(&second.contours).enumerate() {
        if a.iter().map(Vec::len).eq(b.iter().map(Vec::len)) {
            continue;
        }
        let step = a
            .iter()
            .zip(b)
            .take_while(|(p, q)| p.len() == q.len())
            .count();
        let details = [a, b].map(|ops| {
            let current = ops.get(step);
            let [x, y] = *current.or_else(|| ops.last()).unwrap().last().unwrap();
            let kind = match current.map(Vec::len) {
                None => "end",
                Some(1) => "line",
                _ => "quadratic",
            };
            json!({"kind":kind,"controls":current.map_or(0,|op|op.len()-1),
                "svg":[x,i32::from(baseline)-i32::from(y)]})
        });
        return Some(json!({"contour":i+1,"command":step+1,"endpoints":details}));
    }
    None
}

fn inspect(
    a: &Pages,
    b: &Pages,
    page: Page,
    mut report: Value,
    alignment: Vec<Value>,
    reason: Option<String>,
    html: bool,
) -> Review {
    let mut issues = Vec::new();
    let mut entries = Vec::new();
    let keys = a
        .keys()
        .chain(b.keys())
        .filter(|&&c| !c.is_whitespace())
        .copied()
        .collect::<BTreeSet<_>>();
    for &c in &keys {
        let pair = [a.get(&c), b.get(&c)];
        let problem = match pair {
            [Some(first), Some(second)] => {
                if let Some(message) = mismatch(first, second) {
                    Some(("structure", message))
                } else {
                    between(first, second, page.baseline).map(|message| ("interpolation", message))
                }
            }
            [None, _] => Some(("missing", "add this drawing to the first master".into())),
            _ => Some(("missing", "add this drawing to the second master".into())),
        };
        if let Some((stage, message)) = problem {
            let mut issue = json!({"character":c,"stage":stage,"message":message});
            if let [Some(left), Some(right)] = pair
                && let Some(at) = location(left, right, page.baseline)
            {
                issue["at"] = at;
            }
            issues.push(issue);
        }
        if html {
            entries.push(json!({"character":c,"drawings":pair}));
        }
    }
    report["matches"] = json!(issues.is_empty() && reason.is_none());
    report["checked"] = json!(keys.len());
    report["percentages"] = json!([25, 50, 75]);
    report["alignment"] = json!(alignment);
    report["issues"] = json!(issues);
    if let Some(message) = reason {
        report["summary"] = json!(message);
    }
    let html=html.then(||proof::html(include_str!("review.html"),&json!({
        "report":report,"entries":entries,"page":{"top":page.top,"height":page.height,"baseline":page.baseline}
    })));
    Review { report, html }
}
