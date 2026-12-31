use super::*;
use ttf_parser::Tag;
const INTER: &[u8] = include_bytes!("../../../../vendor/inter/roman.ttf");
const OFL: &[u8] = include_bytes!("../../../../vendor/inter/OFL.txt");
const MONO: &[u8] = include_bytes!("../../../../vendor/inconsolata/Inconsolata[wdth,wght].ttf");
const BOLD: &[u8] = include_bytes!("../../../../vendor/plexmono/IBMPlexMono-Bold.ttf");

fn offset(face: &Face<'_>, name: &[u8; 4]) -> usize {
    face.raw_face()
        .table_records
        .into_iter()
        .find(|r| r.tag == Tag::from_bytes(name))
        .unwrap()
        .offset as usize
}

#[test]
fn reject_mistyped_and_unsupported_choices_before_compiling() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    write(dir, "base.ttf", INTER).unwrap();
    write(dir, "OFL.txt", OFL).unwrap();
    let recipe = dir.join("recipe.json");
    let dest = dir.join("invalid");
    let base = json!({"family":"Exhibit","source_sha256":digest(INTER),"notice_sha256":digest(OFL),"required":"a","ranges":[[32,126]]});
    for (choices, message) in [
        (json!({}), "Set variations to preserve"),
        (json!({"variations":null}), "invalid web recipe"),
        (json!({"variations":"keep"}), "expected variations"),
        (
            json!({"variations":"preserve","keep_features":null}),
            "invalid web recipe",
        ),
        (
            json!({"variations":"preserve","keep_features":["tnum","tnum"]}),
            "duplicate",
        ),
        (
            json!({"variations":"preserve","keep_features":["ab"]}),
            "four-byte",
        ),
        (
            json!({"variations":"preserve","keep_features":["tnum","xxxx"]}),
            "source lacks feature xxxx",
        ),
    ] {
        let mut data = base.clone();
        data.as_object_mut()
            .unwrap()
            .extend(choices.as_object().unwrap().clone());
        write(dir, "recipe.json", &serde_json::to_vec(&data).unwrap()).unwrap();
        let error = export(&recipe, &dest).unwrap_err();
        assert!(error.contains(message), "{error}");
        assert_eq!(plan(&recipe).unwrap_err(), error);
        assert!(!dest.exists());
    }
}

#[test]
fn text_profile_can_retain_selected_alternates() {
    let face = Face::parse(INTER, 0).unwrap();
    let filter = layout_filter(&face, Some("text"), &["calt".into(), "cv11".into()]).unwrap();
    assert_eq!(filter["exclude"], json!([]));
    for key in ["calt", "cv11", "zero"] {
        assert!(filter["include"].as_array().unwrap().contains(&json!(key)));
    }
    assert_eq!(
        layout_filter(&face, Some("text"), &[]).unwrap()["exclude"],
        json!(["calt"])
    );
}

#[test]
fn width_weight_and_italic_have_css_descriptors() {
    let face = Face::parse(MONO, 0).unwrap();
    let delivery = variation::verify(&face, &face, true).unwrap();
    assert_eq!(
        delivery.css,
        "  font-weight: 200 900;\n  font-stretch: 50% 200%;\n"
    );
    let mut italic = BOLD.to_vec();
    let bold = Face::parse(BOLD, 0).unwrap();
    assert!(variation::validate(&bold, None).is_err());
    variation::validate(&bold, Some("preserve")).unwrap();
    let os2 = offset(&bold, b"OS/2");
    // Set usWidthClass to 4 and mark the synthetic face as italic.
    italic[os2 + 7] = 4;
    italic[os2 + 63] |= 1;
    let styled = Face::parse(&italic, 0).unwrap();
    assert_eq!(
        variation::verify(&styled, &styled, true).unwrap().css,
        "  font-weight: 700;\n  font-stretch: 87.5%;\n  font-style: italic;\n"
    );
    assert!(variation::verify(&bold, &styled, true).is_err());
}

#[test]
fn reject_axis_metadata_or_mapping_drift() {
    let face = Face::parse(MONO, 0).unwrap();
    for (name, index) in [(b"fvar", 16 + 17), (b"avar", 13)] {
        let mut data = MONO.to_vec();
        data[offset(&face, name) + index] ^= 1;
        let changed = Face::parse(&data, 0).unwrap();
        let error = variation::verify(&face, &changed, true).err().unwrap();
        assert!(
            error.contains(&Tag::from_bytes(name).to_string()),
            "{error}"
        );
    }
}
