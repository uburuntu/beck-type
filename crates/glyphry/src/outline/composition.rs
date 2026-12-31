//! Some text is typed as a base followed by marks. A direct map to the
//! final letter does not guarantee the shaper can use it. For example,
//! forming ǻ from three scalars may also require an intermediate å.
use crate::label;
use std::collections::{BTreeMap, BTreeSet};
use unicode_normalization::{UnicodeNormalization, char::canonical_combining_class};
use unicode_script::{Script, UnicodeScript};
use unicode_segmentation::UnicodeSegmentation;

pub(super) type Forms = BTreeMap<String, char>;

fn variants(c: char) -> BTreeSet<String> {
    let mut options = BTreeSet::new();
    if !matches!(c.script(), Script::Latin | Script::Cyrillic | Script::Greek) {
        return options;
    }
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

fn equivalent(a: &label::Report, b: &label::Report) -> bool {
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
    let mut result = Forms::new();
    let mut face = rustybuzz::Face::from_slice(font, 0).ok_or("invalid proof font")?;
    let instance = label::Instance::new(&mut face, font, label::Options::default())?;
    for c in mapped {
        let variants = variants(c);
        if variants.is_empty() {
            continue;
        }
        let one = instance.shape(&c.to_string())?;
        for raw in variants {
            if one.glyphs.len() == 1 && equivalent(&one, &instance.shape(&raw)?) {
                result.insert(raw, c);
            }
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
            variants('ǻ'),
            BTreeSet::from(["a\u{30a}\u{301}".into(), "å\u{301}".into()])
        );
        let options = variants('ệ');
        for variant in ["e\u{302}\u{323}", "e\u{323}\u{302}", "ẹ\u{302}", "ê\u{323}"] {
            assert!(options.contains(variant));
        }
        assert!(variants('K').is_empty());
        assert!(variants('Å').is_empty());
        assert!(variants('한').is_empty());
    }
}
