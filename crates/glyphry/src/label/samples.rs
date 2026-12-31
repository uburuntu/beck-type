//! One JSON file can exercise both layout and ink checks.
use serde::{Deserialize, Serialize};

#[derive(Default, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Label {
    pub text: String,
    // Only present when an offline pair editor displays the original
    // spelling alongside its verified per-glyph representation.
    #[serde(skip_deserializing, skip_serializing_if = "Option::is_none")]
    pub typed: Option<String>,
    #[serde(default)]
    pub guard: bool,
    #[serde(default)]
    pub min_gap: u16,
    #[serde(default)]
    pub joins: Vec<String>,
}

#[derive(Deserialize)]
#[serde(untagged)]
enum Input {
    Text(String),
    Detail(Label),
}

pub(crate) fn read(bytes: &[u8]) -> Result<Vec<Label>, String> {
    let input: Vec<Input> = crate::parse(bytes, "sample labels")?;
    Ok(input
        .into_iter()
        .map(|s| match s {
            Input::Text(text) => Label {
                text,
                ..Default::default()
            },
            Input::Detail(label) => label,
        })
        .collect())
}

/// Extract the text of each sample for layout comparisons. Accept strings
/// and the richer spacing format in the same list. Only the clearance and
/// spacing tools evaluate join, minimum gap or protected score policies.
pub fn sample_texts(bytes: &[u8]) -> Result<Vec<String>, String> {
    Ok(read(bytes)?.into_iter().map(|sample| sample.text).collect())
}
