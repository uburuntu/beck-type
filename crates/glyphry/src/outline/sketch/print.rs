//! Rasterize the checked outlines at the actual shaped origins, without
//! relying on a system font, SVG viewer, or headless browser.
use super::{Art, Check, Proof, TrialPanel, Value, json, label};
pub(super) use crate::raster::{Paper, color};
use std::collections::BTreeMap;
use tiny_skia::{Pixmap, Transform};
use ttf_parser::{Face, GlyphId};

mod inspection;

pub(super) const INK: u32 = 0x172421;
pub(super) const NOTE: u32 = 0x546962;
pub(super) const PAPER: u32 = 0xfcfbf6;
pub(super) const RULE: u32 = 0xdfe5dd;
pub(super) const RED: u32 = 0xb82f16;
pub(super) const MARGIN: u32 = 32;
const TILE: u32 = 94;
const COLUMNS: u32 = 12;
pub(super) const WIDTH: u32 = TILE * COLUMNS + 2 * MARGIN;
pub(super) const MAX_HEIGHT: u32 = 16000;

// Coverage belongs next to the build status, even when the first gap is
// beyond this page. Leave the right half of the second line for lint.
fn headline(samples: &Value, shown: usize) -> Option<String> {
    let total = samples["checked"].as_u64()?;
    if total == 0 {
        return None;
    }
    let mut text = format!("LABELS {}/{total}", samples["supported"]);
    if let Some(first) = samples["incomplete"][0].as_u64() {
        text += &format!(" / CHECK {first}");
        let line = &samples["lines"][first as usize - 1];
        if let Some(code) = line["gaps"][0]["missing"][0].as_str() {
            text += &format!(" / MISSING {code}");
        } else if let Some(code) = line["gaps"][0]["unverified_marks"][0].as_str() {
            text += &format!(" / POSITION {code}");
        }
    }
    if (shown as u64) < total {
        text += &format!(" / {shown} SHOWN");
    }
    Some(text)
}

