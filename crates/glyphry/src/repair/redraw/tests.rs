use super::*;
use crate::{apply, build, digest, project, read, repair, revision};
use serde_json::json;
use std::{fs, path::Path};

const PORT: &[u8] = include_bytes!("../../../../../arcade/port/PortPicnic.ttf");
const OFL: &[u8] = include_bytes!("../../../../../arcade/port/OFL.txt");
const ZERO: &str = include_str!("../../../../../arcade/fathom/edits/lantern.svg");
const SEVEN: &str = include_str!("../../../../../arcade/fathom/edits/hook.svg");

fn init(path: &Path) {
    repair::init(path, "Fathom Flora", PORT, OFL).unwrap();
}
fn patch(path: &Path, edits: &[(char, &str)]) -> Vec<u8> {
    serde_json::to_vec(&propose(path, edits).unwrap()).unwrap()
}

#[test]
fn start_only_with_a_new_family_and_the_static_licensed_source() {
    let parent = tempfile::tempdir().unwrap();
    let dir = parent.path().join("new");
    let variable = include_bytes!("../../../../../arcade/port/base.ttf");
    for (name, font, notice) in [
        ("Port Picnic", PORT, OFL),
        ("Fathom Flora", PORT, b"" as &[u8]),
        ("Fathom Flora", variable, OFL),
    ] {
        assert!(repair::init(&dir, name, font, notice).is_err());
        assert!(!dir.exists());
    }
    init(&dir);
    assert_eq!(read(&dir, "base.ttf").unwrap(), PORT);
    assert_eq!(read(&dir, "OFL.txt").unwrap(), OFL);
    assert!(repair::init(&dir, "Other", PORT, OFL).is_err());
    let plain = export(&dir, '0', false).unwrap();
    assert_eq!(
        (plain.width, plain.height, plain.baseline),
        (586, 1200, 920)
    );
    assert_eq!(plain.bounds, [60, -12, 525, 631]);
    let master = export(&dir, '0', true).unwrap();
    assert!(master.svg.contains("position=\"0,280\""));
    assert!(master.svg.contains("position=\"0,911\""));
    assert!(propose(&dir, &[('0', &plain.svg)]).is_err());
    assert!(propose(&dir, &[('0', &master.svg)]).is_err());
    assert!(propose(&dir, &[('0', ZERO), ('0', ZERO)]).is_err());
    assert!(propose(&dir, &[('0', ZERO), ('7', &SEVEN.replace("932", "933"))]).is_err());
    assert!(!dir.join("FathomFlora.ttf").exists());
}

#[test]
fn unrelated_slots_and_features_are_protected() {
    let hinted = include_bytes!("../../../../../vendor/plexmono/IBMPlexMono-Regular.ttf");
    for (font, c, reason) in [
        (PORT, 'Μ', "aliases"),
        (PORT, 'O', "component"),
        (PORT, 'é', "composite"),
        (PORT, '₀', "GSUB output"),
        (PORT, ' ', "blank"),
        (hinted, '0', "hinted"),
    ] {
        let error = adapter(font, &json!({(c.to_string()):null})).unwrap_err();
        assert!(error.contains(reason), "{error}");
    }
}

#[test]
fn one_review_two_drawings_keeps_an_older_copy_and_mark() {
    let parent = tempfile::tempdir().unwrap();
    let dir = parent.path().join("cut");
    init(&dir);
    // Hand-formatted recipe saved before redraws existed. The copy borrows
    // zero from the original source. It must not acquire the new lantern.
    let rows = r#""additions": [ { "copy": "0", "character": "\u04d8" } ],
  "anchors": [{"base":"е","mark":"\u0301", "at":[293,450],"origin":[165,450]}]"#
        .replace('\n', "\r\n");
    let recipe = format!(
        "{{\r\n  \"source_sha256\": \"{}\",\r\n  {rows}\r\n}}\r\n",
        digest(PORT)
    );
    fs::write(dir.join("additions.json"), recipe.as_bytes()).unwrap();
    let old = build(&dir).unwrap();
    let edits = patch(&dir, &[('0', ZERO), ('7', SEVEN)]);
    let preview = revision::preview(&dir, &edits).unwrap();
    assert_eq!(preview.protected, 575);
    assert_eq!(preview.edited, BTreeSet::from(['0', '7']));
    assert!(String::from_utf8_lossy(&preview.source).contains(&rows));
    assert_eq!(read(&dir, "additions.json").unwrap(), recipe.as_bytes());
    assert_eq!(
        digest(&read(&dir, "FathomFlora.ttf").unwrap()),
        old["sha256"]
    );
    assert_eq!(apply(&dir, &edits).unwrap(), preview.report());
    assert_eq!(build(&dir).unwrap()["sha256"], preview.report()["sha256"]);
    assert_eq!(read(&dir, "FathomFlora.ttf").unwrap(), preview.font);
    assert_eq!(export(&dir, '0', false).unwrap().svg, ZERO);
    assert_eq!(export(&dir, '7', false).unwrap().svg, SEVEN);
    assert!(export(&dir, 'Ә', false).is_err());
    assert!(apply(&dir, &edits).unwrap_err().contains("conflict"));
    assert_eq!(read(&dir, "additions.json").unwrap(), preview.source);
}

#[test]
fn recheck_all_pins_and_restore_recipe_if_font_cannot_be_written() {
    let parent = tempfile::tempdir().unwrap();
    let dir = parent.path().join("cut");
    init(&dir);
    let edits = patch(&dir, &[('0', ZERO)]);
    let settings = project(&dir).unwrap();
    let original = read(&dir, "additions.json").unwrap();
    for name in ["base.ttf", "OFL.txt", "additions.json", "project.json"] {
        let path = dir.join(name);
        let saved = fs::read(&path).unwrap();
        let mut changed = saved.clone();
        if name == "project.json" {
            let mut value: serde_json::Value = serde_json::from_slice(&saved).unwrap();
            value["required"] = json!("O01");
            changed = serde_json::to_vec(&value).unwrap();
        } else {
            changed.push(b' ');
        }
        fs::write(&path, &changed).unwrap();
        assert!(repair::confirm(&dir, &settings, &original).is_err());
        assert!(apply(&dir, &edits).is_err());
        assert_eq!(fs::read(&path).unwrap(), changed);
        fs::write(&path, &saved).unwrap();
    }
    fs::create_dir(dir.join("FathomFlora.ttf")).unwrap();
    assert!(apply(&dir, &edits).unwrap_err().contains("cannot replace"));
    assert_eq!(read(&dir, "additions.json").unwrap(), original);
}
