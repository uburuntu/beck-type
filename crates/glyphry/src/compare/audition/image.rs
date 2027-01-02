//! A transcription page carries pixels only. The reviewer sees a different
//! spelling in every cell. The organizer keeps the separate assignment key.
use super::{Check, Frame, Options};
use crate::{digest, label, outline, raster::Paper, sfnt};
use kurbo::{Rect, Shape};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::BTreeSet;
use tiny_skia::{Color, Pixmap};
use ttf_parser::{Face, GlyphId};
use unicode_normalization::UnicodeNormalization;

pub struct Image {
    pub png: Vec<u8>,
    pub report: Value,
}

#[derive(Deserialize, Serialize, PartialEq, Debug)]
#[serde(deny_unknown_fields)]
pub(crate) struct Key {
    pub sheet: String,
    pub rotation: usize,
    pub font_order: Vec<usize>,
}

impl Key {
    pub(crate) fn new(
        hashes: &[&str],
        file: &str,
        count: usize,
        size: u16,
        language: Option<&str>,
        reference: Option<char>,
        rotation: usize,
    ) -> Check<Self> {
        let n = hashes.len();
        if !(1..=6).contains(&n) || rotation >= n {
            return Err("choose a rotation from zero to one less than the font count".into());
        }
        if !(1..=96).contains(&count) || !count.is_multiple_of(n) {
            return Err("choose up to 96 samples in complete rows of one per font".into());
        }
        if !(8..=96).contains(&size) {
            return Err("choose a single PNG size from 8 to 96 px".into());
        }
        // Shuffle a Latin square per block. Every complete block puts
        // each font in each column once, and each word sees every font
        // once over n rotations. Preserve the plan when drawings change.
        let mut font_order = Vec::with_capacity(count);
        for block in 0..count.div_ceil(n * n) {
            let shuffled = |axis: &str| {
                let mut order: Vec<_> = (0..n).collect();
                order.sort_by_cached_key(|i| {
                    digest(format!("{file}/{block}/{axis}/{i}").as_bytes())
                });
                order
            };
            let rows = shuffled("rows");
            let columns = shuffled("columns");
            let faces = shuffled("faces");
            for offset in rows {
                if font_order.len() == count {
                    break;
                }
                font_order.extend(
                    columns
                        .iter()
                        .map(|c| 1 + faces[(c + offset + rotation) % n]),
                );
            }
        }
        let identity = (
            1,
            hashes,
            file,
            size,
            language,
            reference,
            &font_order,
            rotation,
        );
        let sheet = digest(&serde_json::to_vec(&identity).unwrap())[..10].to_ascii_uppercase();
        Ok(Self {
            sheet,
            rotation,
            font_order,
        })
    }
}

struct Line {
    sample: usize,
    scale: f64,
    glyphs: Vec<label::Glyph>,
}

pub(super) struct Page {
    key: Key,
    lines: Vec<Line>,
    bounds: Rect,
}

impl Page {
    pub(super) fn include(&mut self, font: usize, sample: usize, scale: f64, line: label::Report) {
        // Use the widest extents across all rotations so that offsets,
        // baselines and columns stay fixed even for overshoots and marks.
        for [l, b, r, t] in line.glyphs.iter().filter_map(|g| g.ink) {
            self.bounds = self.bounds.union(Rect::new(
                l as f64 * scale,
                b as f64 * scale,
                r as f64 * scale,
                t as f64 * scale,
            ));
        }
        if self.key.font_order[sample] == font {
            self.lines.push(Line {
                sample,
                scale,
                glyphs: line.glyphs,
            });
        }
    }

