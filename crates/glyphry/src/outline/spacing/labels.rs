//! Shared label selection and direct positioning checks for spacing and clearance.
use super::{Source, current};
use crate::label::samples::{self, Label};
use crate::{Project, label, outline::composition};
use std::collections::{BTreeMap, BTreeSet};
use unicode_properties::{GeneralCategory as Cat, UnicodeGeneralCategory};
use unicode_script::{Script, UnicodeScript};

pub(super) fn script(c: char) -> Option<&'static str> {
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
        _ if c.general_category() == Cat::PrivateUse => Some("Symbols"),
        Script::Common => Some("Symbols"),
        _ => None,
    }
}

type Widths = BTreeMap<char, u16>;

#[derive(Clone, Copy)]
pub(super) enum Input<'a> {
    Editor(Option<&'a [u8]>),
    Clearance(&'a [u8], u16),
}

fn labels(
    samples: Input<'_>,
    advance: &Widths,
    tabular: &str,
    scores: &str,
    pairs: &BTreeMap<String, i16>,
) -> Result<Vec<Label>, String> {
    let (data, limit, floor) = match samples {
        Input::Editor(bytes) => (bytes, 64, 0),
        Input::Clearance(bytes, minimum) => (Some(bytes), 1024, minimum),
    };
    if let Some(bytes) = data {
        let mut input = samples::read(bytes)?;
        if !(1..=limit).contains(&input.len()) {
            return Err(format!("expected 1 to {limit} labels"));
        }
        for label in &mut input {
            label.min_gap = label.min_gap.max(floor);
        }
        return Ok(input);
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
                ..Default::default()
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
                    ..Default::default()
                });
            }
        }
    }
    if result.is_empty() {
        let c = advance
            .keys()
            .copied()
            .find(|&c| !c.is_whitespace() && !tabular.contains(c))
            .or_else(|| scores.chars().next())
            .ok_or("no supported characters for the spacing page")?;
        result.push(Label {
            text: c.to_string().repeat(3),
            ..Default::default()
        });
    }
    for text in ["СЧЁТ 012:38", "TIME 08:30"] {
        if text.chars().all(|c| advance.contains_key(&c)) {
            result.push(Label {
                text: text.into(),
                guard: true,
                ..Default::default()
            });
        }
    }
    if !scores.is_empty() && !result.iter().any(|l| l.guard) {
        // A shared tabular page can serve several scripts. Keep the
        // automatic score examples within the same limits as typed text.
        let mut runs = BTreeMap::new();
        for c in scores.chars() {
            runs.entry(script(c)).or_insert_with(String::new).push(c);
        }
        for run in runs.into_values() {
            result.push(Label {
                text: run.chars().take(10).collect(),
                guard: true,
                ..Default::default()
            });
        }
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
) -> Result<Vec<i64>, String> {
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
    let mut seen = BTreeSet::new();
    for pair in &item.joins {
        if pair.chars().count() != 2
            || pair.contains(char::is_whitespace)
            || !text.contains(pair)
            || !seen.insert(pair)
        {
            return Err(
                "list each intentional join once as two adjacent visible letters from this label"
                    .into(),
            );
        }
    }
    let report = instance.shape(text)?;
    if let Some(raw) = &item.typed {
        composition::check_label(instance, raw, &report)?;
    }
    let mut origins = Vec::new();
    let mut pen = 0;
    let mut previous = None;
    let mut matches = !report.shaped_missing
        && report.unrendered.is_empty()
        && report.glyphs.len() == text.chars().count();
    for ((start, c), g) in text.char_indices().zip(report.glyphs) {
        origins.push(g.x);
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
    Ok(origins)
}

pub(super) struct Layout {
    pub forms: composition::Forms,
    pub advance: Widths,
    pub scripts: BTreeMap<char, &'static str>,
    pub scores: String,
    pub pairs: BTreeMap<String, i16>,
    pub labels: Vec<Label>,
    pub origins: Vec<Vec<i64>>,
}

impl Layout {
    /// A common symbol can be kerned with a letter on either side.
    pub(super) fn comparable(&self, a: char, b: char) -> bool {
        let (left, right) = (self.scripts[&a], self.scripts[&b]);
        left == right || left == "Symbols" || right == "Symbols"
    }

    pub fn load(
        source: &Source,
        p: &Project,
        bytes: &[u8],
        samples: Input<'_>,
    ) -> Result<Self, String> {
        let mut face = rustybuzz::Face::from_slice(bytes, 0).ok_or("invalid spacing font")?;
        let mut advance = Widths::new();
        let mut scripts = BTreeMap::new();
        for c in source
            .design
            .drawings
            .0
            .keys()
            .flat_map(|g| g.chars())
            .chain(source.design.space_widths().map(|(c, _)| c))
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
        let pairs = current(source);
        let mut labels = labels(samples, &advance, &p.tabular, &scores, &pairs)?;
        let forms = composition::forms(bytes, advance.keys().copied())?;
        for item in &mut labels {
            let displayed = composition::mapped(&item.text, &forms);
            if displayed != item.text {
                item.typed = Some(std::mem::replace(&mut item.text, displayed));
            }
            for pair in &mut item.joins {
                *pair = composition::mapped(pair, &forms);
            }
        }
        let origins = positions(&mut face, bytes, &labels, &advance, &scores, &pairs)?;
        Ok(Self {
            forms,
            advance,
            scripts,
            scores,
            pairs,
            labels,
            origins,
        })
    }

    pub fn select_pairs(
        &mut self,
        font: &[u8],
        keys: BTreeSet<String>,
        min_gap: u16,
    ) -> Result<(), String> {
        self.labels = keys
            .into_iter()
            .map(|pair| Label {
                text: pair,
                min_gap,
                ..Default::default()
            })
            .collect();
        let mut face = rustybuzz::Face::from_slice(font, 0).ok_or("invalid spacing font")?;
        self.origins = positions(
            &mut face,
            font,
            &self.labels,
            &self.advance,
            &self.scores,
            &self.pairs,
        )?;
        Ok(())
    }

    // A proposal deserves a relevant example even when the project
    // has no matching words. Keep supplied labels and score guards intact.
    pub fn include_edits(
        &mut self,
        font: &[u8],
        edits: &BTreeSet<char>,
        proposed: &BTreeMap<String, super::Change>,
    ) -> Result<(), String> {
        let keys = proposed
            .keys()
            .cloned()
            .chain(edits.iter().map(char::to_string));
        for key in keys {
            if self.labels.len() >= 64 {
                break;
            }
            if self.labels.iter().any(|l| l.text.contains(&key)) {
                continue;
            }
            let text = if key.chars().count() == 1 {
                self.pairs
                    .keys()
                    .find(|s| {
                        s.contains(&key)
                            && s.chars().all(|c| self.advance.contains_key(&c))
                            && s.chars()
                                .filter_map(script)
                                .filter(|s| *s != "Symbols")
                                .collect::<BTreeSet<_>>()
                                .len()
                                < 2
                    })
                    .cloned()
                    .unwrap_or_else(|| key.repeat(2))
            } else {
                key
            };
            self.labels.push(Label {
                text,
                ..Default::default()
            });
        }
        let mut face = rustybuzz::Face::from_slice(font, 0).ok_or("invalid spacing font")?;
        self.origins = positions(
            &mut face,
            font,
            &self.labels,
            &self.advance,
            &self.scores,
            &self.pairs,
        )?;
        Ok(())
    }

    pub fn revised(&self, candidate: &crate::revision::Preview) -> Result<Vec<Vec<i64>>, String> {
        let mut pairs = self.pairs.clone();
        for (pair, change) in &candidate.pairs {
            pairs.insert(pair.clone(), change.after.unwrap_or(0));
        }
        let mut face =
            rustybuzz::Face::from_slice(&candidate.font, 0).ok_or("invalid spacing candidate")?;
        positions(
            &mut face,
            &candidate.font,
            &self.labels,
            &self.advance,
            &self.scores,
            &pairs,
        )
    }
}

fn positions(
    face: &mut rustybuzz::Face<'_>,
    bytes: &[u8],
    labels: &[Label],
    advance: &Widths,
    scores: &str,
    pairs: &BTreeMap<String, i16>,
) -> Result<Vec<Vec<i64>>, String> {
    let instance = label::Instance::new(face, bytes, label::Options::default())?;
    labels
        .iter()
        .enumerate()
        .map(|(i, l)| {
            check(&instance, l, advance, scores, pairs).map_err(|e| format!("label {}: {e}", i + 1))
        })
        .collect()
}
