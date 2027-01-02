//! Keep the words at their requested sizes. Use remaining space for
//! close-ups with a small whole letter to orient each one.
use super::{INK, MARGIN, NOTE, Paper, Pixmap, Proof, RED, RULE, Transform, WIDTH, color};
use crate::outline::lint::Rule;
use crate::outline::sketch::joins::Finding;
use kurbo::Shape;

pub(super) const HEIGHT: u32 = 164;
const PER_ROW: usize = 6;

pub(super) fn rows(proof: &Proof, room: u32) -> Vec<Vec<usize>> {
    let mut rows = vec![];
    for kind in [
        Rule::DetachedFoot,
        Rule::NarrowOpening,
        Rule::RoundedTurn,
        Rule::CrowdedAccent,
        Rule::FusedAccent,
        Rule::TerminalDistribution,
        Rule::HiddenLayer,
        Rule::AbruptTerminal,
        Rule::EdgeProjection,
    ] {
        let indices: Vec<_> = proof
            .audit
            .findings
            .iter()
            .enumerate()
            .filter_map(|(i, f)| (f.kind == kind && !f.accepted).then_some(i))
            .collect();
        let per = if kind == Rule::TerminalDistribution {
            1
        } else {
            PER_ROW
        };
        for chunk in indices.chunks(per).take(3) {
            if rows.len() >= (room / HEIGHT).min(8) as usize {
                return rows;
            }
            rows.push(chunk.to_vec());
        }
    }
    rows
}

fn glyph(paper: &mut Paper, proof: &Proof, x: u32, y: u32, group: &str) {
    let Some(c) = group.chars().next() else {
        return;
    };
    let d = &proof.art[&c];
    let Some(r) = d
        .paths
        .iter()
        .map(|p| p.bounding_box())
        .reduce(|a, b| a.union(b))
    else {
        return;
    };
    let scale = (53. / r.width().max(1.)).min(78. / r.height().max(1.));
    paper.glyph(
        &d.paths,
        (x as f64 + 32. - scale * r.center().x) as f32,
        (y as f64 + 51. + scale * r.center().y) as f32,
        scale as f32,
        INK,
    );
    paper.legend(x + 11, y + 110, &format!("U+{:04X}", c as u32), 1, NOTE);
}

fn distribution(paper: &mut Paper, proof: &Proof, f: &Finding, y: u32) {
    let mut x = MARGIN;
    let part: String = f.measurement["part"]
        .as_str()
        .unwrap()
        .chars()
        .take(16)
        .collect();
    for key in ["with", "without"] {
        let groups = f.measurement[key].as_array().unwrap();
        let count = groups.len().min(if key == "with" { 11 } else { 16 });
        let n = count.min(((WIDTH - MARGIN - x) / 69) as usize);
        paper.legend(
            x + 5,
            y + 12,
            &format!("{key} {part}  {n}/{}", groups.len()),
            1,
            RED,
        );
        for group in groups.iter().take(n) {
            glyph(paper, proof, x, y + 28, group.as_str().unwrap());
            x += 69;
        }
        if key == "with" {
            paper.block(x + 5, y + 12, 1, 137, RULE);
            x = (x + 25).max(MARGIN + 250);
        }
    }
}

pub(super) fn draw(paper: &mut Paper, proof: &Proof, row: &[usize], y: u32) {
    paper.block(MARGIN, y, WIDTH - 2 * MARGIN, 1, RULE);
    let first = &proof.audit.findings[row[0]];
    let title = match first.kind {
        Rule::DetachedFoot => "CHECK DETACHED FOOT   /   SEPARATE PIECE IN RED",
        Rule::FusedAccent => "CHECK ACCENTS   /   TWO PARTS IN ONE OUTLINE",
        Rule::CrowdedAccent => "CHECK ACCENT   /   GAP IN FONT UNITS",
        Rule::NarrowOpening => "CHECK OPEN COUNTER   /   GAP IN FONT UNITS",
        Rule::TerminalDistribution => return distribution(paper, proof, first, y),
        Rule::AbruptTerminal => "CHECK FINISH   /   TURN AT JOIN",
        Rule::RoundedTurn => "CHECK QUADRATIC JOIN   /   TURN AFTER ROUNDING",
        Rule::HiddenLayer => "CHECK MISSING DETAIL   /   COVERED SHAPE IN RED",
        _ => "CHECK STRAIGHT EDGE   /   PROJECTION IN FONT UNITS",
    };
    paper.legend(MARGIN, y + 12, title, 1, RED);
    for (col, &index) in row.iter().enumerate() {
        let f = &proof.audit.findings[index];
        let x = MARGIN + 188 * col as u32;
        let top = y + 29;
        glyph(paper, proof, x, top, &f.group);
        let d = &proof.art[&f.group.chars().next().unwrap()];
        let r = f.bounds;
        let scale = 66. / r.width().max(r.height()).max(10.);
        let left = (54. - scale * r.center().x) as f32;
        let base = (50. + scale * r.center().y) as f32;
        let mut zoom = Paper(Pixmap::new(108, 100).unwrap());
        zoom.0.fill(color(0xf2e9de));
        zoom.glyph(&d.paths, left, base, scale as f32, INK);
        if let Some(path) = &f.overlay {
            zoom.glyph(std::slice::from_ref(path), left, base, scale as f32, RED);
        }
        paper.0.draw_pixmap(
            (x + 68) as i32,
            top as i32,
            zoom.0.as_ref(),
            &Default::default(),
            Transform::identity(),
            None,
        );
        let number = |k: &str| f.measurement[k].as_f64().unwrap();
        let label = match f.kind {
            Rule::FusedAccent => "JOINED".into(),
            Rule::DetachedFoot => "DETACHED".into(),
            Rule::NarrowOpening | Rule::CrowdedAccent => format!("{:.2} GAP", number("gap")),
            Rule::AbruptTerminal | Rule::RoundedTurn => {
                format!("{:.0} DEG", number("turn_degrees"))
            }
            Rule::HiddenLayer => format!("{:.0}/100 VISIBLE", number("exposed_fraction") * 100.),
            _ => format!("+{:.1}", number("excess")),
        };
        paper.legend(x + 76, top + 110, &label, 1, RED);
    }
}
