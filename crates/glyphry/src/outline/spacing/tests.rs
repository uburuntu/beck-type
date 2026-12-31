use super::*;
use crate::{apply, build, init as grid, outline, read, revision::preview};
use serde_json::json;
use std::fs;

fn draft() -> (tempfile::TempDir, std::path::PathBuf) {
    let owner = tempfile::tempdir().unwrap();
    let dir = owner.path().join("type");
    outline::init(&dir, "Flare").unwrap();
    (owner, dir)
}

fn proposal(dir: &Path, values: &[u8]) -> Vec<u8> {
    serde_json::to_vec(&propose(dir, values).unwrap()).unwrap()
}

#[test]
fn preserve_manual_spacing_and_escapes_on_removal_and_insertion() {
    let raw=br#"{"k\u0065rn" : { "VA":-27, "\u0054A"   :  -41   , "\",":-31, "XX":10 } , "space": 101 }"#;
    let remove = |before| Change {
        before: Some(before),
        after: None,
    };
    let changes = BTreeMap::from([
        ("VA".into(), remove(-27)),
        ("XX".into(), remove(10)),
        (
            "\"".to_owned() + ",",
            Change {
                before: Some(-31),
                after: Some(52),
            },
        ),
        (
            "ТА".into(),
            Change {
                before: None,
                after: Some(-62),
            },
        ),
    ]);
    let revised = manifest::replace(raw, &changes).unwrap();
    assert_eq!(
        std::str::from_utf8(&revised).unwrap(),
        r#"{"k\u0065rn" : { "\u0054A"   :  -41   , "\",":52, "ТА": -62 } , "space": 101 }"#
    );
    for snapshot in [
        "{\r\n  \"space\": 20\r\n}",
        "{\r\n  \"kern\":null\r\n}",
        "{\r\n \"kern\": {}\r\n}",
    ] {
        let updates = BTreeMap::from([(
            "AA".to_string(),
            Change {
                before: None,
                after: Some(-20),
            },
        )]);
        let data = manifest::replace(snapshot.as_bytes(), &updates).unwrap();
        assert!(
            !std::str::from_utf8(&data)
                .unwrap()
                .replace("\r\n", "")
                .contains('\n')
        );
        let after: serde_json::Value = serde_json::from_slice(&data).unwrap();
        assert_eq!(after["kern"], json!({"AA":-20}));
    }
}

#[test]
fn one_adjustment_survives_a_second_visit_and_all_drawings_stay_identical() {
    let (_owner, dir) = draft();
    let first = build(&dir).unwrap();
    let original = read(&dir, "outline.json").unwrap();
    let art = read(&dir, "art/A.svg").unwrap();
    let data = proposal(&dir, br#"{"AA":-100,"A0":25}"#);
    let candidate = preview(&dir, &data).unwrap();
    assert_eq!(
        first["sha256"],
        crate::digest(&read(&dir, "Flare.ttf").unwrap())
    );
    assert_eq!(original, read(&dir, "outline.json").unwrap());
    assert_eq!(
        candidate.report()["pairs"]["AA"],
        json!({"before":null,"after":-100})
    );
    assert_eq!(candidate.protected, 3);
    assert!(candidate.edited.is_empty());
    assert_eq!(apply(&dir, &data).unwrap(), candidate.report());
    assert_eq!(candidate.source, read(&dir, "outline.json").unwrap());
    assert_eq!(candidate.font, read(&dir, "Flare.ttf").unwrap());
    let message = apply(&dir, &data).unwrap_err();
    assert!(message.contains("conflict"), "{message}");
    let later = proposal(&dir, br#"{"AA":null,"0A":-10}"#);
    let applied = apply(&dir, &later).unwrap();
    let manifest: serde_json::Value =
        serde_json::from_slice(&read(&dir, "outline.json").unwrap()).unwrap();
    assert_eq!(manifest["kern"], json!({"A0":25,"0A":-10}));
    assert_eq!(applied["sha256"], build(&dir).unwrap()["sha256"]);
    assert_eq!(art, read(&dir, "art/A.svg").unwrap());
    let undo = proposal(&dir, br#"{"A0":null,"0A":null}"#);
    assert_eq!(first["sha256"], apply(&dir, &undo).unwrap()["sha256"]);
}

#[test]
fn incomplete_or_conflicting_groups_never_install() {
    let (owner, dir) = draft();
    let grid_dir = owner.path().join("grid");
    grid(&grid_dir, "Grid").unwrap();
    assert!(propose(&grid_dir, br#"{"AA":-10}"#).is_err());
    for bad in [
        r#"{"AA":-50,"\u0041A":-30}"#,
        r#"{"AA":null}"#,
        r#"{"AZ":-20}"#,
        r#"{"A ":-10}"#,
        r#"{"AA":0}"#,
        r#"{"AA":-1001}"#,
        r#"{"AA":-1000}"#,
        r#"{"AA":-20.5}"#,
        r#"{}"#,
    ] {
        assert!(propose(&dir, bad.as_bytes()).is_err(), "{bad}");
    }
    let project = dir.join("project.json");
    let mut doc: serde_json::Value = serde_json::from_slice(&fs::read(&project).unwrap()).unwrap();
    doc["tabular"] = json!("0");
    fs::write(&project, doc.to_string()).unwrap();
    assert!(
        propose(&dir, br#"{"0A":20}"#)
            .unwrap_err()
            .contains("tabular")
    );
    let old = read(&dir, "outline.json").unwrap();
    let data = proposal(&dir, br#"{"AA":-52}"#);
    let mut patch: serde_json::Value = serde_json::from_slice(&data).unwrap();
    for bad in [
        json!({"after":-10}),
        json!({"before":null}),
        json!({"before":-1,"after":-2}),
        json!({"before":null,"after":-20,"extra":true}),
        json!({"before":null,"after":null}),
    ] {
        patch["edits"]["AA"] = bad;
        assert!(apply(&dir, patch.to_string().as_bytes()).is_err());
    }
    let repeated = String::from_utf8(data.clone()).unwrap().replace(
        "\"edits\":{",
        r#""edits":{"AA":{"before":null,"after":42},"#,
    );
    assert!(apply(&dir, repeated.as_bytes()).is_err());
    let mut hand = read(&dir, "art/zero.svg").unwrap();
    hand.push(b'\n');
    fs::write(dir.join("art/zero.svg"), &hand).unwrap();
    let message = apply(&dir, &data).unwrap_err();
    assert!(message.contains("conflict"), "{message}");
    assert_eq!(hand, read(&dir, "art/zero.svg").unwrap());
    assert_eq!(old, read(&dir, "outline.json").unwrap());
    assert!(!dir.join("Flare.ttf").exists());
}

#[test]
fn labels_must_be_reviewable_and_never_appear_in_a_diagnostic() {
    let (_owner, dir) = draft();
    let patch = proposal(&dir, br#"{"AA":-57}"#);
    let samples = br#"["AAA",{"text":"A 00","guard":true}]"#;
    let html = review(&dir, Some(samples), &patch).unwrap();
    assert!(html.contains("data:font/ttf;base64,"));
    assert!(html.contains(r#""after":-57"#));
    assert!(html.contains("A 00"));
    let error = page(&dir, Some(br#"["PRIVATE INPUT"]"#)).unwrap_err();
    assert!(error.contains("label 1") && !error.contains("PRIVATE"));
    assert!(page(&dir, Some(br#"[{"text":"AAA","guard":true}]"#)).is_err());
    apply(&dir, &patch).unwrap();
    assert!(
        review(&dir, Some(samples), &patch)
            .unwrap_err()
            .contains("conflict")
    );
}
