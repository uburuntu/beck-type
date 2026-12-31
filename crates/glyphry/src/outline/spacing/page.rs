//! Make a standalone review of a freshly compiled outline project. The
//! browser moves direct glyphs by eye. Only the SDK installs spacing.
use super::{Source, compile, current, prepare};
use crate::{label, project};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};
use unicode_properties::{GeneralCategory as Cat, UnicodeGeneralCategory};
use unicode_script::{Script, UnicodeScript};

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Label {
    text: String,
    #[serde(default)]
    guard: bool,
}

#[derive(Deserialize)]
#[serde(untagged)]
enum Input {
    Text(String),
    Detail(Label),
}

fn script(c: char) -> Option<&'static str> {
    use unicode_bidi::BidiClass as Class;
    if matches!(
        c.general_category(),
        Cat::NonspacingMark | Cat::SpacingMark | Cat::EnclosingMark | Cat::Format
    ) || !matches!(
        unicode_bidi::bidi_class(c),
        Class::L | Class::EN | Class::ES | Class::ET | Class::CS | Class::WS | Class::ON
    ) {
        return None;
    }
    match c.script() {
        Script::Latin => Some("Latin"),
        Script::Cyrillic => Some("Cyrillic"),
        Script::Greek => Some("Greek"),
        Script::Common => Some("Symbols"),
        _ => None,
    }
}

type Widths = BTreeMap<char, u16>;

fn labels(
    samples: Option<&[u8]>,
    advance: &Widths,
    tabular: &str,
    scores: &str,
    pairs: &BTreeMap<String, i16>,
) -> Result<Vec<Label>, String> {
    if let Some(bytes) = samples {
        let input: Vec<Input> = crate::parse(bytes, "spacing labels")?;
        if !(1..=64).contains(&input.len()) {
            return Err("expected 1 to 64 labels".into());
        }
        return Ok(input
            .into_iter()
            .map(|s| match s {
                Input::Text(text) => Label { text, guard: false },
                Input::Detail(label) => label,
            })
            .collect());
    }
    let mut result = vec![];
    for text in [
        "START",
        "СТАРТ",
        "PLAY AGAIN?",
        "КАРТА 04",
        "УДАР",
        "AVATAR",
        "ТОП",
        "TA",
        "AV",
        "AT",
        "VA",
    ] {
        if text.chars().all(|c| advance.contains_key(&c)) {
            result.push(Label {
                text: text.into(),
                guard: false,
            });
            if result.len() == 5 {
                break;
            }
        }
    }
    // A project may start with just two drawings. Offer a real pair (or
    // the same drawing repeated) even when no example word is possible.
    if result.is_empty() {
        for pair in pairs
            .keys()
            .filter(|s| s.chars().all(|c| advance.contains_key(&c)))
            .take(4)
        {
            if pair
                .chars()
                .filter_map(script)
                .filter(|&s| s != "Symbols")
                .collect::<BTreeSet<_>>()
                .len()
                < 2
            {
                result.push(Label {
                    text: pair.repeat(2),
                    guard: false,
                });
            }
        }
    }
    if result.is_empty() {
        let c = advance
            .keys()
            .copied()
            .find(|&c| c != ' ' && !tabular.contains(c))
            .ok_or("no editable characters for the spacing page")?;
        result.push(Label {
            text: c.to_string().repeat(3),
            guard: false,
        });
    }
    for text in ["СЧЁТ 012:38", "TIME 08:30"] {
        if text.chars().all(|c| advance.contains_key(&c)) {
            result.push(Label {
                text: text.into(),
                guard: true,
            });
        }
    }
    if !scores.is_empty() && !result.iter().any(|l| l.guard) {
        result.push(Label {
            text: scores.chars().take(10).collect(),
            guard: true,
        });
    }
    Ok(result)
}

