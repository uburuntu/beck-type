use super::*;
use crate::{apply, outline, revision};
use serde_json::json;
use std::{
    fs,
    path::{Path, PathBuf},
};

const GEM: &[u8] = include_bytes!("../diamond.svg");
const LETTER: &[u8] = include_bytes!("../A.svg");
const ONE: &str = r#"{"icons":{"gem":{"code":"U+E120","label":"Gem"}}}"#;

fn project_with_sheet() -> (tempfile::TempDir, PathBuf, PathBuf) {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path().join("project");
    let sheet = root.path().join("icons.json");
    outline::init_empty(&dir, "Test Icons").unwrap();
    fs::write(&sheet, ONE).unwrap();
    fs::write(root.path().join("gem.svg"), GEM).unwrap();
    (root, dir, sheet)
}

fn install(dir: &Path, items: Vec<outline::Item>) {
    apply(dir, &serde_json::to_vec(&items).unwrap()).unwrap();
}

#[test]
fn existing_flat_page_can_be_named_without_reordering_any_point() {
    let (_root, dir, sheet) = project_with_sheet();
    install(
        &dir,
        outline::propose_set(&dir, &[Request::Add("\u{e120}", GEM)], None).unwrap(),
    );
    let before = fs::read(dir.join("TestIcons.ttf")).unwrap();
    install(&dir, propose(&dir, &sheet).unwrap());
    assert_eq!(fs::read(dir.join("TestIcons.ttf")).unwrap(), before);
}

#[test]
fn a_fixed_inventory_cannot_skip_existing_proportional_entries() {
    let (root, dir, sheet) = project_with_sheet();
    install(&dir, propose(&dir, &sheet).unwrap());
    fs::write(root.path().join("token.svg"), LETTER).unwrap();
    let both = json!({"tabular": true, "icons":{
        "gem":{"code":"U+E120","label":"Gem"},
        "token":{"code":"U+E121","label":"Token"}
    }});
    fs::write(&sheet, both.to_string()).unwrap();
    assert!(propose(&dir, &sheet).is_err());
}

#[test]
fn reimporting_an_older_inventory_never_restores_a_revised_page() {
    let (_root, dir, sheet) = project_with_sheet();
    install(&dir, propose(&dir, &sheet).unwrap());
    let revised = include_bytes!("../zero.svg");
    install(
        &dir,
        outline::propose_set(&dir, &[Request::Redraw("\u{e120}", revised)], None).unwrap(),
    );
    assert!(propose(&dir, &sheet).is_err());
    assert_eq!(
        outline::redraw(&dir, '\u{e120}').unwrap().svg.as_bytes(),
        revised
    );
}

