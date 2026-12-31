use super::*;
use crate::proof;

const SANS: &[u8] = include_bytes!("../../../../vendor/ss3/roman.ttf");
const INTER: &[u8] = include_bytes!("../../../../vendor/inter/roman.ttf");
const GAME: &[u8] = include_bytes!("../../../../arcade/pip/revised.ttf");

#[test]
fn a_latin_mark_keeps_both_offsets_after_a_cyrillic_word() {
    let prefix = "Повтор ";
    let word = "Mā\u{301}ra";
    let label = format!("{prefix}{word}");
    let full = inspect(INTER, &label, Options::default()).unwrap();
    let control = inspect(INTER, word, Options::default()).unwrap();
    assert_eq!(full.runs.len(), 2);
    assert_eq!(full.runs[1].bytes, [prefix.len(), label.len()]);
    assert_eq!(full.runs[1].script, "Latn");
    assert!(
        control
            .glyphs
            .iter()
            .any(|g| g.x_offset != 0 && g.y_offset != 0)
    );
    let start = full.runs[1].glyphs[0];
    assert_eq!(full.glyphs.len() - start, control.glyphs.len());
    for (g, c) in full.glyphs[start..].iter().zip(control.glyphs) {
        assert_eq!(g.byte, prefix.len() + c.byte);
        assert_eq!(g.byte_end, prefix.len() + c.byte_end);
        assert_eq!(
            (g.id, g.x_offset, g.y_offset, g.advance),
            (c.id, c.x_offset, c.y_offset, c.advance)
        );
    }
}

#[test]
fn paragraph_direction_orders_spans_without_reversing_the_number() {
    let text = "(Mira) 17";
    let rtl = Options {
        direction: Some(Direction::Rtl),
        ..Default::default()
    };
    let (svg, result) = proof::render(INTER, text, rtl).unwrap();
    assert_eq!(result.direction, Direction::Rtl);
    assert_eq!(result.runs[0].bytes, [7, 9]);
    assert_eq!(result.glyphs[0].byte, 7);
    assert_eq!(result.glyphs[1].byte, 8);
    assert_eq!(result.glyphs.last().unwrap().byte, 0);
    assert_eq!(result.runs.len(), 4);
    assert!(result.grapheme_bytes.iter().copied().eq(0..=text.len()));
    assert!(!svg.contains("Mira"));
    for glyph in result.glyphs {
        assert!(svg.contains(&format!("translate({} {})", glyph.x, glyph.y_offset)));
    }
}

#[test]
fn mixed_scripts_in_one_odd_run_and_isolates() {
    let text = "שלום سلام";
    let result = inspect(SANS, text, Options::default()).unwrap();
    // This font lacks these letters. The byte mapping must still be valid.
    assert!(result.shaped_missing);
    assert_eq!(result.runs[0].bytes, ["שלום ".len(), text.len()]);
    assert_eq!(result.runs[0].script, "Arab");
    assert_eq!(result.runs[1].script, "Hebr");
    let label = "Rank \u{2067}سلام 99\u{2069} 123";
    let result = inspect(SANS, label, Options::default()).unwrap();
    assert_eq!(result.bidi_controls, [5, 19]);
    assert_eq!(result.runs.last().unwrap().script, "Latn");
    assert!(
        result
            .glyphs
            .iter()
            .any(|g| g.byte == 19 && g.byte_end == 22)
    );
}

#[test]
fn neutrals_extensions_and_paired_punctuation() {
    let inspect_scripts = |s: &str| Scripts::new(s).values;
    for sample in ["·", "נמל · 10", "نمل · 10"] {
        let scripts = inspect_scripts(sample);
        assert!(!scripts.contains(&Script::Avestan));
        if sample != "·" {
            assert_eq!(scripts[0], *scripts.last().unwrap());
        }
    }
    let scripts = inspect_scripts("Я (Jo) Я");
    assert_eq!(scripts[2], Script::Cyrillic);
    assert_eq!(scripts[3], Script::Latin);
    assert_eq!(scripts[5], Script::Cyrillic);
    let scripts = inspect_scripts("Ли\u{301}за ーア");
    assert_eq!(&scripts[5..], &[Script::Katakana, Script::Katakana]);
    let scripts = Scripts::new("A\u{05b0}ב");
    assert_eq!(scripts.conflicts, [0]);
    assert_eq!(scripts.values, [Script::Latin, Script::Hebrew]);
}

