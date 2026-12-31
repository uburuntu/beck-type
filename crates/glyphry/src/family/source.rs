//! Each cut has its own artwork. Style-specific settings stay with the
//! original JSON even when the creator accepts a mixed proposal.
use super::{Metadata, Style, edit::Adjustments};
use crate::{
    Document,
    document::Unique,
    grid::{self, Art, Spacing},
};
use serde::Deserialize;
use serde_json::value::RawValue;
use std::collections::BTreeMap;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Settings<'a> {
    #[serde(borrow)]
    art: &'a RawValue,
    slope: Option<[i16; 2]>,
    match_advances: Option<Style>,
    // Optional per-character [advance, horizontal shift] in cells.
    spacing: Option<Unique<char, [i16; 2]>>,
}

pub(super) struct Cut<'a> {
    pub document: Document<'a>,
    pub metadata: Metadata,
    pub spacing: BTreeMap<char, Spacing>,
    pub explicit: BTreeMap<char, [i16; 2]>,
    pub match_advances: Option<Style>,
    raw: &'a RawValue,
    art: &'a RawValue,
}
pub(super) type Family<'a> = BTreeMap<Style, Cut<'a>>;

pub(super) fn repertoire<T>(styles: &BTreeMap<Style, T>) -> Result<(), String> {
    if !styles.contains_key(&Style::Regular) || styles.len() < 2 {
        return Err("include Regular and at least one other style".into());
    }
    Ok(())
}

fn settings(style: Style, raw: &RawValue) -> Result<Cut<'_>, String> {
    let config: Settings = serde_json::from_str(raw.get())
        .map_err(|_| "check art, slope, match_advances and spacing in family.json")?;
    let art = config.art.get().as_bytes();
    let document = Document::load(art)?;
    let metadata = style.metadata(config.slope)?;
    let mut spacing = BTreeMap::new();
    for &c in document.art.keys() {
        let rows = grid::resolve(&document.art, c)?;
        grid::validate(c, rows)?;
        spacing.insert(
            c,
            Spacing {
                advance: rows[0].len() as u16 + 1,
                shift: 0,
            },
        );
    }
    let explicit = config.spacing.map(|values| values.0).unwrap_or_default();
    for (&c, &[advance, shift]) in &explicit {
        let m = spacing
            .get_mut(&c)
            .ok_or_else(|| format!("spacing for missing U+{:04X}", c as u32))?;
        if !(1..=65).contains(&advance) || !(-64..=64).contains(&shift) {
            return Err(format!(
                "check spacing [advance, shift] for U+{:04X}",
                c as u32
            ));
        }
        if config.match_advances.is_some() {
            return Err("choose matched advances or explicit spacing".into());
        }
        *m = Spacing {
            advance: advance as u16,
            shift,
        };
    }
    Ok(Cut {
        document,
        metadata,
        spacing,
        explicit,
        match_advances: config.match_advances,
        raw,
        art: config.art,
    })
}

pub(super) fn load(source: &[u8]) -> Result<Family<'_>, String> {
    let Unique(raw): Unique<Style, &RawValue> = serde_json::from_slice(source)
        .map_err(|_| "family.json needs unique Regular, Bold, Italic or BoldItalic entries")?;
    repertoire(&raw)?;
    let mut family = Family::new();
    for (style, bytes) in raw {
        let cut = settings(style, bytes).map_err(|e| format!("{}: {e}", style.label()))?;
        family.insert(style, cut);
    }
    let regular = &family[&Style::Regular].document.art;
    let mut widths = Vec::new();
    for (&style, cut) in &family {
        let other = &cut.document.art;
        if let Some(c) = regular
            .keys()
            .chain(other.keys())
            .find(|c| regular.contains_key(c) != other.contains_key(c))
        {
            return Err(format!(
                "Regular and {} need matching coverage at U+{:04X}",
                style.label(),
                *c as u32
            ));
        }
        if let Some(donor) = cut.match_advances {
            let _ = family
                .get(&donor)
                .filter(|origin| origin.match_advances.is_none())
                .ok_or("match_advances needs an independent style in the family")?;
            widths.push((style, donor));
        }
    }
    for (style, donor) in widths {
        let values: Vec<_> = family[&donor].spacing.values().map(|m| m.advance).collect();
        for (m, width) in family
            .get_mut(&style)
            .unwrap()
            .spacing
            .values_mut()
            .zip(values)
        {
            m.advance = width;
        }
    }
    for (&style, cut) in &family {
        check_ink(cut).map_err(|e| format!("{}: {e}", style.label()))?;
    }
    Ok(family)
}