#[test]
fn specimen_rejects_the_same_cross_script_spacing_as_preview() {
    let (_root, dir, sheet) = project_with_sheet();
    install(&dir, propose(&dir, &sheet).unwrap());
    let patch = outline::propose_set(
        &dir,
        &[Request::Add("AА", LETTER)],
        Some(r#"{"AА":-12}"#.as_bytes()),
    )
    .unwrap();
    let data = serde_json::to_vec(&patch).unwrap();
    let error = revision::preview(&dir, &data).err().unwrap();
    assert!(error.contains("script boundaries"));
    assert_eq!(review(&dir, Some(&data)).err(), Some(error));
}

#[test]
fn adoption_never_discards_manual_flat_notes() {
    let (_root, dir, sheet) = project_with_sheet();
    let annotated = include_str!("../diamond.svg").replace("Diamond", "Keep my guide");
    install(
        &dir,
        outline::propose_set(
            &dir,
            &[Request::Add("\u{e120}", annotated.as_bytes())],
            None,
        )
        .unwrap(),
    );
    assert!(propose(&dir, &sheet).is_err());
    assert_eq!(outline::redraw(&dir, '\u{e120}').unwrap().svg, annotated);
}

#[test]
fn guarded_replacement_keeps_the_original_while_reviewing() {
    let (root, dir, sheet) = project_with_sheet();
    install(&dir, propose(&dir, &sheet).unwrap());
    let previous = review(&dir, None).unwrap().report;
    let mut list: serde_json::Value = serde_json::from_str(ONE).unwrap();
    let digest = &previous["icons"][0]["source_sha256"];
    assert_eq!(digest, &crate::digest(GEM));
    fs::write(root.path().join("gem.svg"), include_bytes!("../zero.svg")).unwrap();
    list["icons"]["gem"]["before"] = json!(crate::digest(LETTER));
    fs::write(&sheet, list.to_string()).unwrap();
    assert!(propose(&dir, &sheet).is_err());
    list["icons"]["gem"]["before"] = digest.clone();
    fs::write(&sheet, list.to_string()).unwrap();
    let patch = serde_json::to_vec(&propose(&dir, &sheet).unwrap()).unwrap();
    let current = review(&dir, Some(&patch)).unwrap().report;
    assert_eq!(current["icons"][0]["change"], "redrawn");
    assert_eq!(current["map"], previous["map"]);
    assert_ne!(previous["sha256"], current["sha256"]);
    assert_eq!(
        outline::redraw(&dir, resolve(&dir, "gem").unwrap())
            .unwrap()
            .svg
            .as_bytes(),
        GEM
    );
    apply(&dir, &patch).unwrap();
    assert!(apply(&dir, &patch).is_err());
    assert_eq!(
        review(&dir, None).unwrap().report["sha256"],
        current["sha256"]
    );
}

#[test]
fn registrations_require_exactly_one_matching_page_and_name() {
    let (root, dir, sheet) = project_with_sheet();
    let mut patch = propose(&dir, &sheet).unwrap();
    patch.retain(|item| matches!(item, Item::Icon(_)));
    assert!(apply(&dir, &serde_json::to_vec(&patch).unwrap()).is_err());
    fs::write(root.path().join("glow.svg"), GEM).unwrap();
    for bad in [
        ONE.replace("gem", "../gem"),
        ONE.replace("gem", "Gem"),
        ONE.replace("Gem", "  "),
        ONE.replace("Gem", r"\n"),
        ONE.replace("U+E120", "U+002A"),
        ONE.replace("U+E120", "U+1F40C"),
        ONE.replace("{\"code\"", "{\"before\":\"bad\",\"code\""),
        ONE.replace("{\"code\"", "{\"code\":\"U+E120\",\"code\""),
        ONE.replace(
            "\"gem\":",
            "\"glow\":{\"code\":\"u+e120\",\"label\":\"Star\"},\"gem\":",
        ),
    ] {
        fs::write(&sheet, &bad).unwrap();
        assert!(propose(&dir, &sheet).is_err(), "{bad}");
    }
    assert!(resolve(&dir, "gem").is_err());
    assert!(!dir.join("art/uE120.svg").exists());
}

#[test]
fn propose_layered_pages_from_two_private_use_planes() {
    let (root, dir, sheet) = project_with_sheet();
    let drawing = r#"<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 -50 600 800">
      <rect x="60" y="100" width="480" height="500"/>
      <circle cx="300" cy="350" r="90" fill="white"/>
    </svg>"#;
    for name in ["gem.svg", "disc.svg"] {
        fs::write(root.path().join(name), drawing).unwrap();
    }
    let list = json!({"cutout":"White","tabular":true,"icons":{
        "disc":{"code":"u+f0010","label":"Пластинка"},
        "gem":{"code":"U+e120","label":"Gem"}
    }});
    fs::write(&sheet, list.to_string()).unwrap();
    let patch = serde_json::to_vec(&propose(&dir, &sheet).unwrap()).unwrap();
    let before = review(&dir, Some(&patch)).unwrap().report;
    assert_eq!(before["map"], json!({"gem":"\u{e120}","disc":"\u{f0010}"}));
    assert_eq!(before["icons"][1]["code"], "U+F0010");
    assert_eq!(before["icons"][1]["change"], "added");
    assert_eq!(before["icons"][1]["cutout"], "#ffffff");
    assert_eq!(before["icons"][0]["left"], 60);
    let samples = serde_json::to_vec(&json!([{"text":"\u{e120}\u{f0010}", "guard":true}])).unwrap();
    let spacing = outline::spacing::review(&dir, Some(&samples), &patch).unwrap();
    assert!(spacing.contains("Пластинка"));
    apply(&dir, &patch).unwrap();
    assert_eq!(outline::redraw(&dir, '\u{f0010}').unwrap().svg, drawing);
    fs::write(&sheet, list.to_string().replace("White", "#fff")).unwrap();
    assert!(
        propose(&dir, &sheet)
            .err()
            .unwrap()
            .contains("already match")
    );
}
