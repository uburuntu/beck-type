//! Some text is typed as a base followed by marks. A direct map to the
//! final letter does not guarantee the shaper can use it. For example,
//! forming ǻ from three scalars may also require an intermediate å.
use crate::label;
use std::{
    collections::{BTreeMap, BTreeSet},
    sync::LazyLock,
};
use unicode_normalization::{UnicodeNormalization, char::canonical_combining_class};
use unicode_script::{Script, UnicodeScript};
use unicode_segmentation::UnicodeSegmentation;

pub(super) type Forms = BTreeMap<String, char>;

// NFC exclusions in the combining, Greek and letterlike symbol blocks
// can spell part of a cluster too. For example, the Greek prosgegrammeni
// with acute can shape like an iota with tonos. Never use compatibility
// decomposition here. Verification below still needs the same glyph ID.
static ALIASES: LazyLock<Vec<(String, char)>> = LazyLock::new(|| {
    ('\u{300}'..='\u{3ff}')
        .chain('\u{1f00}'..='\u{1fff}')
        .chain('\u{2100}'..='\u{214f}')
        .filter_map(|alias| {
            let normalized = std::iter::once(alias).nfc().collect::<String>();
            (!normalized.chars().eq([alias])).then_some((normalized, alias))
        })
        .collect()
});

fn variants(c: char) -> BTreeSet<String> {
    if !matches!(c.script(), Script::Latin | Script::Cyrillic | Script::Greek)
        || !std::iter::once(c).nfc().eq([c])
    {
        return BTreeSet::new();
    }
    let mut variants = decompositions(c);
    variants.insert(c.to_string());
    for (normalized, alias) in ALIASES.iter() {
        let mut more = vec![];
        for candidate in &variants {
            for (i, _) in candidate.match_indices(normalized) {
                let mut alt = candidate.clone();
                alt.replace_range(i..i + normalized.len(), &alias.to_string());
                if alt.nfc().eq([c]) {
                    more.push(alt);
                }
            }
        }
        variants.extend(more);
    }
    variants.remove(&c.to_string());
    variants
}

pub(super) fn decompositions(c: char) -> BTreeSet<String> {
    let mut options = BTreeSet::new();
    let mut decomposed: Vec<_> = std::iter::once(c).nfd().collect();
    if !(2..=4).contains(&decomposed.len())
        || decomposed[1..]
            .iter()
            .any(|&m| canonical_combining_class(m) == 0)
    {
        return options;
    }
    // Include both orders of marks of different combining classes and
    // partially composed input such as å plus an acute. Keep the original
    // scalar when a font deliberately draws e.g. K and K differently.
    fn collect(c: char, parts: &mut [char], index: usize, options: &mut BTreeSet<String>) {
        if index < parts.len() {
            for i in index..parts.len() {
                parts.swap(i, index);
                collect(c, parts, index + 1, options);
                parts.swap(i, index);
            }
            return;
        }
        for split in 1..parts.len() {
            let s: String = parts[..split]
                .iter()
                .copied()
                .nfc()
                .chain(parts[split..].iter().copied())
                .collect();
            if s.nfc().eq(std::iter::once(c)) {
                options.insert(s);
            }
        }
    }
    collect(c, &mut decomposed, 1, &mut options);
    options
}

pub(super) fn equivalent(a: &label::Report, b: &label::Report) -> bool {
    let clear = |r: &label::Report| {
        !r.shaped_missing
            && r.unrendered.is_empty()
            && r.covered_blanks.is_empty()
            && r.bidi_controls.is_empty()
            && r.script_conflicts.is_empty()
    };
    let placed = |g: &label::Glyph| (g.id, g.x, g.x_offset, g.y_offset, g.advance);
    clear(a) && clear(b) && a.glyphs.iter().map(placed).eq(b.glyphs.iter().map(placed))
}

pub(super) fn forms(font: &[u8], mapped: impl Iterator<Item = char>) -> Result<Forms, String> {
    proof_forms(font, mapped, &[])
}

