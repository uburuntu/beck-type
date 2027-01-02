//! Offline reading trials. Give reviewers the same copy in anonymous,
//! independently shuffled rows. Keep layout and reading evidence separate.
use crate::{digest, label, path::Path, sfnt};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};
use ttf_parser::GlyphId;

mod image;
pub(super) use image::Key;
pub use image::{Image, image};

#[derive(Default)]
pub struct Options<'a> {
    pub language: Option<&'a str>,
    pub sizes: &'a [u16],
    /// Embed the font bytes and sample text in a local, private HTML file.
    pub page: bool,
}

/// Optional constraints for a comparable reading size and a fixed-width slot.
#[derive(Default)]
pub struct Frame {
    /// Match the drawn height of this character to that of the first input.
    pub match_height: Option<char>,
    /// Available line length in CSS pixels. Samples never wrap or auto-shrink.
    pub measure: Option<u16>,
}

// Use a common origin for every line. The deepest left overhang and
// the farthest right edge may belong to two different samples.
#[derive(Default)]
struct Extent {
    left: i64,
    right: i64,
    limiting: usize,
}

impl Extent {
    fn include(&mut self, position: usize, (left, right): (i64, i64)) {
        self.left = self.left.min(left);
        if right > self.right || self.limiting == 0 {
            self.right = right.max(0);
            self.limiting = position;
        }
    }

    fn fit(&self, width: u16, upem: f64) -> Option<Value> {
        let units = (self.right - self.left) as f64;
        if units <= 0. {
            return None;
        }
        let size = (f64::from(width) * upem / units).floor();
        (size >= 1.).then(|| {
            json!({
                "css_px": size as u32,
                "left_padding": -self.left as f64 * size / upem,
                "rightmost_sample": self.limiting
            })
        })
    }
}

pub struct Trial {
    pub report: Value,
    pub html: Option<String>,
}

type Check<T> = Result<T, String>;

#[derive(PartialEq, Eq, PartialOrd, Ord)]
struct Layout {
    em: i32,
    display_scale: u64,
    leading: i64,
    advance: i64,
    // Encoded origins and the actual outline commands, independent of IDs.
    ink: String,
}

fn layout(
    face: &ttf_parser::Face<'_>,
    line: &label::Report,
    scale: f64,
    shapes: &mut BTreeMap<u16, String>,
) -> Check<Layout> {
    let leading = line
        .glyphs
        .iter()
        .find(|g| g.ink.is_some())
        .ok_or("no visible ink")?
        .x;
    let mut ink = vec![];
    for g in line.glyphs.iter().filter(|g| g.ink.is_some()) {
        let shape = shapes.entry(g.id).or_insert_with(|| {
            let mut path = Path::default();
            face.outline_glyph(GlyphId(g.id), &mut path);
            digest(path.0.as_bytes())
        });
        ink.push((g.x - leading, g.y_offset, shape.clone()));
    }
    Ok(Layout {
        em: line.upem,
        display_scale: scale.to_bits(),
        leading,
        advance: line.glyphs.iter().map(|g| i64::from(g.advance)).sum(),
        ink: digest(&serde_json::to_vec(&ink).unwrap()),
    })
}

/// Compare one to six actual font binaries at their default settings.
/// A single font can expose different spellings drawn identically. The
/// report uses one-based input indices and never includes the private copy.
/// Each selected font must shape every sample without missing ink.
pub fn audition(fonts: &[&[u8]], samples: &[u8], options: Options<'_>) -> Check<Trial> {
    framed(fonts, samples, options, Frame::default())
}

/// Run an audition with optional visual size matching and a fixed measure.
/// Measure the actual ink extrema of a directly mapped reference glyph,
/// independent of metadata, sidebearings and off-curve control points.
pub fn framed(fonts: &[&[u8]], samples: &[u8], options: Options<'_>, frame: Frame) -> Check<Trial> {
    prepare(fonts, samples, options, frame, None)
}

