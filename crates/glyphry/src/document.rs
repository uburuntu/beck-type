//! Preserve untouched JSON bytes, including character order and escapes.
use crate::grid::{Art, Drawing};
use serde::de::{Deserialize, Deserializer, Error, MapAccess, Visitor};
use serde_json::value::RawValue;
use std::{collections::BTreeMap, fmt};

struct Tiles<'a>(BTreeMap<char, &'a RawValue>);
struct ReadTiles;

impl<'de> Visitor<'de> for ReadTiles {
    type Value = Tiles<'de>;
    fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str("a character map")
    }
    fn visit_map<A: MapAccess<'de>>(self, mut items: A) -> Result<Self::Value, A::Error> {
        let mut tiles = BTreeMap::new();
        while let Some((c, value)) = items.next_entry()? {
            if tiles.insert(c, value).is_some() {
                return Err(A::Error::custom("duplicate tile"));
            }
        }
        Ok(Tiles(tiles))
    }
}
impl<'de> Deserialize<'de> for Tiles<'de> {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
        d.deserialize_map(ReadTiles)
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
    pub fn replace(&self, target: char, drawing: &Drawing) -> Vec<u8> {
        let mut output = self.bytes.to_vec();
        if let Some(raw) = self.tiles.0.get(&target) {
            // RawValue borrows the exact value span from this input.
            let start = raw.get().as_ptr() as usize - self.bytes.as_ptr() as usize;
            let value = if raw.get().contains('\n') {
                serde_json::to_string_pretty(drawing)
                    .unwrap()
                    .replace('\n', "\n  ")
            } else {
                serde_json::to_string(drawing).unwrap()
            };
            output.splice(start..start + raw.get().len(), value.bytes());
        } else {
            let end = self.bytes.iter().rposition(|&b| b == b'}').unwrap();
            let sep = if self.art.is_empty() { "" } else { "," };
            let key = serde_json::to_string(&target).unwrap();
            let value = serde_json::to_string(drawing).unwrap();
            output.splice(end..end, format!("{sep}\n  {key}: {value}\n").bytes());
        }
        output
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn edits_only_one_value() {
        let raw = br#"{ "A" : "B", "\u0042":["..."], "!" : "B" }"#;
        let doc = Document::load(raw).unwrap();
        let out = doc.replace('B', &Drawing::Link('C'));
        assert_eq!(out, br#"{ "A" : "B", "\u0042":"C", "!" : "B" }"#);
        let added = doc.replace('"', &Drawing::Link('A'));
        assert_eq!(
            Document::load(&added).unwrap().art[&'"'],
            Drawing::Link('A')
        );
        assert!(Document::load(br#"{"A":"B","\u0041":"C"}"#).is_err());
    }
}