fn singles(instance: &label::Instance<'_, '_>, mapped: &BTreeSet<char>) -> Result<Forms, String> {
    let mut result = Forms::new();
    for &c in mapped {
        let variants = variants(c);
        if variants.is_empty() {
            continue;
        }
        let one = instance.shape(&c.to_string())?;
        for raw in variants {
            if raw
                .parse::<char>()
                .is_ok_and(|alias| mapped.contains(&alias))
            {
                continue;
            }
            if one.glyphs.len() == 1 && equivalent(&one, &instance.shape(&raw)?) {
                result.insert(raw, c);
            }
        }
    }
    Ok(result)
}

/// A verified mark chain may cover an unmapped precomposed character.
/// Keep these aliases out of spacing::labels. A displayed word still
/// contains more than one glyph, so replacing the cluster with its host
/// while measuring pairs would discard ink and change kerning.
pub(super) fn proof_forms(
    font: &[u8],
    mapped: impl Iterator<Item = char>,
    attachments: &[super::attachment::Position],
) -> Result<Forms, String> {
    proof_forms_at(font, mapped, attachments, label::Options::default())
}

pub(super) fn proof_forms_at(
    font: &[u8],
    mapped: impl Iterator<Item = char>,
    attachments: &[super::attachment::Position],
    options: label::Options<'_>,
) -> Result<Forms, String> {
    let mapped: BTreeSet<_> = mapped.collect();
    let mut face = rustybuzz::Face::from_slice(font, 0).ok_or("invalid proof font")?;
    let instance = label::Instance::new(&mut face, font, options)?;
    let mut result = singles(&instance, &mapped)?;
    let mut accept = |base: char, text: String| -> Result<(), String> {
        // compile_drawings already checked glyphs and exact positions for
        // the declared chain. Require the same output for every alias.
        let direct = instance.shape(&text)?;
        let composed = text.nfc().collect::<String>();
        let decomposed = text.nfd().collect::<String>();
        for raw in [text, composed, decomposed] {
            if raw.parse::<char>().is_ok_and(|c| mapped.contains(&c)) {
                continue;
            }
            if equivalent(&direct, &instance.shape(&raw)?) {
                result.entry(raw).or_insert(base);
            }
        }
        Ok(())
    };
    for first in attachments
        .iter()
        .filter(|a| a.on.is_alphabetic() && canonical_combining_class(a.on) == 0)
    {
        let base = first.on;
        let pair = format!("{}{}", base, first.mark);
        accept(base, pair.clone())?;
        for next in attachments.iter().filter(|a| a.on == first.mark) {
            accept(base, format!("{pair}{}", next.mark))?;
        }
    }
    Ok(result)
}

pub(super) fn mapped(text: &str, forms: &Forms) -> String {
    let mut result = String::new();
    for cluster in text.graphemes(true) {
        if let Some(&c) = forms.get(cluster) {
            result.push(c);
        } else {
            result.push_str(cluster);
        }
    }
    result
}

// Double-check each complete string with its neighbors, including any
// changed kerning. Pair controls index the final drawings, one per cluster.
pub(super) fn check_label(
    instance: &label::Instance<'_, '_>,
    raw: &str,
    displayed: &label::Report,
) -> Result<(), String> {
    let shaped = instance.shape(raw)?;
    let spans = raw
        .grapheme_indices(true)
        .map(|(start, g)| (start, start + g.len()));
    if !equivalent(displayed, &shaped)
        || !spans.eq(shaped.glyphs.iter().map(|g| (g.byte, g.byte_end)))
    {
        return Err("the entered text shapes differently from the individual letters. Check it with inspect".into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn canonical_candidates_retain_mark_order_and_preserve_singletons() {
        assert_eq!(variants('ё'), BTreeSet::from(["е\u{0308}".into()]));
        assert_eq!(
            decompositions('ǻ'),
            BTreeSet::from(["a\u{30a}\u{301}".into(), "å\u{301}".into()])
        );
        assert!(variants('K').contains("K"));
        assert!(variants('Ω').contains("Ω"));
        assert!(variants('Å').contains("Å"));
        assert!(variants('ί').contains("ι\u{301}"));
        assert!(variants('ΐ').contains("ι\u{344}"));
        assert!(!variants('A').contains("Ａ"));
        let options = variants('ệ');
        for variant in ["e\u{302}\u{323}", "e\u{323}\u{302}", "ẹ\u{302}", "ê\u{323}"] {
            assert!(options.contains(variant));
        }
        assert!(variants('K').is_empty());
        assert!(variants('Å').is_empty());
        assert!(variants('한').is_empty());
    }
}
