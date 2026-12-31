//! Preserve untouched JSON bytes, including character order and escapes.
use crate::grid::Art;
use serde::de::{Deserialize, Deserializer, Error, MapAccess, Visitor};
use serde_json::value::RawValue;
use std::{collections::BTreeMap, fmt, marker::PhantomData};

// serde's standard map accepts a repeated key and silently keeps the
// last drawing. Reject duplicates, including alternate JSON escapes.
pub(crate) struct Unique<K, V>(pub BTreeMap<K, V>);
struct Entries<K, V>(PhantomData<(K, V)>);
type Tiles<'a> = Unique<char, &'a RawValue>;

impl<'de, K: Ord + Deserialize<'de>, V: Deserialize<'de>> Visitor<'de> for Entries<K, V> {
    type Value = Unique<K, V>;
    fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str("an object with distinct keys")
    }
    fn visit_map<A: MapAccess<'de>>(self, mut items: A) -> Result<Self::Value, A::Error> {
        let mut tiles = BTreeMap::new();
        while let Some((c, value)) = items.next_entry()? {
            if tiles.insert(c, value).is_some() {
                return Err(A::Error::custom("duplicate key"));
            }
        }
        Ok(Unique(tiles))
    }
}
impl<'de, K: Ord + Deserialize<'de>, V: Deserialize<'de>> Deserialize<'de> for Unique<K, V> {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
        d.deserialize_map(Entries(PhantomData))
    }
}

pub struct Document<'a> {
    bytes: &'a [u8],
    tiles: Tiles<'a>,
    pub art: Art,
}

impl<'a> Document<'a> {
    pub fn load(bytes: &'a [u8]) -> Result<Self, String> {
        let tiles: Tiles = serde_json::from_slice(bytes).map_err(|e| {
            format!(
                "art.json requires unique single-character keys, check line {} column {}",
                e.line(),
                e.column()
            )
        })?;
        let mut art = Art::new();
        for (&c, value) in &tiles.0 {
            let drawing = serde_json::from_str(value.get())
                .map_err(|_| format!("expected rows or a single link for U+{:04X}", c as u32))?;
            art.insert(c, drawing);
        }
        Ok(Self { art, tiles, bytes })
    }
    /// Rewrite only changed values and insert new entries in Unicode order.
    /// Offsets are into the original snapshot, so edits cannot shift one another.
    pub fn replace(&self, edits: &Art) -> Vec<u8> {
        let mut spans = Vec::new();
        let mut additions = Vec::new();
        for (target, drawing) in edits {
            if self.art.get(target) == Some(drawing) {
                continue;
            }
            if let Some(raw) = self.tiles.0.get(target) {
                // RawValue borrows the exact value span from this input.
                let start = raw.get().as_ptr() as usize - self.bytes.as_ptr() as usize;
                let value = if raw.get().contains('\n') {
                    let nl = if raw.get().contains("\r\n") {
                        "\r\n  "
                    } else {
                        "\n  "
                    };
                    serde_json::to_string_pretty(drawing)
                        .unwrap()
                        .replace('\n', nl)
                } else {
                    serde_json::to_string(drawing).unwrap()
                };
                spans.push((start, start + raw.get().len(), value));
            } else {
                let key = serde_json::to_string(target).unwrap();
                let value = serde_json::to_string(drawing).unwrap();
                additions.push(format!("{key}: {value}"));
            }
        }
        if !additions.is_empty() {
            let end = self.bytes.iter().rposition(|&b| b == b'}').unwrap();
            let position = self.bytes[..end]
                .iter()
                .rposition(|b| !b.is_ascii_whitespace())
                .unwrap()
                + 1;
            let comma = if self.art.is_empty() { "" } else { "," };
            let nl = if self.bytes.contains(&b'\r') {
                "\r\n"
            } else {
                "\n"
            };
            let entries = additions.join(&format!(",{nl}  "));
            let suffix = if position == end { nl } else { "" };
            spans.push((
                position,
                position,
                format!("{comma}{nl}  {entries}{suffix}"),
            ));
        }
        spans.sort_unstable_by_key(|(start, _, _)| *start);
        let mut output = Vec::with_capacity(self.bytes.len());
        let mut cursor = 0;
        for (start, end, value) in spans {
            output.extend_from_slice(&self.bytes[cursor..start]);
            output.extend_from_slice(value.as_bytes());
            cursor = end;
        }
        output.extend_from_slice(&self.bytes[cursor..]);
        output
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::grid::Drawing;
    #[test]
    fn edits_only_one_value() {
        let raw = br#"{ "A" : "B", "\u0042":["..."], "!" : "B" }"#;
        let doc = Document::load(raw).unwrap();
        let out = doc.replace(&Art::from([('B', Drawing::Link('C'))]));
        assert_eq!(out, br#"{ "A" : "B", "\u0042":"C", "!" : "B" }"#);
        let added = doc.replace(&Art::from([('"', Drawing::Link('A'))]));
        assert_eq!(
            Document::load(&added).unwrap().art[&'"'],
            Drawing::Link('A')
        );
        assert!(Document::load(br#"{"A":"B","\u0041":"C"}"#).is_err());
    }
}
