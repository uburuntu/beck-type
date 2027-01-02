//! A portable comparison. The text and the close-up refer to exactly the
//! same path definitions. A common scale keeps both versions comparable.
use super::{Change, Concern, Line, Pair, Reader, Reading, Relation, Review};
use kurbo::{Rect, Shape, Vec2};
use std::fmt::Write;

struct Run<'a> {
    id: char,
    ink: &'a Reader,
    origins: &'a [i64],
    chars: &'a [char],
}

impl Run<'_> {
    fn bounds(&self) -> Rect {
        let mut bounds = Rect::ZERO;
        for (i, c) in self
            .chars
            .iter()
            .enumerate()
            .filter(|(_, c)| !c.is_whitespace())
        {
            for path in &self.ink.ink[c].paths {
                bounds = bounds.union(path.bounding_box() + Vec2::new(self.origins[i] as f64, 0.));
            }
        }
        bounds
    }
    fn draw(&self, svg: &mut String, at: Option<[usize; 2]>, detail: bool) {
        for (i, c) in self.chars.iter().enumerate() {
            if c.is_whitespace() {
                continue;
            }
            let color = match at {
                Some([a, _]) if a == i => "#623fc5",
                Some([_, b]) if b == i => "#087b91",
                _ if detail => continue,
                _ => "#26253c",
            };
            writeln!(
                svg,
                r##"<use href="#{}{}" x="{}" fill="{color}"/>"##,
                self.id, *c as u32, self.origins[i]
            )
            .unwrap();
        }
    }

    fn panel(&self, svg: &mut String, line: &Line, focus: Option<&Pair>, bounds: Rect, x: i32) {
        let reading = focus.map(|p| {
            if self.id == 'b' {
                p.candidate.unwrap()
            } else {
                p.current
            }
        });
        let warning = reading.is_some_and(|r| r.concern.is_some())
            || (self.id == 'b' && line.guard && line.score_moved);
        let (tone, bg) = if warning {
            ("#9d310f", "#ffede5")
        } else {
            ("#0d6a5a", "#e5f7ef")
        };
        let scale = (344. / bounds.width()).min(80. / bounds.height());
        let h = bounds.center();
        let dx = 196. - h.x * scale;
        let dy = 80. + h.y * scale;
        writeln!(
            svg,
            r##"<g transform="translate({x} 0)">
<rect width="518" height="180" rx="16" fill="white"/>
<g transform="translate({dx} {dy}) scale({scale} -{scale})">"##
        )
        .unwrap();
        self.draw(svg, focus.map(|p| p.at), false);
        svg.push_str("</g>\n");
        let status = if let (Some(r), Some(pair)) = (reading, focus) {
            let mut points = [r.left, r.right];
            for p in &mut points {
                p[0] += self.origins[pair.at[0]] as f64;
            }
            let [a, b] = points;
            let center = [a[0].midpoint(b[0]), a[1].midpoint(b[1])];
            let zx = dx + scale * center[0];
            let zy = dy - scale * center[1];
            let z = 114. / (r.gap * 1.5).max(190.);
            writeln!(
                svg,
                r##"<circle cx="{zx}" cy="{zy}" r="8" fill="none" stroke="white" stroke-width="4"/>
<circle cx="{zx}" cy="{zy}" r="8" fill="none" stroke="{tone}" stroke-width="2"/>
<g transform="translate(443 83)" clip-path="url(#lens)">
<rect x="-57" y="-57" width="114" height="114" fill="#f2effc"/>
<g transform="scale({z} -{z}) translate({} {})" opacity=".87">"##,
                -center[0], -center[1]
            )
            .unwrap();
            self.draw(svg, Some(pair.at), true);
            svg.push_str("</g>\n");
            let point = |p: [f64; 2]| [(p[0] - center[0]) * z, (center[1] - p[1]) * z];
            let [ax, ay] = point(a);
            let [bx, by] = point(b);
            writeln!(
                svg,
                r##"<path d="M{ax} {ay}L{bx} {by}" stroke="{tone}" stroke-width="2.5"/>"##
            )
            .unwrap();
            for [px, py] in [[ax, ay], [bx, by]] {
                writeln!(svg,r#"<circle cx="{px}" cy="{py}" r="4.5" fill="{tone}" stroke="white" stroke-width="2"/>"#).unwrap();
            }
            svg.push_str("</g>\n");
            describe(pair, r, line.min_gap)
        } else {
            "No adjacent ink".into()
        };
        let guard = if !line.guard {
            match focus.and_then(|p| p.change).filter(|_| self.id == 'b') {
                Some(Change::Introduced) => "New",
                Some(Change::Worsened) => "Worse",
                Some(Change::Resolved) => "Resolved",
                Some(Change::Remaining) => "Still open",
                None => "",
            }
        } else if self.id == 'b' && line.score_moved {
            "Score moved"
        } else {
            "Score fixed"
        };
        writeln!(
            svg,
            r##"<rect x="17" y="134" rx="8" width="351" height="32" fill="{bg}"/>
<text x="30" y="156" font-size="15" font-weight="bold" fill="{tone}">{status}</text>
<text x="443" y="158" text-anchor="middle" font-size="13" fill="{tone}">{guard}</text></g>"##
        )
        .unwrap();
    }
}

