//! Offline reading trials. Give reviewers the same copy in anonymous,
//! independently shuffled rows. Keep layout and reading evidence separate.
use crate::{digest, label, path::Path, sfnt};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};
use ttf_parser::GlyphId;

#[derive(Default)]
pub struct Options<'a> {
    pub language: Option<&'a str>,
    pub sizes: &'a [u16],
    /// Embed the font bytes and sample text in a local, private HTML file.
    pub page: bool,
}

pub struct Trial {
    pub report: Value,
    pub html: Option<String>,
}

type Check<T> = Result<T, String>;

#[derive(PartialEq, Eq, PartialOrd, Ord)]
struct Layout {
    em: i32,
    leading: i64,
    advance: i64,
    // Encoded origins and the actual outline commands, independent of IDs.
    ink: String,
}

fn layout(
    face: &ttf_parser::Face<'_>,
    line: &label::Report,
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
            let item = layout(&decoded, &line, &mut cache).map_err(|s| problem(&s))?;
            advances.push(item.advance);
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
        info.push(json!({"font":number,"sha256":digest(bytes),"units_per_em":decoded.units_per_em(),
            "same_ink":matches,"missing_direct":raw,"changed_from_first":changed,"advances":advances}));
        if options.page {
            sources.push(STANDARD.encode(data))
        }
    }
    let groups = variants
        .into_iter()
        .map(|line| line.into_values().collect::<Vec<_>>())
        .collect::<Vec<_>>();
    let report = json!({"fonts":info,"samples":labels.len(),"samples_sha256":digest(samples),"sizes":sizes,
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