// Compare the outside ink at each row across every possible neighboring
// pair. Axis-aligned bounds alone would reject closely fitted italics.
fn check_ink(cut: &Cut<'_>) -> Result<(), String> {
    let mut edges = [(i16::MIN, ' ', i16::MAX, ' '); 16];
    for (&c, metric) in &cut.spacing {
        let rows = grid::resolve(&cut.document.art, c)?;
        for (edge, row) in edges.iter_mut().zip(rows) {
            let Some(first) = row.find('#') else { continue };
            let left = first as i16 + metric.shift;
            let right = row.rfind('#').unwrap() as i16 + metric.shift - metric.advance as i16;
            if right > edge.0 {
                edge.0 = right;
                edge.1 = c;
            }
            if left < edge.2 {
                edge.2 = left;
                edge.3 = c;
            }
        }
    }
    for (row, (right, a, left, b)) in edges.into_iter().enumerate() {
        if right >= left {
            return Err(format!(
                "spacing crosses ink for U+{:04X} followed by U+{:04X} in row {}",
                a as u32,
                b as u32,
                row + 1
            ));
        }
    }
    Ok(())
}

fn offset(source: &[u8], value: &RawValue) -> usize {
    value.get().as_ptr() as usize - source.as_ptr() as usize
}

// Use the object's first indentation for inserted members, including CRLF.
fn indent(object: &[u8]) -> &[u8] {
    let rest = &object[1..];
    &rest[..rest.iter().position(|b| !b.is_ascii_whitespace()).unwrap()]
}

// RawValue spans delimit complete entries even for escaped keys such as
// "\u002c". Keep each untouched value together with its original key.
fn adjust(raw: Option<&RawValue>, mut edits: Adjustments) -> Result<Vec<u8>, String> {
    let before = raw
        .map(RawValue::get)
        .filter(|s| *s != "null")
        .unwrap_or("{}")
        .as_bytes();
    let Unique(values): Unique<char, &RawValue> =
        serde_json::from_slice(before).map_err(|_| "invalid spacing in family.json")?;
    let mut entries = values.into_iter().collect::<Vec<_>>();
    entries.sort_unstable_by_key(|(_, v)| offset(before, v));
    let mut result = vec![b'{'];
    let mut cursor = 1;
    for (key, value) in entries {
        let start = offset(before, value);
        let mut prefix = &before[cursor..start];
        let prior = cursor;
        cursor = start + value.get().len();
        let change = match edits.remove(&key) {
            Some(None) => continue,
            change => change.flatten(),
        };
        if prior > 1 && result.len() == 1 {
            // The preceding entries were removed, so omit the first comma.
            prefix = &prefix[prefix.iter().position(|b| *b == b',').unwrap() + 1..];
        }
        result.extend_from_slice(prefix);
        if let Some(pair) = change {
            serde_json::to_writer(&mut result, &pair).unwrap();
        } else {
            result.extend_from_slice(value.get().as_bytes());
        }
    }
    for (key, pair) in edits {
        let Some(pair) = pair else {
            return Err(format!(
                "no spacing override to reset for U+{:04X}",
                key as u32
            ));
        };
        if result.len() > 1 {
            result.push(b',');
        }
        result.extend_from_slice(indent(before));
        serde_json::to_writer(&mut result, &key).unwrap();
        result.extend_from_slice(b": ");
        serde_json::to_writer(&mut result, &pair).unwrap();
    }
    result.extend_from_slice(&before[cursor..]);
    Ok(result)
}

