//! Match the offline proof's accepted spellings against the actual
//! shaped line. Keep successful names private. Report only the code
//! points needed to locate a gap, with one-based line numbers.
use super::Check;
use crate::{
    label,
    outline::{attachment::combining, composition},
};
use serde_json::{Value, json};
use std::collections::BTreeSet;
use unicode_normalization::UnicodeNormalization;
use unicode_segmentation::UnicodeSegmentation;

fn code(c: char) -> String {
    format!("U+{:04X}", c as u32)
}

// A successful NFC rendering does not imply that the user's spelling
// works. Show the mapped target and the absent intermediate if a full
// decomposition failed. Adding that intermediate still needs a replay.
fn alternatives(cluster: &str, mapped: &BTreeSet<char>, gap: &mut Value) {
    let mut normalized = cluster.nfc();
    if let Some(c) = normalized.next()
        && normalized.next().is_none()
        && mapped.contains(&c)
        && !cluster.chars().eq([c])
    {
        gap["mapped_nfc"] = json!(code(c));
        if cluster.chars().count() == 3 && cluster.nfd().eq(cluster.chars()) {
            let mut prefix = cluster.chars().take(2).nfc();
            if let Some(mid) = prefix.next()
                && prefix.next().is_none()
                && !mapped.contains(&mid)
            {
                gap["missing_intermediate"] = json!(code(mid));
            }
        }
    }
}

pub(in crate::outline) fn check(
    font: &[u8],
    mapped: impl Iterator<Item = char>,
    forms: &composition::Forms,
    samples: &[String],
) -> Check<Value> {
    let mapped: BTreeSet<_> = mapped.collect();
    let mut face = rustybuzz::Face::from_slice(font, 0).ok_or("invalid sample font")?;
    let instance = label::Instance::new(&mut face, font, label::Options::default())?;
    let mut lines = vec![];
    let mut incomplete = vec![];
    let mut absent = BTreeSet::new();
    for (index, text) in samples.iter().enumerate() {
        let mut gaps = vec![];
        for (start, cluster) in text.grapheme_indices(true) {
            if forms.contains_key(cluster) {
                continue;
            }
            let missing: BTreeSet<_> = cluster
                .chars()
                .filter(|c| !mapped.contains(c))
                .map(code)
                .collect();
            if !missing.is_empty() {
                absent.extend(missing.iter().cloned());
                let mut gap = json!({"bytes":[start,start+cluster.len()],"missing":missing});
                alternatives(cluster, &mapped, &mut gap);
                gaps.push(gap);
            } else if cluster.chars().count() > 1 && cluster.chars().any(combining) {
                // A shaper can draw an unpositioned mark even when both
                // characters are mapped. No declared chain backs this one.
                gaps.push(json!({"bytes":[start,start+cluster.len()],
                    "unverified_marks":cluster.chars().filter(|&c|combining(c)).map(code).collect::<Vec<_>>()}));
            }
        }
        let mut line = json!({"label":index+1,"gaps":gaps,"supported":false});
        if let Ok(report) = instance.shape(text) {
            let complete = !report.shaped_missing
                && report.unrendered.is_empty()
                && report.covered_blanks.is_empty()
                && report.bidi_controls.is_empty()
                && report.script_conflicts.is_empty();
            line["direct"] = json!(report.missing_direct.is_empty());
            line["shaped"] = json!(complete);
            if complete && gaps.is_empty() {
                line["supported"] = json!(true);
                line["advance"] = json!(
                    report
                        .glyphs
                        .iter()
                        .map(|g| i64::from(g.advance))
                        .sum::<i64>()
                );
            }
        } else {
            line["error"] = json!("use one printable line");
        }
        if line["supported"] != true {
            incomplete.push(index + 1);
        }
        lines.push(line);
    }
    Ok(json!({
        "checked":samples.len(), "supported":samples.len() - incomplete.len(),
        "complete":incomplete.is_empty(), "incomplete":incomplete,
        "missing":absent, "lines":lines
    }))
}