#[test]
fn optional_language_changes_the_serbian_form() {
    let sample = "Player Љуба";
    let standard = inspect(SANS, sample, Options::default()).unwrap();
    let local = |tag| {
        inspect(
            SANS,
            sample,
            Options {
                language: Some(tag),
                ..Default::default()
            },
        )
    };
    let serbian = local("sr").unwrap();
    assert_eq!(serbian.language.as_deref(), Some("sr"));
    let ids = |r: &Report| r.glyphs.iter().map(|g| g.id).collect::<Vec<_>>();
    assert_ne!(ids(&standard), ids(&serbian));
    assert_eq!(ids(&local("sr-Cyrl-RS").unwrap()), ids(&serbian));
    for invalid in ["", "en_US", "ar-1234-1234", "en-a-xx-a-yy"] {
        assert!(local(invalid).is_err());
    }
}

#[test]
fn distinguish_unmapped_from_unshaped_and_empty() {
    let label = "Але\u{308}на";
    let result = inspect(GAME, label, Options::default()).unwrap();
    assert_eq!(result.missing_direct, ["U+0308"]);
    assert!(!result.shaped_missing);
    assert!(result.unrendered.is_empty());
    let (svg, missing) = proof::render(GAME, "Оле\u{301}г", Options::default()).unwrap();
    assert!(missing.shaped_missing);
    assert!(svg.contains("stroke=\"#fa583e\""));
    let empty = inspect(GAME, "", Options::default()).unwrap();
    assert_eq!(empty.grapheme_bytes, [0]);
    assert!(empty.runs.is_empty() && empty.glyphs.is_empty());
    assert!(proof::svg(GAME, "").is_err());
    assert!(proof::svg(GAME, &"A".repeat(257)).is_err());
    for sample in ["one\ntwo", "A\u{2028}B", "X\u{2029}Y", "\u{0600}א"] {
        assert!(inspect(GAME, sample, Options::default()).is_err());
    }
}

#[test]
fn an_isolate_can_hide_the_first_strong_character_from_paragraph_detection() {
    let text = "\u{2067}שער (B12)\u{2069} | Moon Harbor 07:20";
    let auto = inspect(SANS, text, Options::default()).unwrap();
    assert_eq!(auto.direction, Direction::Ltr);
    assert_eq!(auto.first_strong, Some(Direction::Rtl));
    let explicit = inspect(
        SANS,
        text,
        Options {
            direction: auto.first_strong,
            ..Default::default()
        },
    )
    .unwrap();
    assert_eq!(explicit.direction, Direction::Rtl);
    assert_ne!(auto.glyphs[0].byte, explicit.glyphs[0].byte);
}

#[test]
fn review_compares_ink_without_penalizing_a_negative_bearing() {
    let port = include_bytes!("../../../../arcade/port/PortPicnic.ttf");
    let mono = include_bytes!("../../../../meridian/base.ttf");
    let sample = "Оле\u{301}г";
    let review = inspect(port, sample, Options::default()).unwrap();
    assert!(!review.shaped_missing);
    assert_eq!(review.mark_review.len(), 1);
    let note = &review.mark_review[0];
    assert_eq!(note.bytes, [4, 8]);
    assert_eq!(note.reason, Reason::BesideBase);
    assert_eq!(note.mark, 3);
    let control = inspect(mono, sample, Options::default()).unwrap();
    assert!(control.glyphs[3].x_offset > 0);
    assert!(control.mark_review.is_empty());
    for (font, text) in [
        (GAME, "Оле\u{301}г"),
        (port.as_slice(), "Пе\u{308}тр"),
        (SANS, sample),
        (INTER, "Mā\u{301}ra"),
        (port, "е\u{301}\u{308}"),
    ] {
        assert!(
            inspect(font, text, Options::default())
                .unwrap()
                .mark_review
                .is_empty()
        );
    }
}

#[test]
fn mixed_samples_disclose_unchecked_marks_by_byte_range() {
    let sample = "x а\u{327} и\u{301}\u{301} е\u{301}";
    let report = inspect(SANS, sample, Options::default()).unwrap();
    let items: Vec<_> = report
        .unchecked_marks
        .iter()
        .map(|[i, j]| &sample[*i..*j])
        .collect();
    assert_eq!(items, ["а\u{327}", "и\u{301}\u{301}"]);
}

#[test]
fn incompatible_scripts_do_not_offer_geometry_edits() {
    let pair = "и\u{654}";
    let report = inspect(SANS, pair, Options::default()).unwrap();
    assert_eq!(report.script_conflicts, [0]);
    assert_eq!(report.unchecked_marks, [[0, pair.len()]]);
    assert!(report.mark_review.is_empty());
}

