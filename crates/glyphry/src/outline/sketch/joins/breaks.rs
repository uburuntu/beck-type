//! Failure modes from Selvedge and Sorrel. Test the composed, rounded ink in font coordinates.
use super::{Drawing, Finding, Rule, json};
use kurbo::{BezPath, Line, ParamCurve, ParamCurveArea, ParamCurveNearest, Rect, Shape};

/// A separate piece on the same baseline as a much taller body. Avoid
/// raised dots, low accents, punctuation and islands inside counters.
fn foot(group: &str, parts: &[&BezPath], cap: f64) -> Option<Finding> {
    if parts.len() < 2 {
        return None;
    }
    let near_base = |r: Rect| r.y0.abs() <= cap * 0.07;
    let (main, body) = parts
        .iter()
        .map(|&p| (p, p.bounding_box()))
        .filter(|(_, r)| near_base(*r))
        .max_by(|a, b| a.1.height().total_cmp(&b.1.height()))?;
    if body.height() < 0.5 * cap {
        return None;
    }
    for &piece in parts {
        let r = piece.bounding_box();
        if !near_base(r)
            || r.width() < cap * 0.15
            || r.height() < cap * 0.06
            || r.height() > body.height() * 0.48
            || main.winding(piece.segments().next()?.start()) != 0
        {
            continue;
        }
        let mut issue = Finding::new(
            group,
            Rule::DetachedFoot,
            r,
            json!({"body_height":body.height(),"piece_height":r.height(),"piece_width":r.width()}),
            "A separate shape sits on the baseline. Check the connection from the stem or diagonal to this foot",
        );
        issue.overlay = Some(piece.clone());
        return Some(issue);
    }
    None
}

/// An opening on a single clockwise exterior. Closing a genuine mouth
/// with a chord produces two loops of opposite winding. Require a
/// substantial counter, so a sharp corner or short serif is not a gap.
fn mouth(
    group: &str,
    d: &Drawing,
    part: &BezPath,
    cap: f64,
    budget: &mut usize,
) -> Result<Option<Finding>, ()> {
    const LIMIT: f64 = 12.;
    let mut area = 0.;
    let edges: Vec<_> = part
        .segments()
        .map(|s| {
            let prefix = area;
            area += s.signed_area();
            (
                s,
                prefix,
                s.bounding_box().inflate(LIMIT + 0.01, LIMIT + 0.01),
            )
        })
        .collect();
    let n = edges.len();
    *budget = budget.checked_sub(n.saturating_mul(n)).ok_or(())?;
    let mut closest = LIMIT;
    let mut issue = None;
    for (i, (start, a, _)) in edges.iter().enumerate() {
        let p = start.start();
        for (j, (s, b, bounds)) in edges.iter().enumerate() {
            if i == j || i == (j + 1) % n || !bounds.contains(p) {
                continue;
            }
            let near = s.nearest(p, 1e-5);
            let q = s.eval(near.t);
            let gap = p.distance(q);
            if gap > closest || gap <= 1e-7 {
                continue;
            }
            let edge = Line::new(q, p);
            let one = b - a
                + s.subsegment(0.0..near.t).signed_area()
                + edge.signed_area()
                + if j < i { area } else { 0. };
            let counter = one.max(area - one);
            if counter < cap * cap * 0.025 {
                continue;
            }
            *budget = budget
                .checked_sub(3 * d.paths.iter().map(|p| p.elements().len()).sum::<usize>())
                .ok_or(())?;
            if [0.1, 0.5, 0.9]
                .into_iter()
                .any(|t| d.paths.iter().map(|p| p.winding(edge.eval(t))).sum::<i32>() != 0)
            {
                continue;
            }
            closest = gap;
            let span = (gap * 4.).max(32.);
            issue = Some(Finding::new(
                group,
                Rule::NarrowOpening,
                Rect::from_center_size(edge.midpoint(), (span, span)),
                json!({"gap":gap,"counter_area":counter,"from":[q.x,q.y],"to":[p.x,p.y]}),
                "A narrow opening leads into a large counter. Inspect the join at high magnification and decide whether the counter should close",
            ));
        }
    }
    Ok(issue)
}

/// A composed letter may have two nearby marks inside the same glyph.
/// Compare separate exterior contours, never opposite sides of a counter.
fn accent(
    group: &str,
    parts: &[&BezPath],
    cap: f64,
    budget: &mut usize,
) -> Result<Option<Finding>, ()> {
    use unicode_normalization::{UnicodeNormalization, char::canonical_combining_class};
    const LIMIT: f64 = 12.;
    if parts.len() < 2 {
        return Ok(None);
    }
    let mut sides = [false; 2];
    for c in group.nfd() {
        match canonical_combining_class(c) {
            220 => sides[0] = true,
            230 => sides[1] = true,
            _ => {}
        }
    }
    if !sides.contains(&true) {
        return Ok(None);
    }
    let bounds: Vec<_> = parts.iter().map(|p| p.bounding_box()).collect();
    let body = bounds
        .iter()
        .max_by(|a, b| a.height().total_cmp(&b.height()))
        .unwrap();
    let small_mark = |r: Rect| {
        r.height() < body.height() * 0.55
            && r.height() < cap * 0.5
            && ((sides[1] && r.y0 >= body.y1 - cap * 0.03)
                || (sides[0] && r.y1 <= body.y0 + cap * 0.03))
    };
    let mut closest = LIMIT;
    let mut issue = None;
    for (i, &left) in parts.iter().enumerate() {
        for (j, &right) in parts[..i].iter().enumerate() {
            if !(small_mark(bounds[i]) || small_mark(bounds[j]))
                || bounds[i]
                    .inflate(LIMIT + 0.01, LIMIT + 0.01)
                    .intersect(bounds[j])
                    .area()
                    <= 0.
            {
                continue;
            }
            let work = left.elements().len().saturating_mul(right.elements().len());
            *budget = budget.checked_sub(work).ok_or(())?;
            let (gap, a, b) = crate::outline::spacing::contour_gap(left, right).ok_or(())?;
            if gap <= 0. || gap > closest {
                continue;
            }
            closest = gap;
            let span = (gap * 5.).max(32.);
            issue = Some(Finding::new(
                group,
                Rule::CrowdedAccent,
                Rect::from_center_size(a.midpoint(b), (span, span)),
                json!({"gap":gap,"from":[a.x,a.y],"to":[b.x,b.y]}),
                "A detached accent nearly touches another contour. Check the letter at reading size and try shifting the mark or shortening its neighbour",
            ));
        }
    }
    Ok(issue)
}

pub(super) fn check(
    group: &str,
    d: &Drawing,
    cap: u16,
    audit: &mut super::Audit,
    budget: &mut usize,
) {
    if !group.chars().any(char::is_alphanumeric) {
        return;
    }
    // geometry::parse has already normalized TrueType outer windings.
    let parts: Vec<_> = d.paths.iter().filter(|p| p.area() < 0.).collect();
    audit.findings.extend(foot(group, &parts, cap.into()));
    match accent(group, &parts, cap.into(), budget) {
        Ok(issue) => audit.findings.extend(issue),
        Err(()) => audit.truncated = true,
    }
    for part in parts {
        match mouth(group, d, part, cap.into(), budget) {
            Ok(issue) => audit.findings.extend(issue),
            Err(()) => {
                audit.truncated = true;
                break;
            }
        }
    }
}