    fn render(&self, fonts: &[&[u8]], size: u16) -> Check<Vec<u8>> {
        let n = fonts.len() as u32;
        let rows = self.lines.len() as u32 / n;
        let bounds = self.bounds.expand();
        if bounds.width() > 4096. || bounds.height() > 512. {
            return Err("choose shorter samples or a smaller reading size".into());
        }
        let col = (bounds.width() as u32 + 64)
            .max(180)
            .max(356u32.div_ceil(n));
        let row = bounds.height() as u32 + 51;
        let width = col * n;
        let height = rows * row + 64;
        if width > 4096 || height > 8192 || width * height > 12_000_000 {
            return Err("split the reading sheet or choose a smaller size".into());
        }
        let mut paper = Paper(Pixmap::new(width, height).ok_or("cannot allocate image")?);
        paper.0.fill(Color::WHITE);
        let note = 0x496259;
        paper.block(0, 0, width, 46, 0x18362f);
        paper.legend(21, 16, &format!("READ / {}", self.key.sheet), 2, 0xf4f9ef);
        paper.legend(width - 84, 16, &format!("{size} PX"), 2, 0xe5f4bb);
        for i in 0..rows {
            paper.block(20, 46 + (i + 1) * row, width - 40, 1, 0xdde4e1);
        }
        for (i, bytes) in fonts.iter().enumerate() {
            let data = sfnt(bytes)?;
            let face = Face::parse(&data, 0).map_err(|_| "cannot reopen reading font")?;
            for line in self
                .lines
                .iter()
                .filter(|line| self.key.font_order[line.sample] == i + 1)
            {
                let x = 20 + col * (line.sample as u32 % n);
                let y = 46 + row * (line.sample as u32 / n);
                paper.legend(x, y + 11, &format!("{:02}", line.sample + 1), 2, note);
                for g in line.glyphs.iter().filter(|g| g.ink.is_some()) {
                    let paths = outline::paths(&face, GlyphId(g.id));
                    let left = x as f64 - bounds.x0 + line.scale * g.x as f64;
                    let base = (y + 35) as f64 + bounds.y1 - line.scale * f64::from(g.y_offset);
                    // Some fonts expose box metrics without a usable outline.
                    // Never silently substitute, clip a stroke or render a blank.
                    let actual = paths
                        .iter()
                        .map(Shape::bounding_box)
                        .reduce(|a, b| a.union(b))
                        .ok_or_else(|| {
                            format!("sample {} needs visible outlines", line.sample + 1)
                        })?;
                    if left + actual.x0 * line.scale < x as f64 - 2.
                        || left + actual.x1 * line.scale > f64::from(x + col - 20)
                        || base - actual.y1 * line.scale < f64::from(y + 30)
                        || base - actual.y0 * line.scale > f64::from(y + row - 3)
                    {
                        return Err(format!(
                            "sample {} exceeds the measured outline bounds",
                            line.sample + 1
                        ));
                    }
                    paper.glyph(
                        &paths,
                        left as f32,
                        base as f32,
                        line.scale as f32,
                        0x101010,
                    );
                }
                let ink = (y + 30..y + row - 2).any(|v| {
                    let left = (v * width + x - 2) as usize;
                    paper.0.pixels()[left..left + col as usize - 20]
                        .iter()
                        .any(|p| p.red() != 255)
                });
                if !ink {
                    return Err(format!("no ink in sample {}", line.sample + 1));
                }
            }
        }
        paper.encode(false)
    }
}

