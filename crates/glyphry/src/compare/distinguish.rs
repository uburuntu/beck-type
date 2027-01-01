//! Compare two spellings at reading size. Keep the baseline fixed, vary
//! horizontal sampling and show any shift used to align the ink. Treat
//! near matches as questions for a reader, never as automatic failures.
use crate::{digest, label, outline, raster, sfnt};
use base64::{Engine, engine::general_purpose::STANDARD};
use kurbo::{BezPath, Rect};
use serde::Serialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;
use tiny_skia::{Color, Pixmap};
use ttf_parser::GlyphId;

type Check<T> = Result<T, String>;

/// Measurements never include the supplied text. A requested private
/// HTML proof contains both spellings and the actual sampled pixels.
pub struct Review {
    pub report: Value,
    pub html: Option<String>,
}

struct Glyph {
    paths: Vec<BezPath>,
    x: f32,
    y: f32,
}

struct Line {
    glyphs: Vec<Glyph>,
    bounds: Rect,
    advance: i64,
}

impl Line {
    fn new(instance: &label::Instance<'_, '_>, text: &str) -> Check<Self> {
        if !(1..=8).contains(&text.chars().count()) {
            return Err("choose one to eight characters per spelling".into());
        }
        let report = instance
            .shape(text)
            .map_err(|_| "check spelling and direction")?;
        if report.shaped_missing || !report.unrendered.is_empty() {
            return Err("missing glyph or blank outline".into());
        }
        let mut glyphs = Vec::new();
        let mut bounds: Option<Rect> = None;
        let mut advance = 0;
        for glyph in report.glyphs {
            advance += i64::from(glyph.advance);
            if let Some([l, b, r, t]) = glyph.ink {
                let ink = Rect::new(l as f64, b as f64, r as f64, t as f64);
                bounds = Some(bounds.map_or(ink, |q| q.union(ink)));
                glyphs.push(Glyph {
                    paths: outline::paths(instance.face(), GlyphId(glyph.id)),
                    x: glyph.x as f32,
                    y: glyph.y_offset as f32,
                });
            }
        }
        Ok(Self {
            glyphs,
            bounds: bounds.ok_or("no visible ink")?,
            advance,
        })
    }

    fn paint(&self, frame: Rect, scale: f32, phase: u8) -> Check<Vec<u8>> {
        let mut map = Pixmap::new(frame.width() as u32, frame.height() as u32)
            .ok_or("cannot allocate comparison raster")?;
        for glyph in &self.glyphs {
            let x = glyph.x * scale - frame.x0 as f32 + f32::from(phase) / 4.;
            let y = frame.y1 as f32 - glyph.y * scale;
            raster::glyph(&mut map, &glyph.paths, x, y, scale, Color::BLACK);
        }
        Ok(map.pixels().iter().map(|c| c.alpha()).collect())
    }
}

#[derive(Serialize, Debug)]
struct Match {
    // Sum of pixel minima divided by sum of maxima, using full alpha.
    overlap: f64,
    at_origin: f64,
    shift: i32,
    identical: bool,
}

fn overlap(a: &[u8], b: &[u8], width: usize, radius: i32) -> Option<Match> {
    let mass = |row: &[u8]| row.iter().map(|&n| u64::from(n)).sum::<u64>();
    let (left, right) = (mass(a), mass(b));
    if left == 0 || right == 0 {
        return None;
    }
    let intersection = |shift: i32| {
        let dx = shift.unsigned_abs() as usize;
        if dx >= width {
            return 0;
        }
        let (a, b) = if shift < 0 { (b, a) } else { (a, b) };
        a.chunks_exact(width)
            .zip(b.chunks_exact(width))
            .map(|(a, b)| {
                a[dx..]
                    .iter()
                    .zip(b)
                    .map(|(x, y)| u64::from(*x.min(y)))
                    .sum::<u64>()
            })
            .sum::<u64>()
    };
    let ratio = |shared: u64| shared as f64 / (left + right - shared) as f64;
    let start = intersection(0);
    let (mut best, mut shift) = (start, 0);
    for i in 1..=radius {
        if best == left.min(right) {
            break;
        }
        for offset in [-i, i] {
            let shared = intersection(offset);
            if shared > best {
                best = shared;
                shift = offset;
            }
        }
    }
    Some(Match {
        at_origin: ratio(start),
        overlap: ratio(best),
        shift,
        identical: start == left && start == right,
    })
}