#[test]
fn variations_round_and_select_the_actual_proof_outlines() {
    // These advances and offsets have independent uharfbuzz controls. A
    // truncated pre-avar coordinate changes both by one design unit.
    let selected = Options {
        axes: vec![("wght", 500.), ("opsz", 20.5)],
        ..Default::default()
    };
    let (svg, report) = proof::render(INTER, "V", selected.clone()).unwrap();
    assert_eq!(report.glyphs[0].advance, 1424);
    assert_eq!(report.axes["wght"].value, 500.);
    assert_eq!(report.axes["opsz"].value, 20.5);
    assert_ne!(svg, proof::svg(INTER, "V").unwrap());
    let mut reversed = selected.clone();
    reversed.axes.reverse();
    assert_eq!(proof::render(INTER, "V", reversed).unwrap().0, svg);
    let control = inspect(
        INTER,
        "K\u{307}",
        Options {
            axes: vec![("opsz", 32.), ("wght", 750.)],
            ..Default::default()
        },
    )
    .unwrap();
    assert_eq!(
        (control.glyphs[1].x_offset, control.glyphs[1].y_offset),
        (-997, 434)
    );
    let defaults = Options {
        axes: vec![("wght", 400.), ("opsz", 14.)],
        ..Default::default()
    };
    assert_eq!(
        proof::render(INTER, "K", defaults).unwrap().0,
        proof::svg(INTER, "K").unwrap()
    );
    let static_font = inspect(GAME, "K", Options::default()).unwrap();
    assert!(static_font.axes.is_empty());
    assert!(proof::render(GAME, "K", selected).is_err());
}

#[test]
fn choose_a_numbered_alternate_and_disable_kerning() {
    let code = include_bytes!("../../../../meridian/base.ttf");
    for (value, id) in [(0, 724), (1, 734), (2, 740)] {
        let shaped = inspect(
            code,
            "0",
            Options {
                features: vec![("aalt", value)],
                ..Default::default()
            },
        )
        .unwrap();
        assert_eq!(shaped.glyphs[0].id, id);
        assert!(shaped.available_features.contains("aalt"));
        assert_eq!(shaped.features["aalt"], value);
    }
    let label = "AV AV";
    let on = inspect(INTER, label, Options::default()).unwrap();
    let off = inspect(
        INTER,
        label,
        Options {
            features: vec![("kern", 0)],
            ..Default::default()
        },
    )
    .unwrap();
    assert!(on.glyphs[0].advance < off.glyphs[0].advance);
}

#[test]
fn reject_unavailable_duplicate_and_ambiguous_settings() {
    for axes in [
        vec![("wght", 1000.)],
        vec![("wght", 99.999)],
        vec![("wght", f32::NAN)],
        vec![("wght", f32::INFINITY)],
        vec![("wght", 400.), ("wght", 500.)],
        vec![("wdth", 1.)],
        vec![("wgh", 600.)],
        vec![("wght2", 300.)],
        vec![("ёж", 2.)],
    ] {
        assert!(
            inspect(
                INTER,
                "",
                Options {
                    axes,
                    ..Default::default()
                }
            )
            .is_err()
        );
    }
    for features in [
        vec![("zero", 1), ("zero", 0)],
        vec![("zero", 256)],
        vec![("zzzz", 1)],
        vec![("zero!", 1)],
        vec![("   a", 0)],
    ] {
        assert!(
            inspect(
                INTER,
                "AV",
                Options {
                    features,
                    ..Default::default()
                }
            )
            .is_err()
        );
    }
}

#[test]
fn code_ligatures_cover_substituted_blank_cells() {
    let code = include_bytes!("../../../../meridian/base.ttf");
    for weight in [100., 400., 600., 800.] {
        let settings = Options {
            axes: vec![("wght", weight)],
            ..Default::default()
        };
        let text = "<=> ... ::";
        let (svg, report) = proof::render(code, text, settings.clone()).unwrap();
        assert_eq!(report.covered_blanks, [0, 1, 4, 5, 8]);
        assert!(report.unrendered.is_empty() && !svg.contains("#ed8810"));
        let plain = inspect(
            code,
            text,
            Options {
                features: vec![("calt", 0)],
                ..settings
            },
        )
        .unwrap();
        assert!(plain.covered_blanks.is_empty() && plain.unrendered.is_empty());
    }
}
