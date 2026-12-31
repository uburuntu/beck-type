//! Preserve the spelling of both the detached and remaining keys.
use crate::document::Unique;
use serde_json::value::RawValue;
use std::collections::BTreeMap;

pub(super) fn object(text: &str) -> Result<BTreeMap<String, &RawValue>, String> {
    let Unique(fields) =
        serde_json::from_str(text).map_err(|_| "expected unique keys in outline.json")?;
    Ok(fields)
}

// Both values borrow from the same input through serde_json.
pub(super) fn start(text: &str, raw: &RawValue) -> usize {
    raw.get().as_ptr() as usize - text.as_ptr() as usize
}

// A validated group has distinct characters. Keep each one's original JSON
// spelling, including a possible pair of UTF-16 escapes for a single scalar.
fn spellings<'a>(group: &str, mut raw: &'a str) -> BTreeMap<char, &'a str> {
    let mut result = BTreeMap::new();
    for c in group.chars() {
        let len = if raw.starts_with("\\u") {
            6 * c.len_utf16()
        } else if raw.starts_with('\\') {
            2
        } else {
            c.len_utf8()
        };
        result.insert(c, &raw[..len]);
        raw = &raw[len..];
    }
    result
}

pub(super) fn split(
    raw: &[u8],
    groups: &BTreeMap<String, Vec<(String, String)>>,
) -> Result<Vec<u8>, String> {
    let text = std::str::from_utf8(raw).map_err(|_| "expected UTF-8 in outline.json")?;
    let fields = object(text)?;
    let drawings = fields
        .get("drawings")
        .ok_or("missing drawings in outline.json")?;
    let mut entries: Vec<_> = object(drawings.get())?.into_iter().collect();
    entries.sort_unstable_by_key(|(_, value)| start(text, value));

    let mut cursor = start(text, drawings) + 1;
    let mut out = text[..cursor].to_string();
    for (key, value) in entries {
        let pos = start(text, value);
        let header = &text[cursor..pos];
        cursor = pos + value.get().len();
        let Some(parts) = groups.get(&key) else {
            out.push_str(header);
            out.push_str(value.get());
            continue;
        };
        // Between two borrowed values, the first and last quotes delimit
        // the whole key, even if it contains escaped quotes or commas.
        let (prefix, rest) = header.split_once('"').ok_or("missing drawing key")?;
        let (letters, colon) = rest.rsplit_once('"').ok_or("missing drawing key")?;
        let encoded = spellings(&key, letters);
        let donor: String =
            serde_json::from_str(value.get()).map_err(|_| "invalid SVG filename")?;
        let pad = prefix.rsplit(',').next().unwrap();
        out.push_str(prefix);
        for (i, (part, file)) in parts.iter().enumerate() {
            if i != 0 {
                out.push(',');
                out.push_str(pad);
            }
            out.push('"');
            for c in part.chars() {
                out.push_str(encoded.get(&c).ok_or("unexpected character in split")?);
            }
            out.push('"');
            out.push_str(colon);
            if *file == donor {
                out.push_str(value.get());
            } else {
                out.push_str(&serde_json::to_string(file).unwrap());
            }
        }
    }
    out.push_str(&text[cursor..]);
    Ok(out.into_bytes())
}

#[cfg(test)]
mod tests;