fn describe(pair: &Pair, r: Reading, minimum: u16) -> String {
    let key = pair
        .pair
        .replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;");
    let gap = if r.gap < 0.005 {
        "&lt;0.01".into()
    } else {
        format!("{:.2}", r.gap)
    };
    let detail = match (r.relation, r.concern) {
        (_, Some(Concern::OpenedJoin)) => format!("Join opened by {gap} units"),
        (_, Some(Concern::TooClose)) => format!("{gap} units · Aim for {minimum}"),
        (Relation::Separate, _) => format!("{gap} units apart"),
        (Relation::Touch, _) if pair.join => "Intended touch".into(),
        (Relation::Overlap, _) if pair.join => "Intended overlap".into(),
        (Relation::Touch, _) => "Edges touch".into(),
        (Relation::Overlap, _) => "Ink overlaps".into(),
        (Relation::Uncertain, _) => "Check contact by eye".into(),
    };
    format!("{key}  ·  {detail}")
}

// Review regressions before inherited issues, then fixes. Use the same
// order to choose the pair within a line and the twelve lines in a proof.
fn priority(p: &Pair) -> u8 {
    let active = p.candidate.unwrap_or(p.current);
    let offset = if matches!(p.change, Some(Change::Introduced | Change::Worsened)) {
        0
    } else {
        2
    };
    match active.concern {
        Some(Concern::Overlap | Concern::Touch | Concern::Uncertain) => offset,
        Some(_) => offset + 1,
        None if p.change == Some(Change::Resolved) => 4,
        None => 5,
    }
}

fn focus<'a>(review: &Review, line: &'a Line) -> Option<&'a Pair> {
    let rank = |p: &Pair| {
        let r = p.candidate.unwrap_or(p.current);
        if p.change.is_some() || r.concern.is_some() {
            priority(p)
        } else if r.origin_delta != p.current.origin_delta
            || review.after.as_ref().is_some_and(|(after, _)| {
                p.pair
                    .chars()
                    .any(|c| after.ink[&c].paths != review.before.ink[&c].paths)
            })
        {
            5
        } else if p.join {
            7
        } else {
            6
        }
    };
    line.pairs.iter().min_by(|a, b| {
        let gap = |p: &Pair| (p.candidate.unwrap_or(p.current).gap * 1000.).round();
        rank(a)
            .cmp(&rank(b))
            .then_with(|| gap(a).total_cmp(&gap(b)))
    })
}

