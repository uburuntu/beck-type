//! Probe canonical spellings that neither NFC nor NFD exercises. Work
//! on unique letters to avoid an exponential expansion of whole words.
use super::{Check, Design, Extension, combining};
use crate::{label, outline::composition};
use serde::Serialize;
use std::collections::{BTreeMap, BTreeSet};
use unicode_normalization::UnicodeNormalization;
use unicode_script::{Script, UnicodeScript};

#[derive(Serialize)]
pub struct Mixed {
    /// Alternate spellings tested in isolation, once per mapped NFC letter.
    pub checked: usize,
    pub issues: Vec<Variant>,
    /// Missing direct mappings in the two-scalar suggestions.
    pub draw: BTreeSet<String>,
    /// Complete replacement including earlier decisions. Always run the
    /// proposal checks before relying on it, especially after adding marks.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub recipe: Option<Extension>,
}

#[derive(Serialize)]
pub struct Variant {
    pub letter: char,
    pub spelling: String,
    pub missing_ink: bool,
    pub labels: BTreeSet<usize>,
}

pub(super) fn probe(design: &Design, bytes: &[u8], samples: &[u8]) -> Check<Mixed> {
    let mut face = rustybuzz::Face::from_slice(bytes, 0).ok_or("invalid composition font")?;
    let instance = label::Instance::new(&mut face, bytes, Default::default())?;
    let mut letters = BTreeMap::<char, BTreeSet<usize>>::new();
    for (i, word) in label::sample_texts(samples)?.iter().enumerate() {
        for c in word.nfc() {
            if matches!(c.script(), Script::Latin | Script::Greek | Script::Cyrillic)
                && instance.face().glyph_index(c).is_some()
                && std::iter::once(c).nfd().nth(2).is_some()
            {
                letters.entry(c).or_default().insert(i + 1);
            }
        }
    }
    let positions: BTreeSet<_> = design.attachments.iter().map(|a| (a.on, a.mark)).collect();
    let mut pairs = design.compositions.clone();
    let mut mixed = Mixed {
        checked: 0,
        issues: vec![],
        draw: BTreeSet::new(),
        recipe: None,
    };
    for (letter, labels) in letters {
        let nfd = std::iter::once(letter).nfd().collect::<String>();
        let expected = instance.shape(&letter.to_string())?;
        for spelling in composition::decompositions(letter) {
            if spelling == nfd {
                continue;
            }
            mixed.checked += 1;
            let actual = instance.shape(&spelling)?;
            if composition::equivalent(&expected, &actual) {
                continue;
            }
            let mut chars = spelling.chars();
            if let (Some(base), Some(mark), None) = (chars.next(), chars.next(), chars.next())
                && combining(mark)
                && !positions.contains(&(base, mark))
            {
                for c in [base, mark] {
                    if instance.face().glyph_index(c).is_none() {
                        mixed.draw.insert(format!("U+{:04X}", c as u32));
                    }
                }
                pairs.push(spelling.clone());
            }
            mixed.issues.push(Variant {
                letter,
                spelling,
                missing_ink: actual.shaped_missing || !actual.unrendered.is_empty(),
                labels: labels.clone(),
            });
        }
    }
    if pairs.len() > design.compositions.len() {
        mixed.recipe = Some(Extension {
            extend: vec![],
            compose: Some(pairs),
        });
    }
    Ok(mixed)
}
