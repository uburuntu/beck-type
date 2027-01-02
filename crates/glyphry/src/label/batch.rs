//! Review a private set of labels without stopping at the first missing
//! glyph. Preserve the submitted spelling and check canonical alternatives.
mod accents;
mod page;
use super::{
    Axis, Direction, Glyph, Instance, LineMetrics, MarkReview, Options, Report, sample_texts,
};
pub use accents::{Accent, Measurement, Rendering};
pub use page::proof;
use rustybuzz::Face;
use serde::Serialize;
use std::collections::{BTreeMap, BTreeSet};
use unicode_normalization::UnicodeNormalization;

#[derive(Serialize, Debug)]
pub struct Batch {
    pub sha256: String,
    pub samples_sha256: String,
    pub upem: i32,
    pub line_metrics: LineMetrics,
    pub axes: BTreeMap<String, Axis>,
    pub features: BTreeMap<String, u32>,
    pub language: Option<String>,
    pub checked: usize,
    pub spellings: usize,
    /// Complete outline coverage across all spellings, independent of
    /// shaping differences and advisory checks below.
    pub complete: bool,
    /// One-based label numbers, once per label in each applicable list.
    pub incomplete: Vec<usize>,
    pub different_layout: Vec<usize>,
    pub outside_line: Vec<usize>,
    pub review_marks: Vec<usize>,
    pub unchecked_marks: Vec<usize>,
    pub labels: Vec<Vec<Spelling>>,
}

#[derive(Serialize, Debug)]
pub struct Spelling {
    pub forms: Vec<&'static str>,
    pub direction: Direction,
    pub advance: i64,
    pub glyphs: usize,
    pub missing_direct: BTreeSet<String>,
    /// Half-open UTF-8 cluster ranges in this particular spelling.
    pub missing: BTreeSet<[usize; 2]>,
    pub unrendered: BTreeSet<[usize; 2]>,
    pub script_conflicts: Vec<usize>,
    pub bidi_controls: Vec<usize>,
    pub mark_review: Vec<MarkReview>,
    pub accents: Vec<Accent>,
    pub unchecked_marks: Vec<[usize; 2]>,
    pub outside_line: Vec<Overflow>,
    /// Omitted for incomplete shapes. Byte offsets can differ by design.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub same_layout: Option<bool>,
}

#[derive(Serialize, Debug)]
pub struct Overflow {
    pub bytes: [usize; 2],
    /// Excess in font units. Glyph boxes are conservative.
    pub above: i64,
    pub below: i64,
}

fn complete(r: &Report) -> bool {
    !r.shaped_missing && r.unrendered.is_empty()
}

fn summarize(
    accents: Vec<Accent>,
    forms: Vec<&'static str>,
    r: Report,
    same_layout: Option<bool>,
) -> Spelling {
    let bytes = |g: &Glyph| [g.byte, g.byte_end];
    let outside_line = r
        .glyphs
        .iter()
        .filter(|g| g.id != 0)
        .filter_map(|g| {
            let [_, bottom, _, top] = g.ink?;
            let above = (top - i64::from(r.line_metrics.ascent)).max(0);
            let below = (i64::from(r.line_metrics.descent) - bottom).max(0);
            (above + below > 0).then(|| Overflow {
                bytes: bytes(g),
                above,
                below,
            })
        })
        .collect();
    Spelling {
        forms,
        direction: r.direction,
        advance: r.glyphs.iter().map(|g| i64::from(g.advance)).sum(),
        glyphs: r.glyphs.len(),
        missing_direct: r.missing_direct.into_iter().collect(),
        missing: r.glyphs.iter().filter(|g| g.id == 0).map(bytes).collect(),
        unrendered: r.unrendered.iter().map(|&i| bytes(&r.glyphs[i])).collect(),
        script_conflicts: r.script_conflicts,
        bidi_controls: r.bidi_controls,
        mark_review: r.mark_review,
        unchecked_marks: accents
            .iter()
            .filter(|a| matches!(a.rendering, Rendering::Unresolved))
            .map(|a| a.bytes)
            .collect(),
        accents,
        outside_line,
        same_layout,
    }
}

pub(super) fn forms(text: &str) -> Vec<(String, Vec<&'static str>)> {
    let mut group = vec![(text.to_string(), vec!["input"])];
    for (name, spelling) in [
        ("nfc", text.nfc().collect::<String>()),
        ("nfd", text.nfd().collect()),
    ] {
        if let Some((_, names)) = group.iter_mut().find(|(s, _)| s == &spelling) {
            names.push(name);
        } else {
            group.push((spelling, vec![name]));
        }
    }
    group
}