pub(super) fn render(review: &Review) -> String {
    let report = &review.report;
    let mut rows: Vec<_> = report.lines.iter().collect();
    let long = !review.isolated && rows.len() > 64;
    if review.isolated || long {
        // Limit very long proofs. Keep the original label numbers in the
        // margin, so a creator can return to the full JSON report.
        rows.sort_by_cached_key(|line| {
            if line.guard && line.score_moved {
                return (0, 0);
            }
            line.pairs
                .iter()
                .map(|pair| {
                    let active = pair.candidate.unwrap_or(pair.current);
                    let rank = priority(pair) + 1;
                    (rank, (active.gap * 1000.).round() as u64)
                })
                .min()
                .unwrap_or((7, 0))
        });
        if long {
            // A repeated problem in a common pair should not hide the rest.
            let mut seen = std::collections::BTreeSet::new();
            rows.retain(|line| {
                let pair = focus(review, line);
                seen.insert((
                    line.guard && line.score_moved,
                    pair.map(|p| p.pair.as_str()),
                    pair.is_some_and(|p| p.candidate.unwrap_or(p.current).concern.is_some()),
                ))
            });
        }
        rows.truncate(12);
    }
    let caption = if let Some(scope) = &report.coverage {
        format!("{} details · {} pairs checked", rows.len(), scope.checked)
    } else if review.isolated {
        format!(
            "Showing {} of {} kerned pairs",
            rows.len(),
            report.lines.len()
        )
    } else if long {
        format!(
            "{} details · {} labels checked",
            rows.len(),
            report.lines.len()
        )
    } else {
        "One detail per label".to_string()
    };
    let h = rows.len() * 194 + 165;
    let w = if review.after.is_some() { 1112 } else { 580 };
    let mut svg = format!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="DejaVu Sans, sans-serif">
<title>Ink clearance for {} labels</title>
<defs>
<clipPath id="lens"><rect x="-57" y="-57" width="114" height="114" rx="14"/></clipPath>
"##,
        report.lines.len()
    );
    let mut define = |id: char, reader: &Reader| {
        for (c, ink) in &reader.ink {
            let paths: String = ink.paths.iter().map(|p| p.to_svg()).collect();
            writeln!(svg, r#"<path id="{id}{}" d="{paths}"/>"#, *c as u32).unwrap();
        }
    };
    define('a', &review.before);
    if let Some((after, _)) = &review.after {
        define('b', after);
    }
    let mut summary = format!("{} to review", report.concerns);
    if let Some(changes) = &report.concern_changes {
        write!(
            summary,
            " · {} new · {} worse · {} resolved",
            changes.introduced, changes.worsened, changes.resolved
        )
        .unwrap();
    }
    if report.lines.iter().any(|l| l.guard) {
        let n = report.protected_scores_moved;
        let scores = if n == 1 { "score" } else { "scores" };
        write!(summary, " · {n} {scores} moved").unwrap();
    }
    let comparison = if report.baseline_additions.is_empty() {
        "CURRENT"
    } else {
        "CURRENT + NEW DRAWINGS"
    };
    writeln!(
        svg,
        r##"</defs>
<rect width="{w}" height="{h}" fill="#24243b"/>
<g fill="#fffbe9" font-weight="bold">
<text x="31" y="48" font-size="28">Ink clearance</text>
<text x="31" y="91" font-size="15" letter-spacing="1.6">{comparison}</text>
<text x="{}" y="46" text-anchor="end" font-size="16" fill="#dcfb86">{summary}</text>"##,
        w - 31
    )
    .unwrap();
    if review.after.is_some() {
        svg.push_str(r#"<text x="563" y="91" font-size="15" letter-spacing="1.6">PROPOSED</text>"#);
    }
    svg.push_str("</g>\n");
    for (row, line) in rows.into_iter().enumerate() {
        let i = line.label - 1;
        let chars: Vec<_> = review.layout.labels[i].text.chars().collect();
        let a = Run {
            id: 'a',
            ink: &review.before,
            origins: &review.layout.origins[i],
            chars: &chars,
        };
        let b = review.after.as_ref().map(|(ink, origins)| Run {
            id: 'b',
            ink,
            origins: &origins[i],
            chars: &chars,
        });
        let mut bounds = a.bounds();
        if let Some(b) = &b {
            bounds = bounds.union(b.bounds());
        }
        let pair = focus(review, line);
        writeln!(svg, r#"<g transform="translate(0 {})">"#, 110 + 194 * row).unwrap();
        if long {
            writeln!(svg, r##"<text transform="translate(20 90) rotate(-90)" text-anchor="middle" fill="#fffbe9" font-size="13">Label {}</text>"##, line.label).unwrap();
        }
        a.panel(&mut svg, line, pair, bounds, 31);
        if let Some(b) = &b {
            b.panel(&mut svg, line, pair, bounds, 563);
        }
        svg.push_str("</g>\n");
    }
    writeln!(svg,r##"<text x="31" y="{}" font-size="14" fill="#cdcae4">{caption} · 1,000 units per em · Private proof</text></svg>"##,h-27).unwrap();
    svg
}
