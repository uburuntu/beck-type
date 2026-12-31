//! Edit only the kerning values. Artists often group and align pairs by
//! eye, and may use JSON escapes to distinguish similar-looking letters.
use super::Change;
use crate::document::Unique;
use serde_json::value::RawValue;
use std::collections::BTreeMap;

fn object(text: &str) -> Result<BTreeMap<String, &RawValue>, String> {
    let Unique(fields) =
        serde_json::from_str(text).map_err(|_| "expected unique keys in outline.json")?;
    Ok(fields)
}

fn newline(text: &str) -> &'static str {
    if text.contains("\r\n") { "\r\n" } else { "\n" }
}

// Both values borrow from the same input through serde_json.
fn start(text: &str, raw: &RawValue) -> usize {
    raw.get().as_ptr() as usize - text.as_ptr() as usize
}

fn rewrite(raw: &str, edits: &BTreeMap<String, Change>, nl: &str) -> Result<String, String> {
    let pairs = object(raw)?;
    let mut ordered: Vec<_> = pairs.iter().collect();
    ordered.sort_unstable_by_key(|(_, value)| start(raw, value));

    // The key may contain a comma, a quote or an escape. Each value
    // borrows just its numeric span. Start the delimiter search after
    // that span, stopping before the next value.
    let mut cursor = 1;
    let mut kept = Vec::new();
    let mut entries = ordered.into_iter().peekable();
    while let Some((pair, value)) = entries.next() {
        let pos = start(raw, value);
        let end = pos + value.get().len();
        let delimiter = if let Some((_, next)) = entries.peek() {
            Some(
                end + raw[end..start(raw, next)]
                    .find(',')
                    .ok_or("missing pair separator")?,
            )
        } else {
            None
        };
        let limit = delimiter.unwrap_or(end);
        match edits.get(pair) {
            Some(Change {
                after: Some(delta), ..
            }) => kept.push(format!("{}{delta}{}", &raw[cursor..pos], &raw[end..limit])),
            Some(Change { after: None, .. }) => {}
            None => kept.push(raw[cursor..limit].to_string()),
        }
        cursor = delimiter.map_or(end, |i| i + 1);
    }
    let multiline = raw.contains('\n') || pairs.is_empty();
    let pad = if multiline {
        format!("{nl}    ")
    } else {
        " ".into()
    };
    for (pair, edit) in edits {
        if !pairs.contains_key(pair)
            && let Some(value) = edit.after
        {
            let key = serde_json::to_string(pair).unwrap();
            kept.push(format!("{pad}{key}: {value}"));
        }
    }
    let tail = if pairs.is_empty() && !raw.contains('\n') {
        format!("{nl}  }}")
    } else {
        raw[cursor..].to_string()
    };
    Ok(format!("{{{}{tail}", kept.join(",")))
}

pub(super) fn replace(
    snapshot: &[u8],
    edits: &BTreeMap<String, Change>,
) -> Result<Vec<u8>, String> {
    let text = std::str::from_utf8(snapshot).map_err(|_| "expected UTF-8 in outline.json")?;
    let fields = object(text)?;
    let nl = newline(text);
    let existing = fields.get("kern");
    let raw = existing
        .map(|r| r.get())
        .filter(|&v| v != "null")
        .unwrap_or("{}");
    let value = rewrite(raw, edits, nl)?;
    let revised = if let Some(prior) = existing {
        let i = start(text, prior);
        let j = i + prior.get().len();
        format!("{}{}{}", &text[..i], value, &text[j..])
    } else {
        // A valid outline manifest always has at least a drawings object.
        let end = fields
            .values()
            .map(|r| start(text, r) + r.get().len())
            .max()
            .ok_or("empty outline.json")?;
        format!("{},{nl}  \"kern\": {}{}", &text[..end], value, &text[end..])
    };
    Ok(revised.into_bytes())
}
