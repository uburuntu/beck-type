use serde_json::{Value, json};
use std::{
    fs,
    path::Path,
    process::{Command, Output},
};

fn cli(root: &Path, args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_glyphry"))
        .current_dir(root)
        .args(args)
        .output()
        .unwrap()
}
fn check(root: &Path, args: &[&str], code: i32) -> Value {
    let out = cli(root, args);
    assert_eq!(out.status.code(), Some(code), "{out:?}");
    assert!(out.stderr.is_empty());
    serde_json::from_slice(&out.stdout).unwrap()
}
fn project() -> tempfile::TempDir {
    let root = tempfile::tempdir().unwrap();
    check(
        root.path(),
        &["init", "face", "Morning", "--outline", "--empty"],
        0,
    );
    root
}
fn ink(group: &str, x: i32) -> String {
    format!(
        r#"<g data-chars="{group}" data-width="420"><rect x="{x}" y="20" width="300" height="670"/></g>"#
    )
}
fn sheet(body: &str) -> String {
    format!(r#"<svg xmlns="http://www.w3.org/2000/svg">{body}</svg>"#)
}

#[test]
fn one_bad_drawing_leaves_a_useful_but_uninstallable_png() {
    let root = project();
    let dir = root.path();
    let before = fs::read(dir.join("face/outline.json")).unwrap();
    let alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!?Ж";
    assert_eq!(alphabet.chars().count(), 65);
    let make = |x| {
        sheet(
            &alphabet
                .chars()
                .map(|c| ink(&c.to_string(), if c == 'Q' { x } else { 50 }))
                .collect::<String>(),
        )
    };
    fs::write(dir.join("art.svg"), make(260)).unwrap();
    fs::write(dir.join("words.json"), r#"["Quiet","keep this private"]"#).unwrap();
    let args = [
        "sketch",
        "face",
        "art.svg",
        "--samples",
        "words.json",
        "--refresh",
        "desk.png",
        "--patch",
        "edit.json",
    ];
    let report = check(dir, &args, 1);
    assert_eq!(report["usable"], 64);
    assert_eq!(report["omitted"], json!(["Q"]));
    assert_eq!(report["issues"][0]["excess"], json!({"right":140.}));
    assert_eq!(report["samples"]["supported"], 1);
    assert!(!report.to_string().contains("keep this private"));
    let image = fs::read(dir.join("desk.png")).unwrap();
    assert!(glyphry::outline::sketch::is_sketch(&image));
    assert!(!dir.join("edit.json").exists());
    assert!(!dir.join("face/Morning.ttf").exists());
    assert_eq!(before, fs::read(dir.join("face/outline.json")).unwrap());
    assert_eq!(
        cli(dir, &["apply", "face", "desk.png"]).status.code(),
        Some(1)
    );
    fs::write(dir.join("art.svg"), make(50)).unwrap();
    let good = check(dir, &args, 0);
    assert!(good["issues"].as_array().unwrap().is_empty());
    assert_ne!(image, fs::read(dir.join("desk.png")).unwrap());
    let patch = fs::read_to_string(dir.join("edit.json")).unwrap();
    assert!(!patch.contains("keep this private"));
    let review = check(
        dir,
        &[
            "sketch",
            "face",
            "--review",
            "edit.json",
            "--samples",
            "words.json",
            "--proof",
            "review.png",
        ],
        0,
    );
    assert_eq!(good["candidate_sha256"], review["sha256"]);
    let applied = check(dir, &["apply", "face", "edit.json"], 0);
    assert_eq!(applied["sha256"], review["sha256"]);
    let accepted = check(
        dir,
        &[
            "sketch",
            "face",
            "--samples",
            "words.json",
            "--proof",
            "accepted.png",
        ],
        0,
    );
    assert_eq!(accepted["sha256"], applied["sha256"]);
    assert_eq!(accepted["image"], good["image"]);
}

#[test]
fn mixed_script_pairs_report_both_runs_and_the_valid_control_survives() {
    let root = project();
    let dir = root.path();
    let svg = sheet(&(ink("AА", 50) + &ink("IІ", 60) + &ink("TТ", 70)));
    fs::write(dir.join("art.svg"), svg).unwrap();
    fs::write(dir.join("kern.json"), r#"{"AІ":-15,"ТA":-12,"TA":-24}"#).unwrap();
    fs::write(dir.join("words.json"), r#"["TA"]"#).unwrap();
    let args = [
        "sketch",
        "face",
        "art.svg",
        "--samples",
        "words.json",
        "--kern",
        "kern.json",
        "--refresh",
        "try.png",
        "--patch",
        "try.json",
    ];
    let report = check(dir, &args, 1);
    let issues = report["issues"].as_array().unwrap();
    assert_eq!(issues.len(), 2);
    assert_eq!(issues[0]["codes"], json!(["U+0041", "U+0406"]));
    assert_eq!(issues[1]["codes"], json!(["U+0422", "U+0041"]));
    assert_eq!(issues[0]["runs"][0]["script"], "Latn");
    assert_eq!(issues[1]["runs"][0]["script"], "Cyrl");
    assert_eq!(issues[0]["runs"][1]["bytes"], json!([1, 3]));
    assert_eq!(report["verified_pairs"], 1);
    assert_eq!(report["image"]["placements"][0]["origins"][1][0], 396);
    assert!(!dir.join("try.json").exists());
    fs::write(dir.join("kern.json"), r#"{"TA":-24}"#).unwrap();
    let result = check(dir, &args, 0);
    assert_eq!(result["image"], report["image"]);
    assert_eq!(
        check(dir, &["apply", "face", "try.json"], 0)["sha256"],
        result["candidate_sha256"]
    );
}

#[test]
fn a_bad_reference_cannot_poison_later_uses_and_refresh_respects_other_files() {
    let root = project();
    let dir = root.path();
    let body = r##"<defs><g id="part"><use href="#absent"/></g></defs>
      <g data-chars="A" data-width="300"><use href="#part"/></g>
      <g data-chars="B" data-width="300"><use href="#part"/></g>
      <g data-chars="C" data-width="300"><rect height="400" width="0"/></g>"##;
    fs::write(
        dir.join("study.svg"),
        sheet(&(body.to_owned() + &ink("D", 50))),
    )
    .unwrap();
    let args = ["sketch", "face", "study.svg", "--refresh", "draft.png"];
    let result = check(dir, &args, 1);
    assert_eq!(result["usable"], 1);
    assert_eq!(result["omitted"], json!(["A", "B", "C"]));
    for i in 0..2 {
        assert!(
            result["issues"][i]["message"]
                .as_str()
                .unwrap()
                .contains("#absent")
        );
    }
    assert_eq!(result["issues"][1]["line"], 3);
    let previous = fs::read(dir.join("draft.png")).unwrap();
    fs::write(dir.join("study.svg"), "<svg>").unwrap();
    assert_eq!(cli(dir, &args).status.code(), Some(1));
    assert_eq!(previous, fs::read(dir.join("draft.png")).unwrap());
    fs::write(dir.join("study.svg"), sheet(&ink("D", 50))).unwrap();
    fs::write(dir.join("draft.png"), "someone else's draft").unwrap();
    assert_eq!(cli(dir, &args).status.code(), Some(1));
    assert_eq!(
        fs::read_to_string(dir.join("draft.png")).unwrap(),
        "someone else's draft"
    );
}

#[test]
fn hiding_a_decoration_preserves_positions_and_never_alters_the_patch() {
    let root = project();
    let dir = root.path();
    let body = r##"<defs><circle id="dot" cx="100" cy="150" r="40"/></defs>
      <g data-chars="i" data-width="200"><rect x="50" y="300" width="100" height="400"/><use href="#dot"/></g>
      <g data-chars="." data-width="200"><use href="#dot" y="500"/></g>"##;
    fs::write(dir.join("art.svg"), sheet(body)).unwrap();
    fs::write(dir.join("labels.json"), r#"["i.i"]"#).unwrap();
    let args = [
        "sketch",
        "face",
        "art.svg",
        "--samples",
        "labels.json",
        "--refresh",
        "see.png",
    ];
    let with = check(
        dir,
        &[&args[..], &["--hide", "dot", "--patch", "a.patch"]].concat(),
        0,
    );
    let without = check(dir, &[&args[..], &["--patch", "b.patch"]].concat(), 0);
    assert_eq!(with["image"]["without_parts"], 2);
    assert_eq!(with["image"]["blank_without_parts"], ".");
    assert_eq!(with["image"]["placements"], without["image"]["placements"]);
    assert_eq!(
        fs::read(dir.join("a.patch")).unwrap(),
        fs::read(dir.join("b.patch")).unwrap()
    );
}
