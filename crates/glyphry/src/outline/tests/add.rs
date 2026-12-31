use super::{Request::*, draft, propose_set, redraw, spacing};
use crate::{apply, build, read, revision::preview, writer};
use serde_json::{Value, json};
use std::{fs, path::Path};

fn save(dir: &Path) -> Vec<u8> {
    let zero = read(dir, "art/zero.svg").unwrap();
    let a = read(dir, "art/A.svg").unwrap();
    let items = propose_set(
        dir,
        &[Add("OО1", &zero), Add(":", &a), Tabular("1")],
        Some(br#"{"AO":-15}"#),
    )
    .unwrap();
    serde_json::to_vec(&items).unwrap()
}

#[test]
fn shared_addition_can_be_refit_then_split_on_a_later_visit() {
    let (_owner, dir) = draft();
    let before = fs::read_to_string(dir.join("project.json"))
        .unwrap()
        .replace(
            "  \"required\": \" \",\n  \"tabular\": \"\"",
            "  \"required\"  :  \"\\u0020\\u0041\"",
        )
        .replace('\n', "\r\n");
    assert!(!before.contains("tabular"));
    fs::write(dir.join("project.json"), &before).unwrap();
    let old = fs::read_to_string(dir.join("outline.json"))
        .unwrap()
        .replace("\"0\": ", "\"\\u0030\"  :    ")
        .replace('\n', "\r\n");
    fs::write(dir.join("outline.json"), &old).unwrap();
    let patch = save(&dir);
    let trial = preview(&dir, &patch).unwrap();
    assert_eq!(trial.protected, 3);
    assert_eq!(trial.edited.iter().collect::<String>(), "1:OО");
    assert_eq!(trial.pairs["AO"].after, Some(-15));
    assert_eq!(
        fs::read_to_string(dir.join("project.json")).unwrap(),
        before
    );
    assert_eq!(fs::read_to_string(dir.join("outline.json")).unwrap(), old);
    let files: Value = serde_json::from_slice(&trial.source).unwrap();
    assert_eq!(
        files["project.json"],
        before.replace(r#"\u0041""#, "\\u0041:OО1\",\r\n  \"tabular\": \"1\"")
    );
    let revised = files["outline.json"].as_str().unwrap();
    assert!(
        revised.contains(
            r#""\u0030"  :    "zero.svg", ":"  :    "u003A.svg", "OО1"  :    "u004F.svg""#
        )
    );
    assert!(!revised.replace("\r\n", "").contains('\n'));
    let mut order: Vec<Value> = serde_json::from_slice(&patch).unwrap();
    order.reverse();
    assert_eq!(
        preview(&dir, &serde_json::to_vec(&order).unwrap())
            .unwrap()
            .source,
        trial.source
    );
    assert_eq!(apply(&dir, &patch).unwrap(), trial.report());
    assert_eq!(read(&dir, "Flare.ttf").unwrap(), trial.font);
    assert_eq!(build(&dir).unwrap()["sha256"], trial.report()["sha256"]);
    for (key, value) in files.as_object().unwrap() {
        assert_eq!(
            fs::read_to_string(dir.join(key)).unwrap(),
            value.as_str().unwrap()
        );
    }
    let output = redraw(&dir, '1').unwrap();
    assert_eq!(output.group, "OО1");
    let diamond = read(&dir, "diamond.svg").unwrap();
    let next = propose_set(&dir, &[Detach('1', &diamond)], None).unwrap();
    apply(&dir, &serde_json::to_vec(&next).unwrap()).unwrap();
    assert_eq!(redraw(&dir, '1').unwrap().width, output.width);
    assert_eq!(redraw(&dir, 'О').unwrap().group, "OО");
    assert!(spacing::propose(&dir, br#"{"A1":-1}"#).is_err());
}

#[test]
fn no_existing_edit_or_tabular_loophole_in_new_pages() {
    let (_owner, dir) = draft();
    let zero = read(&dir, "art/zero.svg").unwrap();
    let a = read(&dir, "art/A.svg").unwrap();
    for request in [
        vec![Add("AA", &a)],
        vec![Add("1A", &a)],
        vec![Add("1", &a), Add("11", &zero)],
        vec![Add("1", &a), Tabular("0")],
        vec![Add("1", &a), Tabular("11")],
        vec![Add("1", &a), Add("2", &zero), Tabular("12")],
        vec![Add("1", &a), Tabular("")],
        vec![Add("", &a)],
        vec![Add(" ", &a)],
        vec![Add("\u{200d}", &a)],
        vec![Add("\u{fe0f}", &a)],
    ] {
        assert!(propose_set(&dir, &request, None).is_err());
    }
    assert!(propose_set(&dir, &[Add("1", &a), Tabular("1")], Some(br#"{"A1":-18}"#)).is_err());
    let patch = save(&dir);
    let values: Value = serde_json::from_slice(&patch).unwrap();
    for (key, bad) in [("file", "other.svg"), ("add", "0"), ("tabular", "A")] {
        let mut test = values.clone();
        test[0][key] = json!(bad);
        assert!(apply(&dir, test.to_string().as_bytes()).is_err());
    }
    fs::write(dir.join("art/U004F.svg"), "private sketch").unwrap();
    assert!(apply(&dir, &patch).unwrap_err().contains("conflict"));
    let retry = save(&dir);
    fs::write(
        dir.join("project.json"),
        [&read(&dir, "project.json").unwrap()[..], b"\n"].concat(),
    )
    .unwrap();
    assert!(apply(&dir, &retry).unwrap_err().contains("conflict"));
    assert!(!dir.join("art/u003A.svg").exists());
    assert!(!dir.join("Flare.ttf").exists());
}

#[test]
fn blocked_export_rolls_back_both_manifests_and_each_new_page() {
    let (_owner, dir) = draft();
    let old = read(&dir, "project.json").unwrap();
    let manifest = read(&dir, "outline.json").unwrap();
    let patch = save(&dir);
    fs::create_dir(dir.join("Flare.ttf")).unwrap();
    assert!(
        apply(&dir, &patch)
            .unwrap_err()
            .contains("cannot replace Flare.ttf")
    );
    assert_eq!(read(&dir, "project.json").unwrap(), old);
    assert_eq!(read(&dir, "outline.json").unwrap(), manifest);
    assert_eq!(fs::read_dir(dir.join("art")).unwrap().count(), 2);
    assert!(writer(&dir).is_ok());
}

#[test]
fn lock_survives_settings_replacement() {
    let (_owner, dir) = draft();
    let guard = writer(&dir).unwrap();
    crate::write(&dir, "project.json", &read(&dir, "project.json").unwrap()).unwrap();
    assert!(build(&dir).unwrap_err().contains("another writer"));
    drop(guard);
    assert!(writer(&dir).is_ok());
}

#[test]
fn baseline_shows_the_new_ink_and_detects_a_moved_score() {
    let (_owner, dir) = draft();
    let patch = save(&dir);
    let labels = br#"[{"text":"AO1","guard":true},"AA"]"#;
    let (report, sheet) = spacing::clearance::proof(&dir, labels, Some(&patch)).unwrap();
    assert_eq!(report.baseline_additions, "1:OО");
    assert!(sheet.contains("CURRENT + NEW DRAWINGS"));
    assert_eq!(report.protected_scores_moved, 1);
    let pair = &report.lines[0].pairs[0];
    assert_eq!(pair.current.origin_delta, 640);
    assert_eq!(pair.candidate.unwrap().origin_delta, 625);
    assert_eq!(
        report.candidate_sha256.as_deref(),
        preview(&dir, &patch).unwrap().report()["sha256"].as_str()
    );
    assert!(spacing::clearance(&dir, labels, None).is_err());
    assert!(!dir.join("art/u004F.svg").exists());
}

#[test]
fn shared_tabular_drawing_gets_separate_default_examples_per_script() {
    let (_owner, dir) = draft();
    let a = read(&dir, "art/A.svg").unwrap();
    let items = propose_set(&dir, &[Add("PΡ", &a), Tabular("PΡ")], None).unwrap();
    let data = serde_json::to_vec(&items).unwrap();
    let review = spacing::review(&dir, None, &data).unwrap();
    assert!(review.contains(r#""text":"P""#));
    assert!(review.contains(r#""text":"Ρ""#));
}

#[test]
fn empty_canvas_chooses_the_first_width_and_keeps_it_on_return() {
    let owner = tempfile::tempdir().unwrap();
    let dir = owner.path().join("fresh");
    crate::outline::init_empty(&dir, "First").unwrap();
    assert!(build(&dir).unwrap_err().contains("--add"));
    assert!(redraw(&dir, 'A').is_err());
    let guide = fs::read_to_string(dir.join("README.md")).unwrap();
    let example = guide
        .split_once("```svg\n")
        .unwrap()
        .1
        .split_once("```")
        .unwrap()
        .0;
    let first = propose_set(
        &dir,
        &[
            Add("L", example.as_bytes()),
            Add("A", include_bytes!("../zero.svg")),
        ],
        Some(br#"{"LA":-19}"#),
    )
    .unwrap();
    let patch = serde_json::to_vec(&first).unwrap();
    let page = spacing::review(&dir, Some(br#"["LA"]"#), &patch).unwrap();
    assert!(page.contains(r#""added":"AL""#));
    let trial = preview(&dir, &patch).unwrap();
    assert_eq!(trial.protected, 1);
    assert!(!dir.join("First.ttf").exists());
    assert_eq!(apply(&dir, &patch).unwrap(), trial.report());
    assert_eq!(redraw(&dir, 'A').unwrap().width, 600);
    assert_eq!(redraw(&dir, 'L').unwrap().width, 530);
    assert!(redraw(&dir, '0').is_err());
    assert!(propose_set(&dir, &[Redraw("A", include_bytes!("../A.svg"))], None).is_err());
    assert_eq!(build(&dir).unwrap()["sha256"], trial.report()["sha256"]);
}
