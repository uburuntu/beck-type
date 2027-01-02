//! Resolve explicit OpenType choices before either shaping or drawing.
//! Keep the requested design-space values separate from normalized coordinates.
use super::Options;
use rustybuzz::{Face, Feature};
use serde::Serialize;
use std::collections::{BTreeMap, BTreeSet};
use ttf_parser::Tag;

/// Range and selected design coordinate of a variable font axis.
#[derive(Debug, Clone, Serialize)]
pub struct Axis {
    pub min: f32,
    pub default: f32,
    pub max: f32,
    pub value: f32,
    pub hidden: bool,
    /// Signed F2DOT14 coordinate after the font's avar mapping.
    pub normalized: i16,
}

/// Validate a full OpenType tag before conversion. The lossy constructor
/// would silently pad a short name or truncate an invalid longer one.
pub(crate) fn tag(name: &str) -> Result<Tag, String> {
    let raw: &[u8; 4] = name
        .as_bytes()
        .try_into()
        .map_err(|_| "expected a four-byte OpenType tag")?;
    if !raw.iter().all(|b| (0x20..=0x7e).contains(b)) || raw[0] == b' ' {
        return Err("expected a printable four-byte OpenType tag".into());
    }
    Ok(Tag::from_bytes(raw))
}

pub(crate) fn feature_tags(face: &ttf_parser::Face<'_>) -> BTreeSet<String> {
    [face.tables().gsub, face.tables().gpos]
        .into_iter()
        .flatten()
        .flat_map(|t| t.features)
        .map(|feature| feature.tag.to_string())
        .collect()
}

// fvar 1.0 places HIDDEN_AXIS at bit 0. ttf-parser 0.25.1 reads
// bit 3 instead. Read only this flag from the original axis record.
pub(crate) fn hidden(face: &ttf_parser::Face<'_>, index: usize) -> Result<bool, String> {
    let invalid = "invalid fvar axis record";
    let data = face
        .raw_face()
        .table(Tag::from_bytes(b"fvar"))
        .ok_or(invalid)?;
    let word = |at: usize| {
        data.get(at..at + 2)
            .map(|v| u16::from_be_bytes([v[0], v[1]]))
            .ok_or(invalid)
    };
    let offset = usize::from(word(4)?);
    if word(10)? != 20 || index >= usize::from(face.variation_axes().len()) {
        return Err(invalid.into());
    }
    Ok(word(offset + 20 * index + 16)? & 1 != 0)
}

pub(crate) struct Resolved {
    pub axes: BTreeMap<String, Axis>,
    pub available_features: BTreeSet<String>,
    pub features: BTreeMap<String, u32>,
    pub switches: Vec<Feature>,
}

pub(crate) fn resolve(face: &mut Face<'_>, options: &Options<'_>) -> Result<Resolved, String> {
    let mut requested = BTreeMap::new();
    for &(name, value) in &options.axes {
        let key = tag(name)?;
        if requested.insert(key, value).is_some() {
            return Err("duplicate axis setting".into());
        }
    }
    let mut axes = BTreeMap::new();
    let mut coordinates = Vec::new();
    for (index, axis) in face.variation_axes().into_iter().enumerate() {
        let key = axis.tag.to_string();
        let min = axis.min_value;
        let max = axis.max_value;
        let default = axis.def_value;
        if !(min..=max).contains(&default) || axes.contains_key(&key) {
            return Err("invalid or duplicate variation axis in font".into());
        }
        let value = requested.remove(&axis.tag).unwrap_or(default);
        let normalized = super::variation::normalized(face, axis, index, value)?;
        coordinates.push(normalized);
        axes.insert(
            key,
            Axis {
                min,
                max,
                default,
                value,
                hidden: hidden(face, index)?,
                normalized,
            },
        );
    }
    if !requested.is_empty() {
        return Err("axis unavailable in this font. Inspect without overrides to see axes".into());
    }
    super::variation::apply(face, &coordinates)?;
    let available_features = feature_tags(face);
    let mut features = BTreeMap::new();
    let mut switches = Vec::new();
    for &(name, value) in &options.features {
        let key = tag(name)?;
        if value > 255 {
            return Err("expected a feature value from 0 to 255".into());
        }
        if !available_features.contains(name) {
            return Err("feature unavailable in this font. Inspect without overrides to see available_features".into());
        }
        if features.insert(name.to_string(), value).is_some() {
            return Err("duplicate feature setting".into());
        }
        switches.push(Feature::new(key, value, ..));
    }
    Ok(Resolved {
        axes,
        available_features,
        features,
        switches,
    })
}