/// Measure one to 64 explicit pairs of short strings, supplied as JSON
/// `[["3","З"],["rn","m"]]`. Use one to six distinct sizes in 8–96 px.
/// Each measurement tries four common horizontal origins and integer
/// displacements up to one eighth of an em (at most eight pixels). A
/// missing or empty side remains a separate finding, never a match.
pub fn inspect(
    bytes: &[u8],
    samples: &[u8],
    sizes: &[u16],
    options: label::Options<'_>,
    page: bool,
) -> Check<Review> {
    let pairs: Vec<[String; 2]> = crate::parse(samples, "spelling pairs")?;
    if !(1..=64).contains(&pairs.len()) {
        return Err("choose 1 to 64 pairs of spellings".into());
    }
    if !(1..=6).contains(&sizes.len())
        || sizes.iter().any(|n| !(8..=96).contains(n))
        || sizes.iter().collect::<BTreeSet<_>>().len() != sizes.len()
    {
        return Err("choose one to six distinct sizes from 8 to 96 px".into());
    }
    let settings = json!({"direction":options.direction,"language":options.language,
        "axes":options.axes,"features":options.features});
    let data = sfnt(bytes)?;
    let mut face = rustybuzz::Face::from_slice(&data, 0).ok_or("invalid font")?;
    let instance = label::Instance::new(&mut face, bytes, options)?;
    let em = instance.face().units_per_em();
    let mut budget = 12_000_000u64;
    let mut rows = vec![];
    let mut pictures = vec![];
    let mut skipped = 0;
    for (i, pair) in pairs.iter().enumerate() {
        let number = i + 1;
        if pair[0] == pair[1] {
            return Err(format!("pair {number}: supply distinct spellings"));
        }
        let line = pair.each_ref().map(|text| Line::new(&instance, text));
        let [Ok(a), Ok(b)] = &line else {
            skipped += 1;
            rows.push(json!({"pair":number,"issues":line.map(Result::err)}));
            continue;
        };
        let bounds = a.bounds.union(b.bounds);
        let mut readings = Vec::new();
        for &px in sizes {
            let scale = f64::from(px) / f64::from(em);
            let frame = Rect::new(
                bounds.x0 * scale,
                bounds.y0 * scale,
                bounds.x1 * scale,
                bounds.y1 * scale,
            )
            .expand()
            .inflate(2., 2.);
            let w = frame.width() as usize;
            let h = frame.height() as usize;
            if w > 2048 || h > 512 {
                return Err(format!(
                    "pair {number}: choose shorter spellings or smaller sizes"
                ));
            }
            budget = budget
                .checked_sub((w * h * 4) as u64)
                .ok_or("reduce the number of pairs or sizes")?;
            let radius = i32::from((px / 8).min(8));
            let mut phases = vec![];
            let mut pixels = vec![];
            for phase in 0..4 {
                let first = a.paint(frame, scale as f32, phase)?;
                let second = b.paint(frame, scale as f32, phase)?;
                phases.push(overlap(&first, &second, w, radius));
                if page {
                    pixels.push([STANDARD.encode(&first), STANDARD.encode(&second)]);
                }
            }
            readings.push(json!({"px":px,"phases":phases}));
            if page {
                pictures.push(json!({"pair":number,"px":px,"width":w,"height":h,"pixels":pixels}));
            }
        }
        rows.push(json!({"pair":number,"advances":[a.advance,b.advance],"readings":readings}));
    }
    let report = json!({"settings":settings,"font_sha256":digest(bytes),"samples_sha256":digest(samples),
        "sizes":sizes,"upem":em,"checked":pairs.len()-skipped,"skipped":skipped,"pairs":rows});
    let html = page.then(|| {
        let payload = json!({"report":report,"samples":pairs,"pictures":pictures})
            .to_string()
            .replace('<', "\\u003c")
            .replace('>', "\\u003e")
            .replace('&', "\\u0026");
        include_str!("distinguish.html").replacen("@@DATA@@", &payload, 1)
    });
    Ok(Review { report, html })
}

#[cfg(test)]
mod tests {
    use super::*;
    const PIP: &[u8] = include_bytes!("../../../../arcade/pip/revised.ttf");
    const PORT: &[u8] = include_bytes!("../../../../arcade/port/PortPicnic.ttf");

    #[test]
    fn shift_keeps_the_full_mass_and_never_wraps_rows() {
        let a = [0, 0, 255, 0, 0, 0];
        let b = [0, 0, 0, 255, 0, 0];
        let c = [0, 255, 0, 0, 0, 128];
        assert!(overlap(&a, &[0; 6], 3, 2).is_none());
        assert_eq!(overlap(&a, &b, 3, 2).unwrap().overlap, 0.);
        let result = overlap(&a, &c, 3, 2).unwrap();
        assert!(!result.identical);
        assert_eq!(result.shift, 1);
        assert_eq!(result.at_origin, 0.);
        assert_eq!(result.overlap, 255. / 383.);
        assert_eq!(overlap(&c, &a, 3, 2).unwrap().shift, -1);
    }

    #[test]
    fn identical_russian_spellings_change_with_the_font() {
        let input = r#"[["Зоя","3оя"],["Эоя","Зоя"]]"#.as_bytes();
        for (font, same) in [(PORT, true), (PIP, false)] {
            let trial = inspect(
                font,
                input,
                &[16, 32, 64],
                label::Options {
                    language: Some("ru"),
                    ..Default::default()
                },
                true,
            )
            .unwrap();
            assert_eq!(trial.report["checked"], 2);
            for pair in trial.report["pairs"].as_array().unwrap() {
                for size in pair["readings"].as_array().unwrap() {
                    for phase in size["phases"].as_array().unwrap() {
                        assert_eq!(phase["identical"], same);
                        assert_eq!(phase["overlap"] == 1., same);
                    }
                }
            }
            assert!(!trial.report.to_string().contains("Зоя"));
            assert!(trial.html.unwrap().contains("Зоя"));
        }
    }

    #[test]
    fn unrelated_pairs_survive_missing_or_blank_sides() {
        let input = r#"[["A","🪷"],[" "," "],["B","D"]]"#;
        let check = |samples: &str, sizes: &[u16]| {
            inspect(
                PIP,
                samples.as_bytes(),
                sizes,
                label::Options::default(),
                false,
            )
        };
        assert!(check(input, &[24]).is_err());
        let data = check(&input.replace(r#"" "," ""#, r#"" ","A""#), &[18]).unwrap();
        assert_eq!(data.report["checked"], 1);
        assert_eq!(data.report["skipped"], 2);
        assert!(data.report["pairs"][0]["issues"][1].is_string());
        assert!(data.report["pairs"][1]["issues"][0].is_string());
        assert_eq!(data.report["pairs"][2]["pair"], 3);
        assert!(data.html.is_none());
        assert!(check(r#"[["a","b"]]"#, &[16, 16]).is_err());
        assert!(check(r#"[["a","b"]]"#, &[97]).is_err());
        assert!(check("[]", &[16]).is_err());
    }
}
