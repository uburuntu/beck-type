//! Render the same selected outlines and shaped origins as the revision
//! check. The private page contains path commands and labels, no binaries.
use super::{Review, check_at};
use crate::{label, path::Path, sfnt, web::codes};
use serde::Serialize;
use serde_json::json;
use std::collections::{BTreeMap, BTreeSet};
use ttf_parser::GlyphId;

type Check<T> = Result<T, String>;

#[derive(Serialize)]
struct Mark {
    id: u16,
    x: i64,
    y: i32,
}

#[derive(Serialize)]
struct Line {
    width: i64,
    marks: Vec<Mark>,
}

#[derive(Serialize)]
struct Side {
    paths: BTreeMap<u16, String>,
    // One direct cmap entry per letter. Samples below may contain
    // unencoded glyphs, ligatures or marks in a different order.
    letters: BTreeMap<char, (u16, Option<u16>, Option<i16>)>,
    lines: Vec<Line>,
    upem: i32,
    ascent: i16,
    descent: i16,
}

fn side(bytes: &[u8], samples: &[impl AsRef<str>], options: label::Options<'_>) -> Check<Side> {
    let data = sfnt(bytes)?;
    let mut face = rustybuzz::Face::from_slice(&data, 0).ok_or("invalid revision font")?;
    let instance = label::Instance::new(&mut face, bytes, options)?;
    let font = instance.face();
    let mut letters = BTreeMap::new();
    let mut paths = BTreeMap::new();
    let mut budget = 16 * 1024 * 1024_usize;
    let mut remember = |id: u16| -> Check<()> {
        if let std::collections::btree_map::Entry::Vacant(key) = paths.entry(id) {
            let mut path = Path::default();
            font.outline_glyph(GlyphId(id), &mut path);
            budget = budget
                .checked_sub(path.0.len())
                .ok_or("too much artwork for a private proof. Use check without --proof")?;
            key.insert(path.0);
        }
        Ok(())
    };
    let mapped = codes(font)?;
    if mapped.len() > 4096 {
        return Err("use check without --proof above 4096 mapped characters".into());
    }
    for cp in mapped {
        let c = char::from_u32(cp).ok_or("invalid Unicode mapping")?;
        if let Some(gid) = font.glyph_index(c) {
            remember(gid.0)?;
            letters.insert(
                c,
                (
                    gid.0,
                    font.glyph_hor_advance(gid),
                    font.glyph_hor_side_bearing(gid),
                ),
            );
        }
    }
    let mut lines = Vec::with_capacity(samples.len());
    for (index, sample) in samples.iter().enumerate() {
        let report = instance
            .shape(sample.as_ref())
            .map_err(|_| format!("cannot draw sample {index}"))?;
        let mut width = 0;
        let mut marks = vec![];
        for g in report.glyphs {
            remember(g.id)?;
            width += i64::from(g.advance);
            marks.push(Mark {
                id: g.id,
                x: g.x,
                y: g.y_offset,
            });
        }
        lines.push(Line { marks, width });
    }
    Ok(Side {
        paths,
        letters,
        lines,
        upem: i32::from(font.units_per_em()),
        ascent: font.ascender(),
        descent: font.descender(),
    })
}

/// Run [super::check] and make a private HTML comparison, including incomplete
/// lines, unchanged controls and any missing or unexpected drawings.
pub fn proof(
    before: &[u8],
    after: &[u8],
    expected: &[u8],
    samples: &[impl AsRef<str>],
) -> Check<(Review, String)> {
    proof_at(before, after, expected, samples, Default::default())
}

/// Render the direct outlines and shaped samples at the location checked
/// by [check_at], including nondefault feature choices in the shaped lines.
pub fn proof_at(
    before: &[u8],
    after: &[u8],
    expected: &[u8],
    samples: &[impl AsRef<str>],
    options: label::Options<'_>,
) -> Check<(Review, String)> {
    let report = check_at(before, after, expected, samples, options.clone())?;
    let data = payload(before, after, samples, options, &report)?;
    Ok((report, page(data)))
}

pub(super) fn page(data: serde_json::Value) -> String {
    crate::outline::private_html(include_str!("proof.html"), &data)
}

pub(super) fn payload(
    before: &[u8],
    after: &[u8],
    samples: &[impl AsRef<str>],
    options: label::Options<'_>,
    report: &Review,
) -> Check<serde_json::Value> {
    if samples.len() > 2048 || samples.iter().any(|s| s.as_ref().chars().count() > 128) {
        return Err("choose up to 2048 samples of at most 128 characters for the proof".into());
    }
    let old = side(before, samples, options.clone())?;
    let new = side(after, samples, options)?;
    let ink: Vec<_> = old
        .lines
        .iter()
        .zip(&new.lines)
        .enumerate()
        .filter_map(|(i, (a, b))| {
            fn drawing<'a>(s: &'a Side, l: &Line) -> Vec<(i64, i32, &'a str)> {
                l.marks
                    .iter()
                    .filter(|m| !s.paths[&m.id].is_empty())
                    .map(|m| (m.x, m.y, s.paths[&m.id].as_str()))
                    .collect()
            }
            (drawing(&old, a) != drawing(&new, b)).then_some(i)
        })
        .collect();
    let failed: BTreeSet<_> = report
        .incomplete_before
        .iter()
        .chain(&report.incomplete_after)
        .copied()
        .chain(report.shifted.iter().map(|v| v.sample.index))
        .collect();
    let words = samples.iter().map(AsRef::as_ref).collect::<Vec<&str>>();
    let payload =
        json!({"report":report,"sides":[old,new],"samples":words,"ink":ink,"failed":failed});
    Ok(payload)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shifted_and_incomplete_are_independent_of_path_changes() {
        let old = include_bytes!("../../../../../arcade/port/base.ttf");
        let new = include_bytes!("../../../../../arcade/port/PortPicnic.ttf");
        let plan = br#"{"version":1}"#;
        let secret = "</script><em>private</em>\u{10fffd}";
        let (report, html) = proof(old, new, plan, &["POP", "ОП", secret]).unwrap();
        assert!(!report.matches);
        assert!(report.shifted.is_empty());
        assert!(!json!(report).to_string().contains("private"));
        assert!(!html.contains(secret));
        assert!(html.contains(r#""ink":[1]"#));
        assert!(html.contains(r#""failed":[1,2]"#));
        assert!(proof(old, new, plan, &["x".repeat(129)]).is_err());
    }
}
