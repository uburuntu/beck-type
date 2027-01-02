use super::*;
use crate::{apply, outline, revision};
use serde_json::{Value, json};
use std::path::PathBuf;

const FIRST: &str = r##"<svg xmlns="http://www.w3.org/2000/svg" data-em="200" data-baseline="140">
  <title>Lanterns</title>
  <defs>
    <rect id="body" x="10" width="100" height="140"/>
    <g id="glass"><use href="#body"/><rect x="30" y="40" width="60" height="80" fill="white"/></g>
  </defs>
  <g id="board"><line x1="0" x2="600" y1="140" y2="140" stroke="red"/></g>
  <g id="art">
    <g data-char="OО0" data-width="120" transform="translate(20 10)"><use href="#glass"/></g>
    <g data-char="I" data-width="120" transform="translate(220 10)"><rect width="40" height="140" x="40"/></g>
  </g>
</svg>"##;

fn project_dir() -> (tempfile::TempDir, PathBuf) {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path().join("lamps");
    outline::init_empty(&dir, "Paper Lantern").unwrap();
    (root, dir)
}

fn first(dir: &Path) -> Vec<u8> {
    serde_json::to_vec(
        &propose(
            dir,
            FIRST,
            None,
            Some("white"),
            Some("0"),
            Some(br#"{"OI":-10}"#),
        )
        .unwrap(),
    )
    .unwrap()
}

fn revise(dir: &Path, new: &str, prev: &str) -> Check<Vec<u8>> {
    propose(dir, new, Some(prev.as_bytes()), None, None, None)
        .map(|items| serde_json::to_vec(&items).unwrap())
}

fn read(dir: &Path, name: &str) -> String {
    fs::read_to_string(dir.join(name)).unwrap()
}

#[test]
fn local_coordinates_and_nested_parts() {
    let page = outline::Page {
        top: -50,
        height: 800,
        baseline: 700,
    };
    let draw = |s: &str| prepare::sheet(page, s, Some("white"));
    let pages = draw(FIRST).unwrap();
    let ring = &pages["OО0"];
    assert_eq!(ring.parts, ["body", "glass"]);
    assert!(pages["I"].parts.is_empty());
    assert_eq!(
        (ring.page.advance, ring.page.left, ring.page.contours),
        (600, 50, 2)
    );
    let moved = FIRST.replace("translate(20 10)", "translate(-24000 16940)");
    assert_eq!(draw(&moved).unwrap()["OО0"].page.svg, ring.page.svg);
    let moved = FIRST.replace("<use href=\"#glass\"", "<use x=\"-1\" href=\"#glass\"");
    assert_eq!(draw(&moved).unwrap()["OО0"].page.left, 45);
    for (what, substitution) in [
        ("data-em=\"200\"", "data-em=\"2000\""),
        ("data-em=\"200\"", "data-em=\"0\""),
        ("data-char=\"OО0\"", "data-char=\"OO0\""),
        ("data-char=\"OО0\"", "data-char=\"OОI\""),
        ("data-char=\"OО0\"", "data-char=\" \""),
        ("data-char=\"OО0\"", "data-char=\"O\" data-chars=\"О\""),
        ("data-width=\"120\"", "data-advance=\"120.1\""),
        ("data-width=\"120\"", ""),
        ("data-width=\"120\"", "data-width=\"inf\""),
        ("<line ", "<line data-chars=\"A\" "),
        ("translate(20 10)", "scale(2)"),
        ("<g id=\"art\">", "<g id=\"art\" transform=\"scale(2)\">"),
        ("<g id=\"art\">", "<g id=\"art\"><path d=\"M0 0H10V10Z\"/>"),
        ("<title>", "<title onclick=\"foo()\">"),
    ] {
        assert!(
            draw(&FIRST.replace(what, substitution)).is_err(),
            "{what} -> {substitution}"
        );
    }
}

#[test]
fn batch_is_bound_to_the_whole_sheet_and_its_originals() {
    let (_root, dir) = project_dir();
    let data = first(&dir);
    let original: Value = serde_json::from_slice(&data).unwrap();
    let mut edits = original.clone();
    edits.as_array_mut().unwrap().remove(1);
    assert!(
        revision::preview(&dir, edits.to_string().as_bytes())
            .err()
            .unwrap()
            .contains("missing drawing")
    );
    let mut edits = original.clone();
    edits.as_array_mut().unwrap().push(original[0].clone());
    assert!(apply(&dir, edits.to_string().as_bytes()).is_err());
    let mut edits = original.clone();
    edits[0]["sheet"] = json!(FIRST.replace("x=\"10\"", "x=\"9\""));
    assert!(
        apply(&dir, edits.to_string().as_bytes())
            .unwrap_err()
            .contains("does not match")
    );
    assert!(
        original
            .as_array()
            .unwrap()
            .iter()
            .any(|e| e["tabular"] == "0")
    );
    assert!(!dir.join("art/sheet.svg").exists());
    fs::write(dir.join("art/SHEET.svg"), "mine").unwrap();
    assert!(apply(&dir, &data).unwrap_err().contains("occupied"));
    assert_eq!(read(&dir, "art/SHEET.svg"), "mine");
}

#[test]
fn first_proof_and_revisions_use_the_same_font_as_apply() {
    let (_root, dir) = project_dir();
    let data = first(&dir);
    let samples = br#"["</script><p>hello</p>","OI"]"#;
    let proof = review(&dir, Some(&data), Some(samples)).unwrap();
    assert!(proof.report["original_sha256"].is_null());
    assert!(
        proof.report["groups"]
            .as_array()
            .unwrap()
            .iter()
            .all(|g| g["change"] == "added")
    );
    assert!(!proof.report.to_string().contains("hello"));
    assert!(!proof.html.contains("<p>hello"));
    assert!(proof.html.contains("hello"));
    assert!(!dir.join("art/sheet.svg").exists());
    apply(&dir, &data).unwrap();
    assert_eq!(original(&dir).unwrap(), FIRST);
    assert_eq!(
        proof.report["sha256"],
        digest(&fs::read(dir.join("PaperLantern.ttf")).unwrap())
    );
    let donor = outline::redraw(&dir, 'O').unwrap();
    let extra = r##"<g data-char="О" data-width="120"><use href="#body"/></g>
    <g data-char="0" data-width="120"><use href="#glass"/></g>"##;
    let second = FIRST
        .replace("OО0", "O")
        .replace("<g id=\"art\">", &format!("<g id=\"art\">{extra}"));
    let data = revise(&dir, &second, FIRST).unwrap();
    let after = review(&dir, Some(&data), None).unwrap().report;
    assert_eq!(after["original_sha256"], proof.report["sha256"]);
    let detached: Vec<_> = after["groups"]
        .as_array()
        .unwrap()
        .iter()
        .filter(|g| g["change"] == "detached")
        .map(|g| &g["group"])
        .collect();
    assert_eq!(detached.len(), 2);
    apply(&dir, &data).unwrap();
    assert_eq!(original(&dir).unwrap(), second);
    assert_eq!(outline::redraw(&dir, 'O').unwrap().svg, donor.svg);
    let accepted = review(&dir, None, None).unwrap().report;
    assert_eq!(after["sha256"], accepted["sha256"]);
    assert_ne!(proof.report["sha256"], after["sha256"]);
    assert!(read(&dir, "outline.json").contains("\"OI\""));
    assert!(apply(&dir, &data).is_err());
}

#[test]
fn keep_hand_edits_and_honor_stale_checks_even_after_layout_only_changes() {
    let (_root, dir) = project_dir();
    apply(&dir, &first(&dir)).unwrap();
    let before = outline::redraw(&dir, 'I').unwrap();
    let file = dir.join("art").join(&before.file);
    let hand = before.svg.replace("</svg>", "<!-- mine --></svg>");
    assert_ne!(hand, before.svg);
    let next = FIRST.replace("x=\"10\"", "x=\"12\"");
    let stale = revise(&dir, &next, FIRST).unwrap();
    fs::write(&file, &hand).unwrap();
    assert!(apply(&dir, &stale).is_err());
    assert_eq!(original(&dir).unwrap(), FIRST);
    let conflict = FIRST.replace("x=\"40\"", "x=\"45\"");
    assert!(
        revise(&dir, &conflict, FIRST)
            .unwrap_err()
            .contains("separate drawing")
    );
    assert!(revise(&dir, &next, &format!("{FIRST}\n")).is_err());
    assert!(propose(&dir, &next, None, None, None, None).is_err());
    assert!(
        propose(
            &dir,
            &next,
            Some(FIRST.as_bytes()),
            Some("black"),
            None,
            None
        )
        .is_err()
    );
    let data = revise(&dir, &next, FIRST).unwrap();
    let proof = review(&dir, Some(&data), None).unwrap().report;
    assert_eq!(proof["groups"][0]["change"], "independent");
    assert_eq!(proof["groups"][1]["change"], "redrawn");
    apply(&dir, &data).unwrap();
    let moved = next.replace("220 10", "800 90");
    apply(&dir, &revise(&dir, &moved, &next).unwrap()).unwrap();
    assert_eq!(read(&dir, &format!("art/{}", before.file)), hand);
    assert!(revise(&dir, &moved, &moved).is_err());
    fs::write(dir.join("art/sheet.svg"), &next).unwrap();
    assert!(
        original(&dir)
            .unwrap_err()
            .contains("art/sheet.svg changed")
    );
}

#[test]
fn never_drop_a_panel_or_change_the_approved_advance() {
    let (_root, dir) = project_dir();
    apply(&dir, &first(&dir)).unwrap();
    for next in [
        FIRST.replace("OО0", "O"),
        FIRST.replace("OО0", "ОO0"),
        FIRST.replace("120", "160"),
        FIRST.replace("OО0", "OОQ0"),
        FIRST.replace("OО0", "QOО0"),
    ] {
        assert!(revise(&dir, &next, FIRST).is_err());
    }
    let split = outline::redraw(&dir, 'I').unwrap();
    let changes =
        outline::propose_set(&dir, &[Request::Detach('О', split.svg.as_bytes())], None).unwrap();
    apply(&dir, &serde_json::to_vec(&changes).unwrap()).unwrap();
    let new = FIRST.replace("x=\"40\"", "x=\"45\"");
    apply(&dir, &revise(&dir, &new, FIRST).unwrap()).unwrap();
    assert_eq!(outline::redraw(&dir, 'О').unwrap().svg, split.svg);
    assert!(revise(&dir, &new.replace("x=\"10\"", "x=\"12\""), &new).is_err());
}

#[test]
fn failed_install_does_not_claim_any_pages_or_settings() {
    let (_root, dir) = project_dir();
    let data = first(&dir);
    let settings = read(&dir, "project.json");
    let manifest = read(&dir, "outline.json");
    fs::create_dir(dir.join("PaperLantern.ttf")).unwrap();
    assert!(apply(&dir, &data).is_err());
    assert_eq!(read(&dir, "project.json"), settings);
    assert_eq!(read(&dir, "outline.json"), manifest);
    assert_eq!(fs::read_dir(dir.join("art")).unwrap().count(), 1);
}

#[test]
fn board_sees_ink_outside_the_page_before_a_font_can_build() {
    let (_root, dir) = project_dir();
    let master = FIRST.replace(
        r#"<rect width="40" height="140" x="40"/>"#,
        r#"<path transform="translate(40 -14)" fill="none" stroke="black" stroke-width="4" stroke-linecap="round" d="M0 0V166"/>"#,
    );
    let settings = read(&dir, "outline.json");
    let board = prepare::board(&dir, Some(&master), Some("white")).unwrap();
    let panels = &board.report["panels"];
    assert_eq!(panels[0]["parts"], json!(["body", "glass"]));
    assert_eq!(panels[0]["bounds"], json!([50., 0., 550., 700.]));
    assert_eq!(panels[1]["outside"], json!(["top", "bottom"]));
    assert_eq!(board.report["suggested_page"], json!([-80, 770]));
    assert_eq!(
        board.report["sheet_sha256"],
        crate::digest(master.as_bytes())
    );
    assert!(board.html.contains(r#""ink":false"#));
    assert!(!board.html.contains("@@DATA@@"));
    assert!(!board.report.to_string().contains("layers"));
    assert!(propose(&dir, &master, None, Some("white"), None, None).is_err());
    assert_eq!(settings, read(&dir, "outline.json"));
    assert!(!dir.join("PaperLantern.ttf").exists());
    assert!(original(&dir).is_err());
    assert!(prepare::board(&dir, None, None).is_err());
}

#[test]
fn board_keeps_the_original_masters_erasers_and_verifies_the_notice() {
    let (_root, dir) = project_dir();
    let initial = prepare::board(&dir, Some(FIRST), Some("white")).unwrap();
    apply(&dir, &first(&dir)).unwrap();
    let accepted = prepare::board(&dir, None, None).unwrap();
    assert_eq!(accepted.html, initial.html);
    assert_eq!(accepted.report["suggested_page"], json!([-50, 750]));
    fs::write(dir.join("RIGHTS.txt"), "</script>").unwrap();
    assert!(
        prepare::board(&dir, None, None)
            .err()
            .unwrap()
            .contains("notice")
    );
}

#[test]
fn cache_reuses_only_equal_local_artwork_and_retains_current_part_names() {
    let page = outline::Page {
        top: -50,
        height: 800,
        baseline: 700,
    };
    let mut cache = prepare::PageCache::default();
    let mut load = |s: &str, cutout| cache.sheet(page, s, cutout).unwrap();
    let before = load(FIRST, Some("white"));
    let renamed = FIRST.replace("body", "shell");
    let linked = load(&renamed, Some("white"));
    assert_eq!(linked["OО0"].parts, ["glass", "shell"]);
    assert_eq!(before["OО0"].page.svg, linked["OО0"].page.svg);
    for (change, cut) in [
        (renamed.replace("x=\"10\"", "x=\"5\""), Some("white")),
        (renamed.replace("120", "130"), Some("white")),
        (
            renamed.replace("<use href=\"#glass\"", "<use x=\"1\" href=\"#glass\""),
            Some("white"),
        ),
        (renamed.replace("white", "black"), None),
    ] {
        let hot = load(&change, cut);
        let cold = prepare::sheet(page, &change, cut).unwrap();
        assert_ne!(hot["OО0"].page.svg, before["OО0"].page.svg);
        assert_eq!(hot["OО0"].page.svg, cold["OО0"].page.svg);
    }
}

#[test]
fn extend_without_copying_then_redraw_and_detach() {
    let (_root, dir) = project_dir();
    apply(&dir, &first(&dir)).unwrap();
    let old = outline::redraw(&dir, '0').unwrap();
    let next = FIRST
        .replace("OО0", "OО0Q")
        .replace("data-char=\"I\"", "data-char=\"IІ\"");
    let edits = propose(&dir, &next, Some(FIRST.as_bytes()), None, Some("Q"), None).unwrap();
    let data = serde_json::to_vec(&edits).unwrap();
    let mut missing = json!(edits);
    missing.as_array_mut().unwrap().pop();
    assert!(
        revision::preview(&dir, missing.to_string().as_bytes())
            .err()
            .unwrap()
            .contains("missing extension")
    );
    let mut tampered = json!(edits);
    tampered.as_array_mut().unwrap().last_mut().unwrap()["extra"] = json!("X");
    assert!(revision::preview(&dir, tampered.to_string().as_bytes()).is_err());
    let single = json!(edits)[1].clone();
    assert!(revision::preview(&dir, single.to_string().as_bytes()).is_err());
    let sample = "[\"ОІ\",\"QI\",\"OІ!\"]".as_bytes();
    let page = review(&dir, Some(&data), Some(sample)).unwrap();
    let current = &page.report["samples"];
    assert_eq!(page.report["previous_samples"]["supported"], 0);
    assert_eq!(current["supported"], 2);
    assert_eq!(current["missing"], json!(["U+0021"]));
    assert_eq!(current["lines"][2]["gaps"][0]["bytes"], json!([3, 4]));
    assert_eq!(page.report["groups"][0]["change"], "extended");
    assert_eq!(page.report["groups"][0]["extra"], "І");
    let preview = revision::preview(&dir, &data).unwrap();
    assert_eq!(preview.edited, BTreeSet::from(['І', 'Q']));
    assert_eq!(preview.protected, 5);
    let spacing =
        outline::spacing::clearance(&dir, "[\"ОІ\",\"QI\"]".as_bytes(), Some(&data)).unwrap();
    assert_eq!(spacing.baseline_additions, "QІ");
    assert_eq!(spacing.concerns, 0);
    let approval = apply(&dir, &data).unwrap();
    assert_eq!(approval["sha256"], page.report["sha256"]);
    assert!(apply(&dir, &data).is_err());
    let mapped = outline::redraw(&dir, 'Q').unwrap();
    assert_eq!(mapped.group, "OО0Q");
    assert_eq!((mapped.file, mapped.svg.clone()), (old.file, old.svg));
    assert!(!dir.join("art/u0051.svg").exists());
    assert!(crate::project(&dir).unwrap().tabular.contains('Q'));
    assert!(crate::project(&dir).unwrap().required.contains('І'));
    let again = next.replace("x=\"40\"", "x=\"42\"");
    let redraw = revise(&dir, &again, &next).unwrap();
    assert_eq!(
        revision::preview(&dir, &redraw).unwrap().edited,
        BTreeSet::from(['I', 'І'])
    );
    apply(&dir, &redraw).unwrap();
    let detach =
        outline::propose_set(&dir, &[Request::Detach('Q', mapped.svg.as_bytes())], None).unwrap();
    apply(&dir, &serde_json::to_vec(&detach).unwrap()).unwrap();
    assert_eq!(outline::redraw(&dir, 'O').unwrap().group, "OО0");
    assert_eq!(outline::redraw(&dir, 'Q').unwrap().group, "Q");
}

#[test]
fn extending_a_changed_part_preserves_independent_neighbors() {
    let (_root, dir) = project_dir();
    apply(&dir, &first(&dir)).unwrap();
    let loose = outline::redraw(&dir, 'I').unwrap();
    let file = dir.join("art").join(&loose.file);
    let hand = format!("{}\r\n", loose.svg);
    fs::write(&file, &hand).unwrap();
    assert!(
        revise(
            &dir,
            &FIRST.replace("data-char=\"I\"", "data-char=\"IІ\""),
            FIRST
        )
        .is_err()
    );
    let joined = FIRST.replace("OО0", "OО0Ο").replace("x=\"10\"", "x=\"12\"");
    let data = revise(&dir, &joined, FIRST).unwrap();
    let result = review(&dir, Some(&data), None).unwrap();
    assert_eq!(result.report["groups"][1]["change"], "redrawn");
    assert_eq!(result.report["groups"][1]["extra"], "Ο");
    let mut edits = json!(serde_json::from_slice::<Value>(&data).unwrap());
    edits
        .as_array_mut()
        .unwrap()
        .retain(|v| v.get("group").is_none());
    assert!(revision::preview(&dir, edits.to_string().as_bytes()).is_err());
    apply(&dir, &data).unwrap();
    assert_eq!(fs::read_to_string(file).unwrap(), hand);
    let kit = outline::handoff::pack(&dir).unwrap();
    let (copy, edits) = super::editable(&dir).unwrap();
    assert_eq!(copy, joined);
    assert_eq!(edits.independent, ["I"]);
    assert!(edits.outside_sheet.is_empty());
    let board = outline::prepare::board(&dir, None, None).unwrap();
    assert_eq!(board.report["independent"], kit.report["independent"]);
    assert_eq!(kit.report["independent"], json!(["I"]));
    assert_eq!(kit.report["regenerated"], 1);
}

#[test]
fn loose_group_can_grow_without_a_new_file() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path().join("loose");
    outline::init(&dir, "Flare").unwrap();
    let manifest = read(&dir, "outline.json").replace("\"A\"", "\"\\u0041\"");
    fs::write(dir.join("outline.json"), manifest).unwrap();
    let share =
        |from: &str, extra: &str| outline::propose_set(&dir, &[Request::Share(from, extra)], None);
    for (group, new) in [
        ("A", "A"),
        ("A", ""),
        ("Q", "А"),
        ("A", "0"),
        ("A", "\t"),
        ("A", "АА"),
    ] {
        assert!(share(group, new).is_err(), "{group} to {new:?}");
    }
    let edits = share("A", "АΑ").unwrap();
    let data = serde_json::to_vec(&edits).unwrap();
    let trial = revision::preview(&dir, &data).unwrap();
    let replacement: Value = serde_json::from_slice(&trial.source).unwrap();
    assert!(
        replacement["outline.json"]
            .as_str()
            .unwrap()
            .contains("\\u0041АΑ")
    );
    assert!(replacement["project.json"].is_string());
    assert_eq!(trial.protected, 3);
    apply(&dir, &data).unwrap();
    assert_eq!(outline::redraw(&dir, 'Α').unwrap().file, "A.svg");
    assert_eq!(outline::redraw(&dir, 'А').unwrap().group, "AАΑ");
    assert!(share("A", "B").is_err());
    assert_eq!(read(&dir, "art/A.svg"), include_str!("../A.svg"));
}

#[test]
fn board_measures_each_horizontal_edge_before_subtracting_cutters() {
    let (_root, dir) = project_dir();
    let svg = r#"<svg xmlns="http://www.w3.org/2000/svg">
        <g data-chars="P" data-width="240"><rect x="60" y="40" width="320" height="620"/></g>
        <g data-chars="Q" data-width="240" transform="translate(500 0)">
          <rect x="-20" y="40" width="160" height="620"/>
        </g></svg>"#;
    let report = prepare::board(&dir, Some(svg), None).unwrap().report;
    let panels = &report["panels"];
    assert_eq!(panels[0]["outside"], json!(["right"]));
    assert_eq!(panels[0]["excess"], json!({"right":140.0}));
    assert_eq!(panels[1]["outside"], json!(["left"]));
    assert_eq!(panels[1]["excess"], json!({"left":20.0}));
    assert!(
        propose(&dir, svg, None, None, None, None)
            .err()
            .unwrap()
            .contains("right by 140")
    );
    let trimmed = svg.replace("</g>", r#"<rect x="230" width="200" height="700" fill="white"/><rect x="-30" width="40" height="700" fill="white"/></g>"#);
    let proposal = propose(&dir, &trimmed, None, Some("white"), None, None).unwrap();
    apply(&dir, &serde_json::to_vec(&proposal).unwrap()).unwrap();
    assert_eq!(
        prepare::board(&dir, None, None).unwrap().report["panels"],
        *panels
    );
}

#[test]
fn sheet_bytes_and_group_count_are_independent_of_mapping_count() {
    let mut chars = ('\u{4e00}'..).take(514);
    let mut svg = String::from(r#"<svg xmlns="http://www.w3.org/2000/svg"><g id="art">"#);
    for i in 0..512 {
        let group: String = chars.by_ref().take(if i == 0 { 2 } else { 1 }).collect();
        svg.push_str(&format!(
            r#"<g data-char="{group}" data-width="400"><rect x="30" width="200" height="500"/></g>"#
        ));
    }
    let last = chars.next().unwrap();
    let mut extra = svg.clone();
    extra.push_str(&format!(r#"<g data-chars="{last}"/></g></svg>"#));
    assert!(
        prepare::membership(&extra)
            .unwrap_err()
            .contains("found 513")
    );
    svg.push_str("</g></svg>");
    svg.push_str(&" ".repeat(256 * 1024 - svg.len()));
    let ok = prepare::membership(&svg).unwrap();
    assert_eq!(ok.len(), 512);
    assert_eq!(ok.iter().flat_map(|key| key.chars()).count(), 513);
    svg.push(' ');
    let message = prepare::membership(&svg).unwrap_err();
    assert!(message.contains("262145") && message.contains("262144"));
}
