//! Only splice the selected records. Keep hand-written JSON, exact SVG
//! strings, order, whitespace and escapes everywhere else.
use serde_json::value::RawValue;
use std::collections::BTreeMap;

pub(super) fn replace<T: serde::Serialize + PartialEq, K: Ord>(
    snapshot: &[u8],
    field: &str,
    entries: &[T],
    changes: &[T],
    key: impl Fn(&T) -> K,
    duplicate: impl Fn(&T) -> String,
) -> Result<Vec<u8>, String> {
    let mut updates = BTreeMap::new();
    for change in changes {
        if updates.insert(key(change), change).is_some() {
            return Err(duplicate(change));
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
    let (end, prefix, tail) = if let Some(current) = object.get(field) {
        let old: Vec<&RawValue> =
            serde_json::from_str(current.get()).map_err(|_| "invalid recipe rows")?;
        for (a, raw) in entries.iter().zip(old) {
            if let Some(new) = updates.remove(&key(a))
                && new != a
            {
                let i = raw.get().as_ptr() as usize - snapshot.as_ptr() as usize;
                edits.push((i, i + raw.get().len(), serde_json::to_string(&new).unwrap()));
            }
        }
        let end =
            current.get().as_ptr() as usize - snapshot.as_ptr() as usize + current.get().len() - 1;
        let comma = if entries.is_empty() { "" } else { "," };
        (end, comma.to_string(), String::new())
    } else {
        let end = snapshot
            .iter()
            .rposition(|&b| b == b'}')
            .ok_or("invalid additions.json")?;
        (end, format!(",{nl}  \"{field}\": ["), format!("{nl}  ]"))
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
