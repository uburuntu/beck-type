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
            if parts.len() == 1
                && let Some(extra) = part.strip_prefix(&key)
            {
                // Append to the original key without re-encoding even the
                // escaped spelling of a previously mapped scalar.
                out.push_str(letters);
                let literal = serde_json::to_string(extra).unwrap();
                out.push_str(&literal[1..literal.len() - 1]);
            } else {
                for c in part.chars() {
                    out.push_str(encoded.get(&c).ok_or("unexpected character in split")?);
                }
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

/// Use the last entry's indentation and colon spacing, including in a
/// compact one-line manifest. A blank project has no prior keys to copy.
pub(super) fn append<'a>(
    raw: &[u8],
    pages: impl Iterator<Item = (&'a str, &'a str)>,
) -> Result<Vec<u8>, String> {
    let text = std::str::from_utf8(raw).map_err(|_| "expected UTF-8 outline.json")?;
    let root = object(text)?;
    let drawings = root
        .get("drawings")
        .ok_or("missing drawings in outline.json")?;
    let mut values: Vec<_> = object(drawings.get())?.into_values().collect();
    values.sort_unstable_by_key(|v| start(text, v));
    let Some(last) = values.pop() else {
        let end = start(text, drawings) + 1;
        let nl = if text.contains("\r\n") { "\r\n" } else { "\n" };
        let mut out = text[..end].to_string();
        for (i, (group, file)) in pages.enumerate() {
            if i > 0 {
                out.push(',');
            }
            out.push_str(nl);
            out.push_str("    ");
            out.push_str(&serde_json::to_string(group).unwrap());
            out.push_str(": ");
            out.push_str(&serde_json::to_string(file).unwrap());
        }
        out.push_str(nl);
        out.push_str("  ");
        out.push_str(&text[end..]);
        return Ok(out.into_bytes());
    };
    let pos = start(text, last);
    let end = pos + last.get().len();
    let begin = values.last().map_or(start(text, drawings) + 1, |v| {
        start(text, v) + v.get().len()
    });
    let header = &text[begin..pos];
    let (prefix, rest) = header.split_once('"').ok_or("missing drawing name")?;
    let (_, colon) = rest.rsplit_once('"').ok_or("missing drawing name")?;
    let pad = prefix.rsplit(',').next().unwrap();
    let mut out = text[..end].to_string();
    for (group, file) in pages {
        out.push(',');
        out.push_str(pad);
        out.push_str(&serde_json::to_string(group).unwrap());
        out.push_str(colon);
        out.push_str(&serde_json::to_string(file).unwrap());
    }
    out.push_str(&text[end..]);
    Ok(out.into_bytes())
}

#[cfg(test)]
mod tests;

/// Change a single field without reserializing unrelated artwork or metrics.
pub(super) fn put(data: &[u8], key: &str, item: &impl serde::Serialize) -> Result<Vec<u8>, String> {
    let mut text = String::from_utf8(data.to_vec()).map_err(|_| "expected UTF-8 outline.json")?;
    let fields = object(&text)?;
    let value = serde_json::to_string(item).unwrap();
    if let Some(existing) = fields.get(key) {
        let index = start(&text, existing);
        text.replace_range(index..index + existing.get().len(), &value);
    } else {
        let newline = if text.contains("\r\n") {
            "\r\n"
        } else if text.contains('\n') {
            "\n"
        } else {
            ""
        };
        let at = fields
            .values()
            .map(|v| start(&text, v) + v.get().len())
            .max()
            .ok_or("empty outline.json")?;
        text.insert_str(at, &format!(",{newline}  \"{key}\": {value}"));
    }
    Ok(text.into_bytes())
}