fn prepare(
    fonts: &[&[u8]],
    samples: &[u8],
    options: Options<'_>,
    frame: Frame,
    mut page: Option<&mut image::Page>,
) -> Check<Trial> {
    use kurbo::Shape;
    if frame.measure.is_some_and(|n| !(16..=8192).contains(&n)) {
        return Err("choose a measure of 16 to 8192 CSS pixels".into());
    }
    if !(1..=6).contains(&fonts.len()) {
        return Err("choose one to six fonts".into());
    }
    let labels = label::sample_texts(samples)?;
    if !(1..=2048).contains(&labels.len())
        || labels.iter().any(|s| {
            s.trim().is_empty() || s.chars().count() > 128 || s.chars().any(char::is_control)
        })
    {
        return Err("choose 1 to 2048 nonblank single-line samples of up to 128 characters".into());
    }
    let sizes = if options.sizes.is_empty() {
        &[22u16, 54][..]
    } else {
        options.sizes
    };
    if sizes.len() > 6
        || sizes.iter().any(|n| !(8..=256).contains(n))
        || sizes.iter().collect::<BTreeSet<_>>().len() != sizes.len()
    {
        return Err("choose one to six distinct sizes from 8 to 256 px".into());
    }
    let mut variants: Vec<BTreeMap<Layout, Vec<usize>>> =
        labels.iter().map(|_| BTreeMap::new()).collect();
    let mut different = BTreeSet::new();
    let mut sources = vec![];
    let mut info = vec![];
    let mut total = 0;
    let mut reference = None;
    for (index, &bytes) in fonts.iter().enumerate() {
        let number = index + 1;
        let data = sfnt(bytes)?;
        total += data.len();
        if total > 32 * 1024 * 1024 {
            return Err("choose fonts totalling at most 32 MiB decoded".into());
        }
        if data.starts_with(b"ttcf") {
            return Err("choose a single font instead of a collection".into());
        }
        let mut face = rustybuzz::Face::from_slice(&data, 0)
            .ok_or_else(|| format!("invalid font {number}"))?;
        let decoded =
            ttf_parser::Face::parse(&data, 0).map_err(|_| format!("invalid font {number}"))?;
        let upem = f64::from(decoded.units_per_em());
        let mut factor = 1.;
        let mut height = None;
        if let Some(c) = frame.match_height {
            let error = || {
                format!(
                    "font {number} needs a visible reference drawing for U+{:04X}",
                    c as u32
                )
            };
            let id = decoded.glyph_index(c).ok_or_else(error)?;
            let h = crate::outline::paths(&decoded, id)
                .iter()
                .map(Shape::bounding_box)
                .reduce(|a, b| a.union(b))
                .ok_or_else(error)?
                .height();
            if h <= 0. || !h.is_finite() {
                return Err(error());
            }
            height = Some(h);
            let ratio = h / upem;
            factor = *reference.get_or_insert(ratio) / ratio;
            if !(0.5..=2.).contains(&factor) {
                return Err(format!(
                    "height match scales font {number} beyond half or double. Choose a more comparable letter"
                ));
            }
        }
        let mut overflow = Vec::new();
        let mut extent = Extent::default();
        let instance = label::Instance::new(
            &mut face,
            bytes,
            label::Options {
                language: options.language,
                ..Default::default()
            },
        )?;
        let mut cache = BTreeMap::new();
        let mut same: BTreeMap<String, Vec<usize>> = BTreeMap::new();
        let mut changed = vec![];
        let mut raw = vec![];
        let mut advances = vec![];
        for (i, text) in labels.iter().enumerate() {
            let position = i + 1;
            let problem = |message: &str| format!("font {number}, sample {position}: {message}");
            let line = instance
                .shape(text)
                .map_err(|_| problem("check the spelling and direction"))?;
            if line.shaped_missing || !line.unrendered.is_empty() {
                return Err(problem(
                    "missing or blank glyphs. Inspect the spelling before including it",
                ));
            }
            if !line.missing_direct.is_empty() {
                raw.push(position)
            }
            let item = layout(&decoded, &line, factor, &mut cache).map_err(|s| problem(&s))?;
            advances.push(item.advance);
            if let Some(max) = frame.measure {
                let bounds = line
                    .glyphs
                    .iter()
                    .filter_map(|g| g.ink)
                    .fold((0, item.advance), |(l, r), ink| {
                        (l.min(ink[0]), r.max(ink[2]))
                    });
                extent.include(position, bounds);
                for &px in sizes {
                    let scale = f64::from(px) * factor / upem;
                    let start = bounds.0 as f64 * scale;
                    let end = bounds.1 as f64 * scale;
                    if start < 0. || end > f64::from(max) + 1e-6 {
                        overflow.push(json!({
                            "sample": position, "size": px, "left": start, "right": end,
                            "advance": item.advance as f64 * scale,
                            "over_by": (-start).max(0.) + (end - f64::from(max)).max(0.)
                        }));
                    }
                }
            }
            if let Some(page) = &mut page {
                page.include(number, i, f64::from(sizes[0]) * factor / upem, line);
            }
            same.entry(item.ink.clone()).or_default().push(position);
            let group = variants[i].entry(item).or_default();
            group.push(number);
            if group[0] != 1 {
                changed.push(position);
                different.insert(position);
            }
        }
        let mut matches: Vec<_> = same
            .into_values()
            .filter(|set| {
                set.iter()
                    .skip(1)
                    .any(|&n| labels[n - 1] != labels[set[0] - 1])
            })
            .collect();
        matches.sort();
        let fit = frame.measure.and_then(|width| extent.fit(width, upem));
        info.push(json!({
            "fit": fit, "scale": factor, "height_units": height, "overflow": overflow,
            "font": number, "sha256": digest(bytes), "units_per_em": decoded.units_per_em(),
            "same_ink": matches, "missing_direct": raw, "changed_from_first": changed,
            "advances": advances
        }));
        if options.page {
            sources.push(STANDARD.encode(data))
        }
    }
    let groups = variants
        .into_iter()
        .map(|line| line.into_values().collect::<Vec<_>>())
        .collect::<Vec<_>>();
    let report = json!({"match_height":frame.match_height,"measure":frame.measure,"fonts":info,"samples":labels.len(),"samples_sha256":digest(samples),"sizes":sizes,
        "language":options.language,"different":different,"groups":groups});
    let html = options.page.then(|| {
        // No sample, name or font bytes are inserted directly in markup.
        let payload = json!({"fonts":sources,"words":labels,"report":report});
        let encoded = STANDARD.encode(serde_json::to_vec(&payload).unwrap());
        include_str!("audition.html")
            .replace("/*PROGRAM*/", include_str!("audition.js"))
            .replace("PAYLOAD64", &encoded)
    });
    Ok(Trial { report, html })
}