/// Splice the art and spacing objects into the same snapshot. Validate
/// their combined result so a new drawing can start with custom spacing.
pub(super) fn replace(
    source: &[u8],
    cuts: &Family<'_>,
    changes: BTreeMap<Style, Art>,
    spacing: &BTreeMap<Style, Adjustments>,
) -> Result<Vec<u8>, String> {
    let mut replacements = Vec::new();
    for (style, changes) in changes {
        let cut = &cuts[&style];
        replacements.push((
            offset(source, cut.art),
            cut.art.get().len(),
            cut.document.replace(&changes),
        ));
    }
    for (style, edits) in spacing {
        let cut = cuts.get(style).ok_or("unknown style in proposal")?;
        let mut edits = edits.clone();
        edits.retain(|c, pair| pair.is_none() || pair.as_ref() != cut.explicit.get(c));
        if edits.is_empty() {
            continue;
        }
        let Unique(fields): Unique<String, &RawValue> = serde_json::from_str(cut.raw.get())
            .map_err(|_| "expected a style object in family.json")?;
        let raw = fields.get("spacing").copied();
        let updated = adjust(raw, edits).map_err(|e| format!("{}: {e}", style.label()))?;
        if let Some(raw) = raw {
            replacements.push((offset(source, raw), raw.get().len(), updated));
        } else {
            let mut field = vec![b','];
            field.extend_from_slice(indent(cut.raw.get().as_bytes()));
            field.extend_from_slice(br#""spacing": "#);
            field.extend_from_slice(&updated);
            replacements.push((offset(source, cut.art) + cut.art.get().len(), 0, field));
        }
    }
    replacements.sort_unstable_by_key(|item| item.0);
    let mut result = source.to_vec();
    for (start, size, bytes) in replacements.into_iter().rev() {
        result.splice(start..start + size, bytes);
    }
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn reset_insert_and_change_preserve_spacing_neighbors() {
        let input = r#"{ "A":[4,0], "\u002c" : [ 7 , -1 ], "B":[5,1], "Z" : [4,1], "€":[6,0] }"#;
        let raw: &RawValue = serde_json::from_str(input).unwrap();
        let edits = Adjustments::from([
            ('A', None),
            ('B', None),
            ('€', None),
            ('Z', Some([3, 0])),
            ('"', Some([2, 0])),
        ]);
        let out = adjust(Some(raw), edits).unwrap();
        assert_eq!(
            out,
            br#"{ "\u002c" : [ 7 , -1 ], "Z" : [3,0], "\"": [2,0] }"#
        );
        let raw: &RawValue = serde_json::from_slice(&out).unwrap();
        let all = Adjustments::from([(',', None), ('Z', None), ('"', None)]);
        assert_eq!(adjust(Some(raw), all).unwrap(), b"{ }");
    }

    fn cut() -> serde_json::Value {
        json!({"Regular":{"art":{"A":vec!["##";16]}},
        "Italic":{"art":{"A":vec![".##";16]},"slope":[1,4],"match_advances":"Regular"}})
    }
    #[test]
    fn equal_advance_and_true_overhang() {
        let mut family = cut();
        family["Italic"]["art"]["A"][0] = json!("..#");
        family["Italic"]["art"]["A"][15] = json!("#..");
        let s = family.to_string();
        let loaded = load(s.as_bytes()).unwrap();
        assert_eq!(loaded[&Style::Italic].spacing[&'A'].advance, 3);
        let mut new = cut();
        new["Regular"]["spacing"] = json!({"A":[1,0]});
        assert!(
            load(new.to_string().as_bytes())
                .err()
                .unwrap()
                .contains("crosses ink")
        );
        let mut other = cut();
        other["Italic"]["spacing"] = json!({"A":[4,-1]});
        assert!(load(other.to_string().as_bytes()).is_err());
        other["Italic"]
            .as_object_mut()
            .unwrap()
            .remove("match_advances");
        let s = other.to_string();
        assert_eq!(
            load(s.as_bytes()).unwrap()[&Style::Italic].spacing[&'A'].shift,
            -1
        );
    }

    #[test]
    fn refuse_ambiguous_ownership_and_missing_cuts() {
        for key in ["Bold", "Italic"] {
            let mut data = cut();
            data["Italic"]["match_advances"] = json!(key);
            assert!(load(data.to_string().as_bytes()).is_err());
        }
        let mut data = cut();
        data["Italic"]["art"]["B"] = json!("A");
        assert!(
            load(data.to_string().as_bytes())
                .err()
                .unwrap()
                .contains("coverage")
        );
        let raw = cut().to_string();
        for (key, prefix) in [("Regular", "{}"), ("art", "{}"), ("A", "[]")] {
            let pattern = format!("\"{key}\":");
            let repeated = raw.replacen(&pattern, &format!("{pattern}{prefix},{pattern}"), 1);
            assert!(load(repeated.as_bytes()).is_err());
        }
    }
}
