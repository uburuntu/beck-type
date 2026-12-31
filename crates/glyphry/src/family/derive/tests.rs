use super::*;
use crate::{
    family::{self, source},
    read,
};
use Style::{Bold, BoldItalic, Italic, Regular};
use std::fs;

fn blank(dir: &Path) {
    family::init(dir, "Foxtrot", &[Regular, Italic, Bold, BoldItalic]).unwrap();
}

fn propose(dir: &Path, rules: Value, changes: Value) -> Result<Proposal, String> {
    derive(
        dir,
        rules.to_string().as_bytes(),
        changes.to_string().as_bytes(),
    )
}

fn accept(dir: &Path, p: &Proposal) -> Value {
    let proposal: Proposal = serde_json::from_value(serde_json::to_value(p).unwrap()).unwrap();
    let before = read(dir, "family.json").unwrap();
    let (next, _) = edit::replace(&before, &proposal).unwrap();
    let review = p
        .derivation
        .as_ref()
        .unwrap()
        .review(
            &source::load(&before).unwrap(),
            &source::load(&next).unwrap(),
        )
        .unwrap();
    fs::write(dir.join("family.json"), next).unwrap();
    review
}

#[test]
fn refresh_chains_through_local_corrections_and_long_links() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path().join("cut");
    blank(&dir);
    let rules = json!({
        "Italic":{"from":"Regular","track":"E","offsets":vec![1;16]},
        "Bold":{"from":"Regular","track":"E","embolden":1},
        "BoldItalic":{"from":"Bold","track":"EF","offsets":vec![1;16]}
    });
    let p = propose(
        &dir,
        rules.clone(),
        json!({
            "Regular":{"E":vec!["#..";16],"F":vec!["#..";16],"Е":"E","Ε":"Е"},
            "Bold":{"F":vec!["##..";16],"Е":"E","Ε":"Е"},
            "Italic":{"F":vec![".#..";16],"Е":"E","Ε":"Е"},
            "BoldItalic":{"Е":"E","Ε":"Е"}
        }),
    )
    .unwrap();
    accept(&dir, &p);
    let second = propose(
        &dir,
        rules.clone(),
        json!({"Regular":{"E":vec!["..#";16],"F":vec!["..#";16]}}),
    )
    .unwrap();
    let review = accept(&dir, &second);
    assert_eq!(review["Italic"]["preserved"], "F");
    assert_eq!(review["Bold"]["preserved"], "F");
    for style in ["Regular", "Bold", "Italic", "BoldItalic"] {
        assert_eq!(review[style]["links"], json!({"Е":"E","Ε":"Е"}));
    }
    let third = propose(&dir, rules, json!({"Bold":{"F":vec!["###.";16]}})).unwrap();
    let review = accept(&dir, &third);
    assert_eq!(review["BoldItalic"]["derived"], "F");
    let data = read(&dir, "family.json").unwrap();
    let cuts = source::load(&data).unwrap();
    assert_eq!(
        grid::resolve(&cuts[&BoldItalic].document.art, 'Ε').unwrap()[0],
        "...##"
    );
    assert_eq!(
        grid::resolve(&cuts[&BoldItalic].document.art, 'F').unwrap()[0],
        ".###."
    );
    assert_eq!(
        grid::resolve(&cuts[&Italic].document.art, 'F').unwrap()[0],
        ".#.."
    );
    assert!(!dir.join("dist").exists());
}

#[test]
fn altered_proposal_or_hand_edit_cannot_silently_part_a_pair() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path().join("cut");
    family::init(&dir, "Echo", &[Regular, Bold]).unwrap();
    let rules = json!({"Bold":{"from":"Regular","track":"O","embolden":1}});
    let initial = propose(&dir, rules.clone(), json!({"Regular":{"O":vec!["#.";16]}})).unwrap();
    accept(&dir, &initial);
    let edit = json!({"Regular":{"O":vec![".#";16]}});
    let mut patch = propose(&dir, rules.clone(), edit.clone()).unwrap();
    let before = read(&dir, "family.json").unwrap();
    patch.styles.remove(&Bold);
    let bad = serde_json::to_vec(&patch).unwrap();
    assert!(
        crate::studio::review(&dir, &bad)
            .unwrap_err()
            .contains("U+004F")
    );
    assert!(crate::apply(&dir, &bad).unwrap_err().contains("U+004F"));
    assert_eq!(read(&dir, "family.json").unwrap(), before);
    assert!(
        propose(&dir, rules.clone(), json!({"Bold":{"O":vec![".#.";16]}}))
            .err()
            .unwrap()
            .contains("track")
    );
    let mut changed: Value = serde_json::from_slice(&before).unwrap();
    changed["Bold"]["art"]["O"] = json!(vec![".##"; 16]);
    let current = changed.to_string();
    fs::write(dir.join("family.json"), &current).unwrap();
    // Even when the new parent would generate those exact rows, check the original first.
    assert!(propose(&dir, rules, edit).err().unwrap().contains("U+004F"));
    assert_eq!(read(&dir, "family.json").unwrap(), current.as_bytes());
    assert!(!dir.join("dist").exists());
}

#[test]
fn check_recipe_and_cell_bounds_before_drawing() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path().join("cut");
    blank(&dir);
    let changes = json!({"Regular":{"Z":vec!["#";16]}});
    for (rule, why) in [
        (
            json!({"Bold":{"from":"Regular","track":"Z","pad":0,"offsets":vec![1;16]}}),
            "lose ink",
        ),
        (
            json!({"Bold":{"from":"Regular","track":"Z","embolden":255}}),
            "maximum 64",
        ),
        (
            json!({"Bold":{"from":"Italic","track":"Z"},"Italic":{"from":"Bold","track":"Z"}}),
            "cyclic",
        ),
        (json!({"Bold":{"from":"Regular","track":"ZZ"}}), "distinct"),
        (
            json!({"Bold":{"from":"Regular","track":"Z","offsets":[2]}}),
            "offsets",
        ),
        (
            json!({"Bold":{"from":"Regular","track":"Z","bold":1}}),
            "embolden",
        ),
    ] {
        let err = propose(&dir, rule, changes.clone()).err().unwrap();
        assert!(err.contains(why), "{err}");
    }
    let duplicate =
        br#"{"Bold":{"from":"Regular","track":"X"},"Bold":{"from":"Regular","track":"Z"}}"#;
    assert!(derive(&dir, duplicate, b"{}").is_err());
    assert!(!dir.join("dist").exists());
}