#[cfg(test)]
mod tests {
    use super::*;
    const PORT: &[u8] = include_bytes!("../../../../arcade/port/PortPicnic.ttf");
    const BASE: &[u8] = include_bytes!("../../../../arcade/port/base.ttf");
    const PIP: &[u8] = include_bytes!("../../../../arcade/pip/revised.ttf");

    #[test]
    fn names_are_indistinguishable_in_the_base_too() {
        let words = r#"["Зоя","Эоя","3оя","Тася","Тася"]"#;
        let result = audition(
            &[PORT, BASE, PIP],
            words.as_bytes(),
            Options {
                language: Some("ru"),
                page: true,
                ..Default::default()
            },
        )
        .unwrap();
        for i in 0..2 {
            assert_eq!(result.report["fonts"][i]["same_ink"], json!([[1, 2, 3]]));
        }
        assert_eq!(result.report["fonts"][2]["same_ink"], json!([]));
        assert_eq!(result.report["different"], json!([1, 2, 3, 4, 5]));
        assert!(!result.report.to_string().contains("Зоя"));
        let html = result.html.unwrap();
        assert!(!html.contains("Тася") && !html.contains("PAYLOAD64"));
        assert!(html.contains("Reading trial"));
    }

    #[test]
    fn fit_reserves_left_overhang_even_when_another_line_is_longer() {
        let mut extent = Extent::default();
        extent.include(1, (-100, 900));
        extent.include(2, (0, 1900));
        let fit = extent.fit(100, 1000.).unwrap();
        assert_eq!(
            fit,
            json!({"css_px":50,"left_padding":5.0,"rightmost_sample":2})
        );
        extent.include(3, (0, 101_000));
        assert!(extent.fit(100, 1000.).is_none());
    }

    #[test]
    fn frame_matches_real_ink_and_reports_a_narrow_measure_without_echoing_copy() {
        let options = Options {
            sizes: &[48],
            ..Default::default()
        };
        let frame = Frame {
            match_height: Some('H'),
            measure: Some(16),
        };
        let samples = br#"["NOMINAL"]"#;
        let trial = framed(&[PORT, PIP], samples, options, frame).unwrap();
        assert!(!trial.report.to_string().contains("NOMINAL"));
        let mut heights = vec![];
        for font in trial.report["fonts"].as_array().unwrap() {
            assert_eq!(font["overflow"][0]["sample"], 1);
            heights.push(
                font["height_units"].as_f64().unwrap() * font["scale"].as_f64().unwrap()
                    / font["units_per_em"].as_f64().unwrap(),
            );
        }
        assert!((heights[0] - heights[1]).abs() < 1e-8);
        assert!(
            framed(
                &[PORT],
                samples,
                Default::default(),
                Frame {
                    match_height: Some(' '),
                    measure: None
                }
            )
            .is_err()
        );
    }

    #[test]
    fn group_coincident_variants_and_refuse_missing_ink() {
        let samples = br#"["A","AB","BA"]"#;
        let equal = audition(&[PIP, PIP], samples, Options::default()).unwrap();
        assert!(equal.html.is_none());
        assert_eq!(
            equal.report["groups"],
            json!([[[1, 2]], [[1, 2]], [[1, 2]]])
        );
        assert_eq!(equal.report["different"], json!([]));
        for input in ["[]", r#"["  "]"#, r#"["A","東京"]"#, r#"["a\nb"]"#] {
            assert!(audition(&[PIP], input.as_bytes(), Default::default()).is_err());
        }
        assert!(
            audition(
                &[PIP],
                samples,
                Options {
                    sizes: &[24, 24],
                    ..Default::default()
                }
            )
            .is_err()
        );
        assert!(audition(&[], samples, Default::default()).is_err());
        assert!(audition(&[PIP; 7], samples, Default::default()).is_err());
    }
}