fn review(
    mut sheet: Option<&mut page::Sheet>,
    ink: &mut accents::Ink,
    instance: &Instance<'_, '_>,
    text: &str,
) -> Result<Vec<Spelling>, String> {
    let mut group = Vec::new();
    for (spelling, names) in forms(text) {
        let report = instance.shape(&spelling)?;
        if let Some(page) = sheet.as_deref_mut() {
            page.push(instance.face(), &spelling, &report, group.is_empty())?;
        }
        let accents = ink.inspect(instance.face(), &spelling, &report);
        group.push((names, report, accents));
    }
    let positions = |g: &Glyph| (g.id, g.x, g.advance, g.x_offset, g.y_offset);
    let (names, input, original) = group.remove(0);
    let comparisons = group
        .into_iter()
        .map(|(forms, other, accents)| {
            let same = (complete(&input) && complete(&other)).then(|| {
                input.direction == other.direction
                    && input
                        .glyphs
                        .iter()
                        .map(positions)
                        .eq(other.glyphs.iter().map(positions))
            });
            summarize(accents, forms, other, same)
        })
        .collect::<Vec<_>>();
    let ready = complete(&input);
    let mut result = vec![summarize(original, names, input, ready.then_some(true))];
    result.extend(comparisons);
    Ok(result)
}

/// Check the raw input, NFC and NFD at the same instance and settings.
/// Never ask the system for a substitute. A direct mapping is optional
/// when shaping can draw the supplied spelling in full.
pub fn inspect(bytes: &[u8], samples: &[u8], options: Options<'_>) -> Result<Batch, String> {
    collect(bytes, &crate::sfnt(bytes)?, samples, options, None)
}