/// Create an anonymous, unhinted PNG at one reading size, with no
/// recoverable text layer, font files or answer key in the image.
/// Give each reader a different rotation. Keep the report for tallying.
pub fn image(
    fonts: &[&[u8]],
    samples: &[u8],
    size: u16,
    language: Option<&str>,
    reference: Option<char>,
    rotation: usize,
) -> Check<Image> {
    let labels = label::sample_texts(samples)?;
    if !(1..=6).contains(&fonts.len()) {
        return Err("choose one to six fonts".into());
    }
    if labels
        .iter()
        .map(|s| s.nfc().collect::<String>())
        .collect::<BTreeSet<_>>()
        .len()
        != labels.len()
    {
        return Err("choose a different spelling for each cell".into());
    }
    let hashes: Vec<_> = fonts.iter().map(|bytes| digest(bytes)).collect();
    let key = Key::new(
        &hashes.iter().map(String::as_str).collect::<Vec<_>>(),
        &digest(samples),
        labels.len(),
        size,
        language,
        reference,
        rotation,
    )?;
    let mut page = Page {
        key,
        lines: Vec::new(),
        bounds: Rect::ZERO,
    };
    let mut trial = super::prepare(
        fonts,
        samples,
        Options {
            language,
            sizes: &[size],
            page: false,
        },
        Frame {
            match_height: reference,
            measure: None,
        },
        Some(&mut page),
    )?;
    let png = page.render(fonts, size)?;
    trial.report["transcription"] = json!(page.key);
    Ok(Image {
        report: trial.report,
        png,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::compare::tally::tally;

    const PORT: &[u8] = include_bytes!("../../../../../arcade/port/PortPicnic.ttf");
    const PIP: &[u8] = include_bytes!("../../../../../arcade/pip/revised.ttf");

    #[test]
    fn every_word_and_column_gets_each_font_even_with_an_incomplete_block() {
        for n in 1..=6 {
            let count = n * (2 * n + 1);
            let fonts = vec!["font"; n];
            let keys: Vec<_> = (0..n)
                .map(|rotation| {
                    Key::new(&fonts, "samples", count, 17, None, None, rotation).unwrap()
                })
                .collect();
            let all: BTreeSet<_> = (1..=n).collect();
            for key in &keys {
                assert_eq!(key.font_order.len(), count);
                for row in key.font_order.chunks_exact(n) {
                    assert_eq!(row.iter().copied().collect::<BTreeSet<_>>(), all);
                }
                for block in key.font_order.chunks_exact(n * n) {
                    for c in 0..n {
                        assert_eq!(
                            block
                                .iter()
                                .skip(c)
                                .step_by(n)
                                .copied()
                                .collect::<BTreeSet<_>>(),
                            all
                        );
                    }
                }
            }
            for i in 0..count {
                assert_eq!(
                    keys.iter()
                        .map(|key| key.font_order[i])
                        .collect::<BTreeSet<_>>(),
                    all
                );
            }
        }
    }

    #[test]
    fn reversing_two_inputs_matches_rotating_the_pixels_outside_the_header() {
        fn pixels(data: &[u8]) -> Vec<u8> {
            let mut reader = png::Decoder::new(std::io::Cursor::new(data))
                .read_info()
                .unwrap();
            let mut out = vec![0; reader.output_buffer_size().unwrap()];
            let info = reader.next_frame(&mut out).unwrap();
            assert!(reader.info().uncompressed_latin1_text.is_empty());
            assert!(reader.info().compressed_latin1_text.is_empty());
            assert!(reader.info().utf8_text.is_empty());
            out[46 * info.line_size..info.buffer_size()].to_vec()
        }
        let labels = r#"["Зоя","Эоя","3оя","Тася"]"#.as_bytes();
        let draw = |fonts: &[&[u8]], rotation| {
            pixels(&image(fonts, labels, 17, None, None, rotation).unwrap().png)
        };
        let normal = draw(&[PORT, PIP], 0);
        let rotated = draw(&[PORT, PIP], 1);
        assert_ne!(normal, rotated);
        // Hold pixel size fixed. Height matching would change the reference.
        assert_eq!(normal, draw(&[PIP, PORT], 1));
        assert_eq!(rotated, draw(&[PIP, PORT], 0));
    }

    #[test]
    fn private_transcriptions_track_canonical_spellings_and_reject_mixed_sheets() {
        let samples = r#"["Зоя","Эоя","3оя","Тася"]"#.as_bytes();
        let draw =
            |rotation| image(&[PORT, PIP], samples, 17, Some("ru"), Some('о'), rotation).unwrap();
        let first = draw(0);
        let second = draw(1);
        assert_eq!(first.png, draw(0).png);
        assert_ne!(first.png, second.png);
        assert!(!crate::outline::sketch::is_sketch(&first.png));
        // Equal width and height across rotations.
        assert_eq!(&first.png[16..24], &second.png[16..24]);
        let key = &first.report["transcription"];
        let bytes = serde_json::to_vec(&first.report).unwrap();
        let read = |answers: Value| {
            serde_json::to_vec(&json!({"sheet":key["sheet"],"readings":answers})).unwrap()
        };
        let answer = read(json!(["Зоя", "PRIVATE", null, "Тася"]));
        let score = tally(&bytes, &[&answer], Some(samples)).unwrap();
        let cell =
            |i: usize| &score["by_font"][key["font_order"][i].as_u64().unwrap() as usize - 1];
        assert_eq!(cell(1)["transcriptions"]["misses"], json!({"2":1}));
        assert_eq!(cell(2)["unanswered"], 1);
        for result in [&first.report, &score] {
            for word in ["PRIVATE", "Зоя", "Тася"] {
                assert!(!result.to_string().contains(word));
            }
        }
        assert!(tally(&bytes, &[&answer], None).is_err());
        assert!(tally(&bytes, &[&answer], Some(b"[]")).is_err());
        assert!(tally(&bytes, &[&answer, &answer], Some(samples)).is_err());
        assert!(tally(&bytes, &[&read(json!(["x"]))], Some(samples)).is_err());
        assert!(
            tally(
                &serde_json::to_vec(&second.report).unwrap(),
                &[&answer],
                Some(samples)
            )
            .is_err()
        );
        let mut changed = first.report;
        changed["transcription"]["font_order"][1] = json!(99);
        assert!(
            tally(
                &serde_json::to_vec(&changed).unwrap(),
                &[&answer],
                Some(samples)
            )
            .is_err()
        );
        let words = r#"["Й"]"#.as_bytes();
        let single = image(&[PIP], words, 22, None, None, 0).unwrap();
        let answers =
            json!({"sheet":single.report["transcription"]["sheet"],"readings":["И\u{306}"]});
        let score = tally(
            &serde_json::to_vec(&single.report).unwrap(),
            &[&serde_json::to_vec(&answers).unwrap()],
            Some(words),
        )
        .unwrap();
        assert_eq!(score["by_font"][0]["transcriptions"]["canonical_only"], 1);
    }

    #[test]
    fn reject_a_repeated_spelling_bad_rotations_and_unreadable_rows() {
        let samples = r#"["Зоя","Эоя"]"#.as_bytes();
        assert!(image(&[PORT, PIP], samples, 17, None, None, 2).is_err());
        assert!(image(&[PORT], samples, 256, None, None, 0).is_err());
        assert!(image(&[PORT, PIP], r#"["Зоя"]"#.as_bytes(), 17, None, None, 0).is_err());
        assert!(image(&[PIP], r#"["Й","Й"]"#.as_bytes(), 17, None, None, 0).is_err());
        assert!(image(&[PORT], r#"["🌸"]"#.as_bytes(), 17, None, None, 0).is_err());
        let wide = serde_json::to_vec(&["О".repeat(128)]).unwrap();
        assert!(image(&[PIP], &wide, 96, None, None, 0).is_err());
    }
}
