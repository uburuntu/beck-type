//! Canonical two-scalar substitutions for partially composed input, such
//! as an already accented vowel followed by a lower-class combining mark.
use super::{Check, Design, Project, combining};
use crate::label;
use std::collections::{BTreeMap, BTreeSet};
use unicode_normalization::UnicodeNormalization;
use unicode_script::{Script, UnicodeScript};

impl Design {
    pub(in crate::outline) fn check_compositions(
        &self,
        all: &BTreeSet<char>,
        project: &Project,
    ) -> Check<()> {
        if self.compositions.len() > 2048 {
            return Err("use at most 2048 canonical pairs".into());
        }
        let mut seen = BTreeSet::new();
        let seats: BTreeSet<_> = self.attachments.iter().map(|a| (a.on, a.mark)).collect();
        for pair in &self.compositions {
            let mut it = pair.chars();
            let (Some(base), Some(mark), None) = (it.next(), it.next(), it.next()) else {
                return Err("each composition needs one letter and one combining mark".into());
            };
            let mut nfc = pair.nfc();
            let target = nfc.next().unwrap();
            if !base.is_alphabetic()
                || !matches!(
                    base.script(),
                    Script::Latin | Script::Greek | Script::Cyrillic
                )
                || !combining(mark)
                || nfc.next().is_some()
                || target == base
            {
                return Err(format!(
                    "U+{:04X} and U+{:04X} must form a single NFC letter",
                    base as u32, mark as u32
                ));
            }
            for c in [base, mark, target] {
                if !all.contains(&c) {
                    return Err(format!(
                        "draw U+{:04X} before composing this pair",
                        c as u32
                    ));
                }
            }
            if !seen.insert(pair) || seats.contains(&(base, mark)) {
                return Err("use one composition or one position per host and mark".into());
            }
            if project.tabular.contains(mark)
                || self
                    .kern
                    .as_ref()
                    .is_some_and(|k| k.0.keys().any(|s| s.contains(mark)))
            {
                return Err(format!(
                    "keep combining U+{:04X} outside tabular groups and kerning",
                    mark as u32
                ));
            }
        }
        Ok(())
    }

    pub(in crate::outline) fn substitutions(&self) -> BTreeMap<&str, char> {
        self.compositions
            .iter()
            .map(|s| (s.as_str(), s.nfc().next().unwrap()))
            .collect()
    }

    pub(in crate::outline) fn verify_compositions(&self, bytes: &[u8]) -> Check<()> {
        if self.compositions.is_empty() {
            return Ok(());
        }
        let mut face = rustybuzz::Face::from_slice(bytes, 0).ok_or("invalid composition font")?;
        let instance = label::Instance::new(&mut face, bytes, Default::default())?;
        for (raw, target) in self.substitutions() {
            let one = instance.shape(&target.to_string())?;
            let shaped = instance.shape(raw)?;
            if one.glyphs.len() != 1 || !super::super::composition::equivalent(&one, &shaped) {
                return Err(format!(
                    "composition did not reproduce U+{:04X} after export",
                    target as u32
                ));
            }
        }
        Ok(())
    }
}