fn collect(
    bytes: &[u8],
    data: &[u8],
    samples: &[u8],
    options: Options<'_>,
    mut sheet: Option<&mut page::Sheet>,
) -> Result<Batch, String> {
    let words = sample_texts(samples)?;
    if !(1..=4096).contains(&words.len()) {
        return Err("inspect needs 1 to 4096 labels".into());
    }
    let mut face = Face::from_slice(data, 0).ok_or("invalid sfnt font")?;
    let instance = Instance::new(&mut face, bytes, options)?;
    let mut batch = Batch {
        sha256: instance.sha256.clone(),
        samples_sha256: crate::digest(samples),
        upem: instance.face.units_per_em(),
        line_metrics: LineMetrics::read(instance.face()),
        axes: instance.settings.axes.clone(),
        features: instance.settings.features.clone(),
        language: instance.language.clone(),
        checked: words.len(),
        spellings: 0,
        complete: true,
        incomplete: vec![],
        different_layout: vec![],
        outside_line: vec![],
        review_marks: vec![],
        unchecked_marks: vec![],
        labels: vec![],
    };
    let mut ink = accents::Ink::default();
    for (i, text) in words.iter().enumerate() {
        let n = i + 1;
        if !(1..=256).contains(&text.chars().count()) {
            return Err(format!("sample {n} needs 1 to 256 characters"));
        }
        let spellings = review(sheet.as_deref_mut(), &mut ink, &instance, text)
            .map_err(|e| format!("sample {n}: {e}"))?;
        batch.spellings += spellings.len();
        if spellings
            .iter()
            .any(|s| !s.missing.is_empty() || !s.unrendered.is_empty())
        {
            batch.incomplete.push(n);
        }
        if spellings.iter().any(|s| s.same_layout == Some(false)) {
            batch.different_layout.push(n);
        }
        if spellings.iter().any(|s| !s.outside_line.is_empty()) {
            batch.outside_line.push(n);
        }
        if spellings
            .iter()
            .any(|s| !s.mark_review.is_empty() || s.accents.iter().any(Accent::needs_review))
        {
            batch.review_marks.push(n);
        }
        if spellings.iter().any(|s| !s.unchecked_marks.is_empty()) {
            batch.unchecked_marks.push(n);
        }
        batch.labels.push(spellings);
    }
    batch.complete = batch.incomplete.is_empty();
    Ok(batch)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    const PIP: &[u8] = include_bytes!("../../../../arcade/pip/revised.ttf");
    const INTER: &[u8] = include_bytes!("../../../../vendor/inter/roman.ttf");

    #[test]
    fn distinguish_shaped_gaps_from_missing_mappings_across_the_entire_file() {
        let samples = json!(["Але\u{308}на",{"text":"Оле\u{301}г","guard":true},"Зоя","ник⛮"]);
        let batch = inspect(
            PIP,
            samples.to_string().as_bytes(),
            Options {
                language: Some("ru"),
                ..Options::default()
            },
        )
        .unwrap();
        assert_eq!(batch.checked, 4);
        assert_eq!(batch.spellings, 5);
        assert_eq!(batch.language.as_deref(), Some("ru"));
        assert!(!batch.complete);
        assert_eq!(batch.incomplete, [2, 4]);
        let first = &batch.labels[0];
        assert_eq!(first[0].forms, ["input", "nfd"]);
        assert!(first[0].missing_direct.contains("U+0308"));
        assert_eq!(first[1].forms, ["nfc"]);
        assert_eq!(first[1].same_layout, Some(true));
        assert_eq!(first[0].advance, first[1].advance);
        assert!(batch.labels[1][0].missing.contains(&[4, 8]));
        assert_eq!(batch.labels[1][0].same_layout, None);
        assert_eq!(batch.labels[2][0].forms, ["input", "nfc", "nfd"]);
        assert!(batch.labels[3][0].missing.contains(&[6, 9]));
        assert!(!json!(batch).to_string().contains("Зоя"));
        assert!(batch.different_layout.is_empty());
    }

    #[test]
    fn keep_original_bytes_even_for_partially_composed_input() {
        let samples = json!([
            "A\u{301}\u{323}",
            "VIỆT",
            "MỘC",
            "A\u{300}\u{301}\u{300}\u{301}"
        ]);
        let batch = inspect(
            INTER,
            samples.to_string().as_bytes(),
            Options {
                axes: vec![("wght", 600.)],
                ..Options::default()
            },
        )
        .unwrap();
        assert_eq!(batch.labels[0].len(), 3);
        assert_eq!(batch.labels[0][0].forms, ["input"]);
        let raw = &batch.labels[0][0];
        assert!(raw.unchecked_marks.is_empty());
        assert_eq!(raw.accents[0].bytes, [0, 5]);
        assert_eq!(raw.accents[0].glyphs, [0, 2]);
        let Rendering::Positioned { measurements } = &raw.accents[0].rendering else {
            panic!("expected a separate acute")
        };
        assert_eq!(measurements.len(), 1);
        assert_eq!(measurements[0].reference, 0);
        assert!(measurements[0].above && measurements[0].vertical_gap > 140.);
        assert!(matches!(
            batch.labels[1][0].accents[0].rendering,
            Rendering::SingleGlyph
        ));
        assert_eq!(batch.labels[0][1].forms, ["nfc"]);
        assert_eq!(batch.labels[0][2].forms, ["nfd"]);
        assert_eq!(batch.axes["wght"].value, 600.);
        assert!(batch.complete);
        assert!(batch.outside_line.contains(&4), "{batch:?}");
        assert!(batch.labels[3][0].outside_line.iter().any(|o| o.above > 0));
    }

    #[test]
    fn keep_unsupported_and_broken_clusters_visible() {
        let sample = json!(["и\u{654}", "Оле\u{301}г"]);
        let r = inspect(PIP, sample.to_string().as_bytes(), Options::default()).unwrap();
        assert_eq!(r.unchecked_marks, [1, 2]);
        assert_eq!(r.labels[0][0].unchecked_marks, [[0, 4]]);
        assert_eq!(r.labels[1][0].unchecked_marks, [[4, 8]]);
        let port = include_bytes!("../../../../arcade/port/PortPicnic.ttf");
        let r = inspect(port, sample.to_string().as_bytes(), Options::default()).unwrap();
        assert!(r.review_marks.contains(&2));
        assert!(r.labels[1][0].accents[0].needs_review());
    }

    #[test]
    fn require_printable_nonempty_labels_and_bound_the_work() {
        for s in [
            json!([]),
            json!([""]),
            json!(["A".repeat(257)]),
            json!(vec!["A"; 4097]),
        ] {
            assert!(inspect(PIP, s.to_string().as_bytes(), Options::default()).is_err());
        }
        let err = inspect(PIP, br#"["A","B\n"]"#, Options::default()).unwrap_err();
        assert!(err.contains("sample 2") && !err.contains('B'));
    }
}
