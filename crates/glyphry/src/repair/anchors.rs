//! Add isolated mark-to-base anchors to a repair project. Editable anchor
//! coordinates use the font's native units with positive y pointing up.
use super::{Recipe, compile_base};
use crate::{digest, label, parse, project, read, revision::Preview, web::codes};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};
use ttf_parser::{Face, GlyphId, gpos::PositioningSubtable};
use unicode_normalization::char::canonical_combining_class;
mod protect;
use unicode_segmentation::UnicodeSegmentation;

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Anchor {
    pub base: char,
    pub mark: char,
    /// Coordinates in the base glyph and the mark glyph that should coincide.
    pub at: [i16; 2],
    pub origin: [i16; 2],
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Proposal {
    pub before_sha256: String,
    pub anchors: Vec<Anchor>,
    /// UTF-8 byte ranges that need manual review outside simple pair positioning.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub unchecked_marks: Vec<[usize; 2]>,
    /// Layout conflicts omitted from the proposal. Values are diagnostics,
    /// never authorization to replace an existing source anchor.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub protected: Vec<String>,
}

fn pair(base: char, mark: char) -> String {
    format!("U+{:04X} with U+{:04X}", base as u32, mark as u32)
}

fn mark_origin(face: &Face<'_>, mark: GlyphId) -> Option<[i16; 2]> {
    for lookup in face.tables().gpos?.lookups {
        for subtable in lookup.subtables.into_iter::<PositioningSubtable>() {
            if let PositioningSubtable::MarkToBase(t) = subtable
                && let Some(i) = t.mark_coverage.get(mark)
                && let Some((_, a)) = t.marks.get(i)
            {
                return Some([a.x, a.y]);
            }
        }
    }
    None
}

fn mid(left: i16, right: i16) -> i16 {
    ((i32::from(left) + i32::from(right) + 1).div_euclid(2)) as i16
}

fn suggest(face: &Face<'_>, base: char, mark: char) -> Result<Anchor, String> {
    let missing = || format!("need two mapped outlines for {}", pair(base, mark));
    let b = face
        .glyph_index(base)
        .and_then(|g| face.glyph_bounding_box(g))
        .ok_or_else(missing)?;
    let id = face.glyph_index(mark).ok_or_else(missing)?;
    let m = face.glyph_bounding_box(id).ok_or_else(missing)?;
    let above = canonical_combining_class(mark) == 230;
    let at = [mid(b.x_min, b.x_max), if above { b.y_max } else { b.y_min }];
    let gap = (face.units_per_em() / 16) as i16;
    let origin = mark_origin(face, id)
        .filter(|&[x, y]| {
            let gap = if above {
                i32::from(m.y_min) - i32::from(y)
            } else {
                i32::from(y) - i32::from(m.y_max)
            };
            (0..=i32::from(face.units_per_em())).contains(&gap) && x >= m.x_min && x <= m.x_max
        })
        .unwrap_or([
            mid(m.x_min, m.x_max),
            if above {
                m.y_min.saturating_sub(gap)
            } else {
                m.y_max.saturating_add(gap)
            },
        ]);
    Ok(Anchor {
        base,
        mark,
        at,
        origin,
    })
}

/// Suggest attachments for detached or crowded pairs in a sample. Existing
/// project placements are returned as drawn, so the artist can revise them.
pub fn plan(dir: &Path, text: &str) -> Result<Proposal, String> {
    let p = project(dir)?;
    if p.kind != "repair" {
        return Err("expected a repair project for anchors".into());
    }
    let data = read(dir, "additions.json")?;
    let recipe: Recipe = parse(&data, "additions.json")?;
    let source = read(dir, "base.ttf")?;
    let bytes = compile_base(&source, &p.family, &recipe)?;
    let face = rustybuzz::Face::from_slice(&bytes, 0).ok_or("invalid repair font")?;
    if face.tables().gpos.is_none() {
        return Err(protect::NO_GPOS.into());
    }
    let mut seen = BTreeSet::new();
    let mut anchors = Vec::new();
    let mut protected = Vec::new();
    for sample in text.graphemes(true) {
        let Some((base, mark)) = label::placement::simple_pair(sample) else {
            continue;
        };
        if !seen.insert((base, mark)) {
            continue;
        }
        if let Some(a) = recipe
            .anchors
            .iter()
            .find(|a| a.base == base && a.mark == mark)
        {
            anchors.push(*a);
            continue;
        }
        let result = label::inspect(&bytes, sample, Default::default())?;
        if result.shaped_missing || !result.unrendered.is_empty() {
            return Err(format!("need two visible glyphs for {}", pair(base, mark)));
        }
        if !result.mark_review.is_empty() {
            let proposed = suggest(&face, base, mark)?;
            match protect::scope(&face, &[proposed]) {
                Ok(_) => anchors.push(proposed),
                Err(reason) => protected.push(reason),
            }
        }
    }
    let unchecked_marks = label::placement::unchecked(text);
    if anchors.is_empty() {
        if !protected.is_empty() {
            return Err(protected.join(". "));
        }
        if !unchecked_marks.is_empty() {
            return Err("unsupported mark sequence. Use one separate above or below mark per Latin, Greek or Cyrillic base".into());
        }
        return Err("no editable mark pairs. Supply a detached base and combining mark in Latin, Greek or Cyrillic".into());
    }
    verify(&face, &anchors, false)?;
    protect::scope(&face, &anchors)?;
    Ok(Proposal {
        before_sha256: digest(&data),
        anchors,
        unchecked_marks,
        protected,
    })
}

/// Resolve single, direct base and mark glyphs before writing GPOS. A
/// precomposed substitution, an alias or a spacing accent would make the
/// effect differ from the pair the creator saw.
fn verify(face: &rustybuzz::Face<'_>, entries: &[Anchor], placed: bool) -> Result<(), String> {
    let mut seen = BTreeSet::new();
    let mut aliases = BTreeMap::<GlyphId, Vec<char>>::new();
    for cp in codes(face)? {
        if let Some(c) = char::from_u32(cp)
            && let Some(id) = face.glyph_index(c)
        {
            aliases.entry(id).or_default().push(c);
        }
    }
    for a in entries {
        let target = pair(a.base, a.mark);
        let sample = format!("{}{}", a.base, a.mark);
        if label::placement::simple_pair(&sample).is_none() || !seen.insert((a.base, a.mark)) {
            return Err(format!(
                "expected a unique base and above or below mark for {target}"
            ));
        }
        let id = |c: char| -> Result<_, String> {
            let glyph = face
                .glyph_index(c)
                .ok_or_else(|| format!("missing glyph for {target}"))?;
            if aliases.get(&glyph).is_none_or(|v| v.len() != 1) {
                return Err(format!("shared glyph in {target}. Use a distinct mapping"));
            }
            crate::check_glyph(face, c, glyph)?;
            Ok(glyph)
        };
        let base_id = id(a.base)?;
        let mark_id = id(a.mark)?;
        let mut buffer = rustybuzz::UnicodeBuffer::new();
        buffer.push_str(&sample);
        let run = rustybuzz::shape(face, &[], buffer);
        let unsupported =
            || format!("expected separate direct glyphs and a zero-width mark for {target}");
        let [base, mark] = run.glyph_infos() else {
            return Err(unsupported());
        };
        let [b, m] = run.glyph_positions() else {
            return Err(unsupported());
        };
        if base.glyph_id != u32::from(base_id.0)
            || mark.glyph_id != u32::from(mark_id.0)
            || base.cluster != 0
            || mark.cluster != 0
            || b.x_advance <= 0
            || b.x_advance != i32::from(face.glyph_hor_advance(base_id).unwrap_or_default())
            || b.x_offset != 0
            || b.y_offset != 0
            || m.x_advance != 0
            || face.glyph_hor_advance(mark_id) != Some(0)
        {
            return Err(unsupported());
        }
        let dx = i32::from(a.at[0]) - i32::from(a.origin[0]);
        let dy = i32::from(a.at[1]) - i32::from(a.origin[1]);
        if placed && (m.x_offset != dx - b.x_advance || m.y_offset != dy) {
            return Err(format!(
                "mark feature did not position {target} at the requested anchors"
            ));
        }
        let base = face.glyph_bounding_box(base_id).ok_or_else(unsupported)?;
        let mark = face.glyph_bounding_box(mark_id).ok_or_else(unsupported)?;
        let above = canonical_combining_class(a.mark) == 230;
        let gap = if above {
            i32::from(mark.y_min) + dy - i32::from(base.y_max)
        } else {
            i32::from(base.y_min) - i32::from(mark.y_max) - dy
        };
        if i32::from(mark.x_min) + dx >= i32::from(base.x_max)
            || i32::from(mark.x_max) + dx <= i32::from(base.x_min)
            || !(0..=face.units_per_em()).contains(&gap)
        {
            return Err(format!(
                "review horizontal position and vertical clearance for {target}"
            ));
        }
    }
    Ok(())
}

pub(super) fn place(bytes: &[u8], entries: &[Anchor]) -> Result<Vec<u8>, String> {
    let face = rustybuzz::Face::from_slice(bytes, 0).ok_or("invalid base")?;
    verify(&face, entries, false)?;
    let plans = protect::scope(&face, entries)?;
    let mut data = serde_json::to_vec(&plans).unwrap();
    data.push(b'\n');
    data.extend_from_slice(bytes);
    let font = crate::python(include_str!("anchors.py"), &data)?;
    let output = rustybuzz::Face::from_slice(&font, 0).ok_or("invalid positioned font")?;
    verify(&output, entries, true)?;
    if crate::compare::fonts(bytes, &font)?.changes != Default::default() {
        return Err("unexpected outline or metric change after mark attachment".into());
    }
    Ok(font)
}

// Keep the hand-written addition list (including escapes, ordering and
// whitespace) intact. Unselected placements retain their exact JSON values.
fn replace(snapshot: &[u8], changes: &[Anchor]) -> Result<Vec<u8>, String> {
    use serde_json::value::RawValue;
    let recipe: Recipe = parse(snapshot, "additions.json")?;
    let mut updates = BTreeMap::new();
    for a in changes {
        if updates.insert((a.base, a.mark), *a).is_some() {
            return Err(format!("duplicate anchor for {}", pair(a.base, a.mark)));
        }
    }
    let object: BTreeMap<String, &RawValue> =
        serde_json::from_slice(snapshot).map_err(|_| "invalid additions.json")?;
    let mut edits = Vec::new();
    let nl = if snapshot.windows(2).any(|w| w == b"\r\n") {
        "\r\n"
    } else {
        "\n"
    };
    let (end, prefix, tail) = if let Some(current) = object.get("anchors") {
        let old: Vec<&RawValue> =
            serde_json::from_str(current.get()).map_err(|_| "invalid anchors")?;
        for (a, raw) in recipe.anchors.iter().zip(old) {
            if let Some(new) = updates.remove(&(a.base, a.mark))
                && new != *a
            {
                let i = raw.get().as_ptr() as usize - snapshot.as_ptr() as usize;
                edits.push((i, i + raw.get().len(), serde_json::to_string(&new).unwrap()));
            }
        }
        let end =
            current.get().as_ptr() as usize - snapshot.as_ptr() as usize + current.get().len() - 1;
        let comma = if recipe.anchors.is_empty() { "" } else { "," };
        (end, comma.to_string(), String::new())
    } else {
        let end = snapshot
            .iter()
            .rposition(|&b| b == b'}')
            .ok_or("invalid additions.json")?;
        (end, format!(",{nl}  \"anchors\": ["), format!("{nl}  ]"))
    };
    if !updates.is_empty() {
        let index = snapshot[..end]
            .iter()
            .rposition(|b| !b.is_ascii_whitespace())
            .unwrap()
            + 1;
        let rows = updates
            .values()
            .map(|a| serde_json::to_string(a).unwrap())
            .collect::<Vec<_>>()
            .join(&format!(",{nl}    "));
        edits.push((index, index, format!("{prefix}{nl}    {rows}{tail}")));
    }
    let mut bytes = snapshot.to_vec();
    for (start, end, value) in edits.into_iter().rev() {
        bytes.splice(start..end, value.bytes());
    }
    Ok(bytes)
}

pub(crate) fn prepare(
    dir: &Path,
    p: &crate::Project,
    snapshot: &[u8],
    patch: &[u8],
) -> Result<Preview, String> {
    let proposal: Proposal = parse(patch, "anchor proposal")?;
    if proposal.before_sha256 != digest(snapshot) {
        return Err("conflict: additions.json changed since anchor proposal".into());
    }
    if proposal.anchors.is_empty() {
        return Err("expected at least one mark attachment".into());
    }
    let source = replace(snapshot, &proposal.anchors)?;
    let bytes = read(dir, "base.ttf")?;
    let font = super::build(
        &bytes,
        &p.family,
        std::str::from_utf8(&source).map_err(|_| "invalid additions.json")?,
    )?;
    p.check(&font)?;
    let count = codes(&Face::parse(&font, 0).map_err(|_| "invalid positioned font")?)?.len();
    let edited: BTreeSet<_> = proposal.anchors.iter().map(|a| a.base).collect();
    Ok(Preview {
        source,
        font,
        file: format!("{}.ttf", p.family.replace(' ', "")),
        protected: count - edited.len(),
        pairs: Default::default(),
        edited,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    const ACUTE: Anchor = Anchor {
        base: 'е',
        mark: '\u{301}',
        at: [293, 450],
        origin: [165, 450],
    };

    #[test]
    fn require_direct_unshared_glyphs_and_reopen_for_placement() {
        let port = include_bytes!("../../../../arcade/port/PortPicnic.ttf");
        let face = rustybuzz::Face::from_slice(port, 0).unwrap();
        assert_eq!(suggest(&face, ACUTE.base, ACUTE.mark).unwrap(), ACUTE);
        verify(&face, &[ACUTE], false).unwrap();
        assert!(
            verify(&face, &[ACUTE], true)
                .unwrap_err()
                .contains("did not position")
        );
        // Latin e + acute composes, unlike its Cyrillic neighbor.
        for bad in [
            Anchor { base: 'e', ..ACUTE },
            Anchor { base: ' ', ..ACUTE },
            Anchor {
                mark: '\u{327}',
                ..ACUTE
            },
            Anchor {
                at: [293, 0],
                ..ACUTE
            },
            Anchor {
                at: [293, 25000],
                ..ACUTE
            },
            Anchor {
                at: [-900, 450],
                ..ACUTE
            },
        ] {
            assert!(verify(&face, &[bad], false).is_err(), "{bad:?}");
        }
    }

    #[test]
    fn attachment_edits_preserve_the_original_recipe_and_unrelated_rows() {
        let source =
            br#"{"source_sha256":"...", "additions":[ {"character":"\u041e", "copy":"O"} ],
  "anchors":[{"mark":"\u0301","base":"\u043e","at":[293, 450],"origin":[165,450]}]}"#;
        let first = replace(source, &[ACUTE]).unwrap();
        assert_eq!(first, replace(&first, &[ACUTE]).unwrap());
        let next = Anchor {
            at: [260, 470],
            ..ACUTE
        };
        let second = replace(&first, &[next]).unwrap();
        let old = std::str::from_utf8(source).unwrap();
        let revised = std::str::from_utf8(&second).unwrap();
        assert!(revised.starts_with(old.lines().next().unwrap()));
        assert!(
            revised.contains(
                r#"{"mark":"\u0301","base":"\u043e","at":[293, 450],"origin":[165,450]}"#
            )
        );
        let recipe: Recipe = parse(&second, "additions.json").unwrap();
        assert_eq!(recipe.anchors.len(), 2);
        assert_eq!(recipe.anchors[1], next);
        assert!(replace(&second, &[next, next]).is_err());
    }
}
