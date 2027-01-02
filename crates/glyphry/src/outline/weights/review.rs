//! Check corresponding contours before invoking the family compiler.
//! An incompatible drawing should not hide other letters on the sheet.
use super::{
    BTreeMap, BTreeSet, Check, Drawing, Master, Path, Value, align, compatible, digest, json,
    mismatch, motion,
};
use crate::outline::{Page, parse_svg, prepare, proof};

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
        let mut position = None;
        let mut contact = None;
        let problem = match pair {
            [Some(first), Some(second)] => {
                if let Some(message) = mismatch(first, second) {
                    Some(("structure", message))
                } else {
                    motion::check(first, second, page.baseline).err().map(|e| {
                        position = e.percent();
                        contact = e.svg;
                        ("interpolation", e.description())
                    })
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
            if let Some(at) = position {
                issue["percent"] = json!(at);
            }
            if let Some(svg) = contact {
                issue["svg"] = json!(svg);
            }
            issues.push(issue);
        }
        if html {
            entries.push(json!({"character":c,"drawings":pair}));
        }
    }
    report["matches"] = json!(issues.is_empty() && reason.is_none());
    report["checked"] = json!(keys.len());
    report["contour_intervals"] = json!(motion::STEPS);
    report["percentages"] = json!([25, 50, 75]);
    report["alignment"] = json!(alignment);
    report["issues"] = json!(issues);
    if let Some(message) = reason {
        report["summary"] = json!(message);
    }
    let html = html.then(|| {
        proof::html(
            include_str!("review.html"),
            &json!({
                "report":report,"entries":entries,
                "page":{"top":page.top,"height":page.height,"baseline":page.baseline},
                "ranges":{
                    "percent":[0,100],
                    "wght":[super::CUTS[0].0,super::CUTS[3].0],
                    "opsz":[super::SIZES[0].0,super::SIZES[3].0]
                }
            }),
        )
    });
    Review { report, html }
}
