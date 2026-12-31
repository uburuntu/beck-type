use super::{Request, draft, propose, propose_set, redraw, spacing};
use crate::{apply, build, read, revision::preview};
use serde_json::{Value, json};
use std::{fs, path::Path};

// Mix literal characters and escapes. Keep this source far enough from
// canonical JSON that a parse and re-serialize would be visible.
fn shared(dir: &Path) -> String {
    let path = dir.join("outline.json");
    let data = fs::read_to_string(&path)
        .unwrap()
        .replace(r#""0": "zero.svg""#, r#""O\u041E0"  :   "zero.svg""#)
        .replace(
            r#""space": 220,"#,
            r#""space": 220, "kern": { "AO"   :    -14, "AA": -15 },"#,
        )
        .replace('\n', "\r\n");
    fs::write(path, &data).unwrap();
    data
}

fn batch(dir: &Path) -> Vec<u8> {
    let a = redraw(dir, 'A').unwrap().svg.replace("419", "420");
    let zero = read(dir, "diamond.svg").unwrap();
    let edits = propose_set(
        dir,
        &[
            Request::Detach('0', &zero),
            Request::Redraw("A", a.as_bytes()),
        ],
        Some(br#"{"AO":-21}"#),
    )
    .unwrap();
    serde_json::to_vec(&edits).unwrap()
}

#[test]
fn new_page_and_existing_drawing_and_kerning_arrive_together() {
    let (_owner, dir) = draft();
    let initial = shared(&dir);
    build(&dir).unwrap();
    let art = dir.join("art");
    fs::write(art.join("U0030.svg"), b"an artist's unused sketch").unwrap();
    let old = read(&art, "zero.svg").unwrap();
    let patch = batch(&dir);
    let trial = preview(&dir, &patch).unwrap();
    assert_eq!(trial.edited.into_iter().collect::<String>(), "0A");
    assert_eq!(trial.pairs["AO"].before, Some(-14));
    assert_eq!(trial.protected, 3);
    assert_eq!(read(&dir, "outline.json").unwrap(), initial.as_bytes());
    assert!(!art.join("u0030-2.svg").exists());
    let files: Value = serde_json::from_slice(&trial.source).unwrap();
    let after = apply(&dir, &patch).unwrap();
    assert_eq!(after["sha256"], build(&dir).unwrap()["sha256"]);
    assert_eq!(trial.font, read(&dir, "Flare.ttf").unwrap());
    assert_eq!(
        files["outline.json"],
        initial.replace("-14", "-21").replace(
            r#""O\u041E0"  :   "zero.svg""#,
            r#""O\u041E"  :   "zero.svg", "0"  :   "u0030-2.svg""#,
        )
    );
    for name in ["outline.json", "art/A.svg", "art/u0030-2.svg"] {
        assert_eq!(files[name], fs::read_to_string(dir.join(name)).unwrap());
    }
    assert_eq!(
        read(&art, "U0030.svg").unwrap(),
        b"an artist's unused sketch"
    );
    assert_eq!(redraw(&dir, 'О').unwrap().group, "OО");
    assert_eq!(redraw(&dir, '0').unwrap().group, "0");
    assert_eq!(redraw(&dir, 'O').unwrap().svg.as_bytes(), old);
    assert_eq!(
        redraw(&dir, '0').unwrap().svg.as_bytes(),
        read(&dir, "diamond.svg").unwrap()
    );
    let stale = propose(&dir, "OО0", &old).err().unwrap();
    assert!(stale.contains("U+0030") && stale.contains("U+041E") && !stale.contains("--detach"));
    assert!(apply(&dir, &patch).unwrap_err().contains("conflict"));
}

#[test]
fn failed_font_install_reverts_pages_and_manifest() {
    let (_owner, dir) = draft();
    let manifest = shared(&dir);
    let a = read(&dir, "art/A.svg").unwrap();
    let zero = read(&dir, "art/zero.svg").unwrap();
    let patch = batch(&dir);
    fs::create_dir(dir.join("Flare.ttf")).unwrap();
    assert!(
        apply(&dir, &patch)
            .unwrap_err()
            .contains("cannot replace Flare.ttf")
    );
    assert!(!dir.join("art/u0030.svg").exists());
    assert_eq!(read(&dir, "outline.json").unwrap(), manifest.as_bytes());
    assert_eq!(read(&dir, "art/A.svg").unwrap(), a);
    assert_eq!(read(&dir, "art/zero.svg").unwrap(), zero);
    assert_eq!(fs::read_dir(dir.join("art")).unwrap().count(), 2);
}

#[test]
fn protect_unmapped_work_and_reject_stale_or_inconsistent_parts() {
    let (_owner, dir) = draft();
    let manifest = shared(&dir);
    build(&dir).unwrap();
    let font = read(&dir, "Flare.ttf").unwrap();
    let a = read(&dir, "art/A.svg").unwrap();
    let patch = batch(&dir);
    let data: Value = serde_json::from_slice(&patch).unwrap();
    let mut wrong = data.clone();
    wrong[0]["file"] = json!("elsewhere.svg");
    let mut stale = data.clone();
    stale[2]["edits"]["AO"]["before"] = json!(-41);
    for error in [
        wrong,
        stale,
        json!([data[0], data[0]]),
        json!([data[0], data[2], data[2]]),
    ] {
        assert!(apply(&dir, error.to_string().as_bytes()).is_err());
    }
    fs::write(dir.join("art/u0030.svg"), "new hand edit").unwrap();
    assert!(apply(&dir, &patch).unwrap_err().contains("conflict"));
    assert_eq!(read(&dir, "art/u0030.svg").unwrap(), b"new hand edit");
    let fresh = batch(&dir);
    fs::write(dir.join("art/zero.svg"), "<!--manual revision-->").unwrap();
    assert!(apply(&dir, &fresh).unwrap_err().contains("conflict"));
    assert_eq!(
        read(&dir, "art/zero.svg").unwrap(),
        b"<!--manual revision-->"
    );
    assert!(!dir.join("art/u0030-2.svg").exists());
    assert_eq!(read(&dir, "art/A.svg").unwrap(), a);
    assert_eq!(read(&dir, "outline.json").unwrap(), manifest.as_bytes());
    assert_eq!(read(&dir, "Flare.ttf").unwrap(), font);
}

#[test]
fn multiple_new_members_have_stable_order_and_keep_the_donor() {
    let (_owner, dir) = draft();
    shared(&dir);
    let page = read(&dir, "art/zero.svg").unwrap();
    let detach = |c| Request::Detach(c, &page);
    let mut patches = propose_set(&dir, &[detach('0'), detach('О')], None).unwrap();
    let first = serde_json::to_vec(&patches).unwrap();
    patches.reverse();
    let other = serde_json::to_vec(&patches).unwrap();
    let trial = preview(&dir, &first).unwrap();
    assert_eq!(trial.report(), preview(&dir, &other).unwrap().report());
    assert_eq!(build(&dir).unwrap()["sha256"], trial.report()["sha256"]);
    for requests in [
        vec![detach('A')],
        vec![detach('0'), detach('0')],
        vec![detach('0'), detach('О'), detach('O')],
        vec![detach('0'), Request::Redraw("OО0", &page)],
    ] {
        assert!(propose_set(&dir, &requests, None).is_err());
    }
    let wrong_width = read(&dir, "art/A.svg").unwrap();
    assert!(propose_set(&dir, &[Request::Detach('0', &wrong_width)], None).is_err());
    apply(&dir, &other).unwrap();
    for c in ['O', 'О', '0'] {
        assert_eq!(redraw(&dir, c).unwrap().group, c.to_string());
    }
}

#[test]
fn spacing_only_reviews_characters_it_can_display() {
    let (_owner, dir) = draft();
    let original = shared(&dir);
    fs::write(
        dir.join("outline.json"),
        original.replace("O\\u041E0", "OՕ0"),
    )
    .unwrap();
    let page = read(&dir, "diamond.svg").unwrap();
    let items = propose_set(&dir, &[Request::Detach('Օ', &page)], None).unwrap();
    let patch = serde_json::to_vec(&items).unwrap();
    assert!(
        spacing::review(&dir, Some(br#"["AA"]"#), &patch)
            .unwrap_err()
            .contains("U+0555")
    );
}