pub(super) fn render(
    proof: &Proof,
    panels: &[TrialPanel],
    samples: &[String],
    sizes: &[u16],
    plain: Option<&Art>,
    before: Option<&[u8]>,
    report: &mut Value,
) -> Check<Vec<u8>> {
    if sizes.is_empty() || sizes.len() > 6 || sizes.iter().any(|px| !(8..=256).contains(px)) {
        return Err("choose one to six proof sizes from 8 to 256 px".into());
    }
    let face = Face::parse(&proof.font, 0).map_err(|_| "invalid sketch font")?;
    let original_face = before
        .map(|bytes| Face::parse(bytes, 0).map_err(|_| "invalid original proof"))
        .transpose()?;
    let mut shaper = rustybuzz::Face::from_slice(&proof.font, 0).ok_or("invalid sketch font")?;
    let contextual = label::settings::feature_tags(&face).contains("calt");
    let mut options = label::Options::default();
    // Hidden parts belong to the main sheet. A repeat SVG is a separate
    // page. Show the same base glyphs on both sides of a part comparison.
    if contextual && plain.is_some() {
        options.features.push(("calt", 0));
        report["disabled_features"] = json!(["calt"]);
    }
    let instance = label::Instance::new(&mut shaper, &proof.font, options)?;
    let mut alternate = BTreeMap::new();
    for (c, d) in plain.into_iter().flatten() {
        if let Some(id) = face.glyph_index(*c) {
            alternate.insert(id.0, &d.paths);
        }
    }
    let blank: String = plain
        .into_iter()
        .flatten()
        .filter(|(_, d)| d.paths.is_empty())
        .map(|(&c, _)| c)
        .collect();
    let ascent = f32::from(face.ascender());
    let depth = ascent - f32::from(face.descender());
    let rows = |px: u16| (depth * f32::from(px) / 1000.).ceil() as u32 + 12;
    let repeat = before.is_none() && plain.is_none() && contextual;
    if repeat {
        report["comparison"] = json!("calt");
    }
    let styles = 1 + u32::from(plain.is_some() || before.is_some() || repeat);
    let line_height = sizes.iter().map(|px| rows(*px) * styles).sum::<u32>() + 20;
    let mut chars: Vec<_> = panels
        .iter()
        .flat_map(|p| p.group.chars().map(|c| (c, p.page.is_ok())))
        .collect();
    let listed: std::collections::BTreeSet<_> = chars.iter().map(|(c, _)| *c).collect();
    chars.extend(
        proof
            .art
            .keys()
            .filter(|&&c| !c.is_whitespace() && !listed.contains(&c))
            .map(|&c| (c, true)),
    );
    let grid_height = TILE * (chars.len() as u32).div_ceil(COLUMNS);
    let reviewing = !matches!(report["status"].as_str(), Some("unchanged" | "spacing"));
    let spacing_bars;
    let bars = if reviewing {
        &proof.audit.bars
    } else {
        spacing_bars =
            super::related::rows(&proof.art, f64::from(face.capital_height().unwrap_or(700)));
        &spacing_bars
    };
    let fixed = grid_height + 162 + bars.len() as u32 * 148;
    if fixed > MAX_HEIGHT || line_height > MAX_HEIGHT - fixed && !samples.is_empty() {
        return Err("use fewer characters or smaller sizes for this PNG".into());
    }
    let count = samples
        .len()
        .min(12)
        .min(((MAX_HEIGHT - fixed) / line_height) as usize);
    let height = fixed + count as u32 * line_height;
    let review = inspection::rows(proof, MAX_HEIGHT - height);
    let height = height + review.len() as u32 * inspection::HEIGHT;
    let mut paper = Paper(Pixmap::new(WIDTH, height).ok_or("cannot allocate proof")?);
    paper.0.fill(color(PAPER));
    let ready = report["complete"] == true;
    let accent = if ready { INK } else { RED };
    paper.block(0, 0, WIDTH, 6, accent);
    paper.legend(MARGIN, 29, report["family"].as_str().unwrap(), 2, INK);
    let status = report["status"].as_str().unwrap();
    paper.legend(
        WIDTH - MARGIN - 14 * status.len() as u32,
        29,
        status,
        2,
        accent,
    );
    let coverage = &report["samples"];
    if let Some(text) = headline(coverage, count) {
        let color = if coverage["complete"] == true {
            NOTE
        } else {
            RED
        };
        paper.legend(MARGIN, 51, &text, 1, color);
    }
    let lint = &proof.audit.lint;
    if lint.truncated || lint.warnings + lint.accepted > 0 || !lint.unused_exceptions.is_empty() {
        let action = if lint.blocked { "BLOCKED" } else { "LINT" };
        let more = if lint.truncated { " / INCOMPLETE" } else { "" };
        let summary = format!(
            "{action} / {} WARNINGS / {} ACCEPTED / {} UNUSED{more}",
            lint.warnings,
            lint.accepted,
            lint.unused_exceptions.len()
        );
        let color = if lint.blocked
            || lint.truncated
            || lint.warnings > 0
            || !lint.unused_exceptions.is_empty()
        {
            RED
        } else {
            NOTE
        };
        paper.legend(
            WIDTH - MARGIN - 7 * summary.len() as u32,
            51,
            &summary,
            1,
            color,
        );
    }
    let width = WIDTH - 2 * MARGIN;
    let mut y = 68;
    let mut clipped = vec![];
    let mut placements = vec![];
    for (i, text) in samples.iter().take(count).enumerate() {
        paper.block(MARGIN, y, width, 1, RULE);
        y += 10;
        let line = instance
            .shape(text)
            .map_err(|_| format!("check printable characters in sample {}", i + 1))?;
        let prior = before
            .map(|bytes| label::inspect(bytes, text, Default::default()))
            .transpose()?;
        let disabled = repeat
            .then(|| {
                label::inspect(
                    &proof.font,
                    text,
                    label::Options {
                        features: vec![("calt", 0)],
                        ..Default::default()
                    },
                )
            })
            .transpose()?;
        let label_color = if coverage["lines"][i]["supported"] == false {
            RED
        } else {
            NOTE
        };
        let mut visible = Vec::new();
        for &px in sizes {
            let s = f32::from(px) / 1000.;
            let start = MARGIN + 102;
            for off in 0..styles {
                let shown = if off == 0 {
                    prior.as_ref().unwrap_or(&line)
                } else {
                    disabled.as_ref().unwrap_or(&line)
                };
                let suffix = match (styles, off) {
                    (2, 0) if prior.is_some() => " OLD",
                    (2, 1) if prior.is_some() => " NEW",
                    (2, 0) => " ON",
                    (2, 1) => " OFF",
                    _ => "",
                };
                let baseline = y + 6 + (ascent * s).ceil() as u32;
                paper.legend(
                    MARGIN,
                    y + rows(px) / 2 - 3,
                    &format!("{:02} / {px}PX{suffix}", i + 1),
                    1,
                    label_color,
                );
                let mut end = 0;
                for (j, g) in shown.glyphs.iter().enumerate() {
                    let x = start as f32 + g.x as f32 * s;
                    let right = g.ink.map_or(g.x, |b| b[2]).max(g.x + i64::from(g.advance));
                    if start as f32 + right as f32 * s > (WIDTH - MARGIN) as f32 {
                        paper.legend(WIDTH - MARGIN - 6, y + 4, "+", 1, RED);
                        break;
                    }
                    let bottom = baseline as f32 - g.y_offset as f32 * s;
                    if off == 1
                        && let Some(paths) = alternate.get(&g.id)
                    {
                        paper.glyph(paths, x, bottom, s, INK);
                    } else {
                        let renderer = if off == 0 {
                            original_face.as_ref().unwrap_or(&face)
                        } else {
                            &face
                        };
                        let paths = crate::outline::paths(renderer, GlyphId(g.id));
                        paper.glyph(&paths, x, bottom, s, if g.id == 0 { RED } else { INK });
                    }
                    end = j + 1;
                }
                y += rows(px);
                if end < shown.glyphs.len() && (prior.is_some() || off == 0) {
                    let mut cut = json!({"label":i+1,"px":px,"shown":end});
                    if prior.is_some() {
                        cut["version"] = json!(suffix.trim())
                    }
                    clipped.push(cut);
                }
                if off == styles - 1 {
                    visible.push(end);
                }
            }
        }
        placements.push(json!({"label":i+1,"origins":line.glyphs.iter().take(visible.into_iter().max().unwrap_or(0)).map(|g|[g.x,i64::from(g.y_offset)]).collect::<Vec<_>>()}));
        if let Some(disabled) = disabled {
            let changed = line
                .glyphs
                .iter()
                .zip(&disabled.glyphs)
                .enumerate()
                .filter_map(|(i, (a, b))| (a.id != b.id).then_some(i))
                .collect::<Vec<_>>();
            placements.last_mut().unwrap()["alternated"] = json!(changed);
        }
        if let Some(prior) = prior {
            placements.last_mut().unwrap()["original_origins"] = json!(
                prior
                    .glyphs
                    .iter()
                    .map(|g| [g.x, i64::from(g.y_offset)])
                    .collect::<Vec<_>>()
            );
        }
        y += 10;
    }
    for row in &review {
        inspection::draw(&mut paper, proof, row, y);
        y += inspection::HEIGHT;
    }
    for row in bars {
        paper.block(MARGIN, y, width, 1, RULE);
        let col = if row.review && !row.accepted {
            RED
        } else {
            NOTE
        };
        paper.legend(MARGIN, y + 35, "LOWER BAR", 1, NOTE);
        paper.legend(MARGIN, y + 51, "ABOVE BASE", 1, NOTE);
        let scale = (86. / depth).min(0.096);
        let baseline = y + 12 + (ascent * scale).round() as u32;
        for (idx, bar) in row.bars.iter().enumerate() {
            let d = &proof.art[&bar.character];
            let left = MARGIN + 102 + idx as u32 * 162;
            let s = scale.min(148. / f32::from(d.width));
            let x = left as f32 + (150. - f32::from(d.width) * s) * 0.5;
            paper.block(left, baseline, 150, 1, 0xa0b9b4);
            paper.glyph(&d.paths, x, baseline as f32, s, INK);
            let x0 = (x + bar.span[0] as f32 * s).round() as u32;
            let x1 = (x + bar.span[1] as f32 * s).round() as u32;
            paper.block(
                x0,
                (baseline as f32 - bar.height as f32 * s).round() as u32,
                x1 - x0,
                2,
                col,
            );
            paper.legend(
                left + 28,
                y + 116,
                &format!("U+{:04X} / {:+.0}", bar.character as u32, bar.height),
                1,
                col,
            );
        }
        paper.legend(
            MARGIN + 640,
            y + 54,
            &format!("BAR SPREAD   {:.0} UNITS", row.spread),
            1,
            col,
        );
        if row.review && !row.accepted {
            paper.legend(MARGIN + 640, y + 76, "CHECK INTENTIONAL OFFSET", 1, col);
        }
        y += 148;
    }
    if reviewing {
        report["lint"] = json!(lint);
        report["outline_review"] = json!(proof.audit);
        report["outline_review"]["shown"] = json!(review.iter().flatten().collect::<Vec<_>>());
    }
    report["lower_bars"] = json!(bars);
    paper.block(MARGIN, y, width, 1, INK);
    paper.legend(
        MARGIN,
        y + 19,
        &format!(
            "REPERTOIRE   /   {} CHARACTERS   /   HEX UNICODE",
            chars.len()
        ),
        1,
        NOTE,
    );
    if !ready {
        paper.legend(
            WIDTH - MARGIN - 196,
            y + 19,
            "CHECK ISSUES BEFORE APPLYING",
            1,
            RED,
        );
    }
    y += 42;
    let scale = (64.0f32 / 1000.).min(62. / depth);
    for (i, (c, ok)) in chars.into_iter().enumerate() {
        let x = MARGIN + i as u32 % COLUMNS * TILE;
        let top = y + i as u32 / COLUMNS * TILE;
        paper.block(
            x,
            top,
            TILE - 1,
            TILE - 1,
            if ok { 0xf0f2eb } else { 0xffe1d6 },
        );
        paper.legend(
            x + 8,
            top + 8,
            &format!("{:04X}", c as u32),
            1,
            if ok { NOTE } else { RED },
        );
        if ok {
            let d = &proof.art[&c];
            let s = scale.min((TILE - 10) as f32 / f32::from(d.width));
            let left = x as f32 + (TILE as f32 - f32::from(d.width) * s) * 0.5;
            let baseline = top as f32 + 54. + (ascent - depth / 2.) * s;
            paper.glyph(&d.paths, left, baseline, s, INK);
        } else {
            paper.legend(x + 39, top + 36, "X", 3, RED);
            paper.legend(x + 23, top + 68, "OMITTED", 1, RED);
        }
    }
    paper.legend(
        MARGIN,
        height - 30,
        "GLYPHRY   /   PRIVATE OUTLINE PROOF",
        1,
        NOTE,
    );
    if count < samples.len() {
        paper.legend(
            WIDTH - MARGIN - 210,
            height - 30,
            &format!("SHOWING {count} OF {} SAMPLES", samples.len()),
            1,
            NOTE,
        );
    }
    report["image"] = json!({"width":WIDTH,"height":height,"samples":count,"clipped":clipped,"placements":placements,"without_parts":alternate.len(),"blank_without_parts":blank});
    paper.png()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn never_infer_coverage_from_the_visible_rows() {
        let report = json!({"checked":15,"supported":14,"incomplete":[14],"lines":vec![json!({"gaps":[{"missing":["U+0064"]}]});15]});
        assert_eq!(
            headline(&report, 12).unwrap(),
            "LABELS 14/15 / CHECK 14 / MISSING U+0064 / 12 SHOWN"
        );
        assert_eq!(headline(&json!({"checked":0}), 0), None);
        assert_eq!(headline(&Value::Null, 0), None);
    }
}