// The per-letter controls can only represent directly mapped horizontal
// runs. Check the actual shaper at each position before handing off.
fn check(
    instance: &label::Instance<'_, '_>,
    item: &Label,
    advance: &Widths,
    scores: &str,
    pairs: &BTreeMap<String, i16>,
) -> Result<(), String> {
    let text = &item.text;
    if text.trim().is_empty() || text.chars().count() > 32 {
        return Err("use 1 to 32 characters on one line".into());
    }
    if item.guard && !text.chars().any(|c| scores.contains(c)) {
        return Err("a protected score needs at least one digit or tabular character".into());
    }
    let mut scripts = BTreeSet::new();
    for c in text.chars() {
        if !advance.contains_key(&c) {
            return Err(format!(
                "missing or unsupported U+{:04X}. Use precomposed Latin, Greek or Cyrillic characters",
                c as u32
            ));
        }
        if let Some(s) = script(c)
            && s != "Symbols"
        {
            scripts.insert(s);
        }
    }
    if scripts.len() > 1 {
        return Err("review different scripts in separate labels".into());
    }
    let report = instance.shape(text)?;
    let mut pen = 0;
    let mut previous = None;
    let mut matches = !report.shaped_missing
        && report.unrendered.is_empty()
        && report.glyphs.len() == text.chars().count();
    for ((start, c), g) in text.char_indices().zip(report.glyphs) {
        if let Some(left) = previous {
            pen += i64::from(*pairs.get(&format!("{left}{c}")).unwrap_or(&0));
        }
        matches &= g.byte == start
            && g.byte_end == start + c.len_utf8()
            && g.x == pen
            && g.x_offset == 0
            && g.y_offset == 0;
        pen += i64::from(advance[&c]);
        previous = Some(c);
    }
    if !matches {
        return Err(
            "label needs shaping beyond simple pair adjustments. Inspect it with proof".into(),
        );
    }
    Ok(())
}

/// Render a private, self-contained spacing review with the actual TTF.
/// Supply a JSON array of strings, or use objects such as
/// `{"text":"TIME 08:30","guard":true}` for fixed score positions.
/// The HTML includes these labels. The downloaded patch does not.
pub fn page(dir: &Path, samples: Option<&[u8]>) -> Result<String, String> {
    snapshot(dir, samples, None)
}

/// Reopen the changed pairs from a saved proposal. The page compares
/// them with the unchanged source. Supply the labels separately.
pub fn review(dir: &Path, samples: Option<&[u8]>, patch: &[u8]) -> Result<String, String> {
    snapshot(dir, samples, Some(patch))
}

fn snapshot(dir: &Path, samples: Option<&[u8]>, patch: Option<&[u8]>) -> Result<String, String> {
    let p = project(dir)?;
    let mut source = Source::load(dir, &p)?;
    let bytes = compile(&p, &source)?;
    source.confirm(dir, &p)?;
    let mut face = rustybuzz::Face::from_slice(&bytes, 0).ok_or("invalid spacing font")?;
    let mut advance = Widths::new();
    let mut scripts = BTreeMap::new();
    for c in source
        .design
        .drawings
        .0
        .keys()
        .flat_map(|g| g.chars())
        .chain([' '])
    {
        if let Some(s) = script(c) {
            let id = face.glyph_index(c).ok_or("missing glyph in spacing font")?;
            advance.insert(c, face.glyph_hor_advance(id).ok_or("missing advance")?);
            scripts.insert(c, s);
        }
    }
    let scores: String = advance
        .keys()
        .filter(|&&c| c.is_ascii_digit() || p.tabular.contains(c))
        .collect();
    let pairs = current(&source);
    let labels = labels(samples, &advance, &p.tabular, &scores, &pairs)?;
    let instance = label::Instance::new(&mut face, &bytes, label::Options::default())?;
    for (i, l) in labels.iter().enumerate() {
        check(&instance, l, &advance, &scores, &pairs)
            .map_err(|e| format!("label {}: {e}", i + 1))?;
    }
    let pending = if let Some(patch) = patch {
        let proposal = crate::parse(patch, "spacing proposal")?;
        let changes = prepare(&mut source, &p, proposal)?.pairs;
        if changes
            .keys()
            .any(|key| !key.chars().all(|c| advance.contains_key(&c)))
        {
            return Err("the spacing page cannot show every proposed character".into());
        }
        source.confirm(dir, &p)?;
        changes
    } else {
        BTreeMap::new()
    };
    let data = json!({"pending":pending,"name":p.family,"tabular":p.tabular,"scripts":scripts,"scores":scores,
        "advance":advance,"kern":pairs,"labels":labels,"upem":1000,"source_sha256":source.fingerprint});
    Ok(include_str!("page.html")
        .replacen("{{FONT}}", &STANDARD.encode(bytes), 1)
        .replacen("{{SCRIPT}}", include_str!("ui.js"), 1)
        .replacen("{{DATA}}", &data.to_string().replace('<', "\\u003c"), 1))
}
