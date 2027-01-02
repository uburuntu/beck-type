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

fn trial(name: &str) -> std::path::PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../outlines")
        .join(name)
}

#[test]
fn shared_drawing_hides_two_contacts_from_the_placement_check() {
    let root = trial("spin");
    let dir = root.join("project");
    let labels = read(&root, "labels.json").unwrap();
    let texts = label::sample_texts(&labels).unwrap();
    let p = project(&dir).unwrap();
    let font = compile(&p, &Source::load(&dir, &p).unwrap()).unwrap();
    for (drawing, count) in [("remix.svg", 2), ("kick.svg", 0)] {
        let patch = serde_json::to_vec(
            &outline::propose(&dir, "TТ", &read(&root, drawing).unwrap()).unwrap(),
        )
        .unwrap();
        let actual = preview(&dir, &patch).unwrap().font;
        assert!(
            crate::compare::placement(&font, &actual, &texts, Default::default())
                .unwrap()
                .matches
        );
        let report = clearance(&dir, &labels, Some(&patch)).unwrap();
        assert_eq!(report.font_sha256, crate::digest(&font));
        assert_eq!(report.candidate_sha256, Some(crate::digest(&actual)));
        assert_eq!(report.concerns, count);
        assert_eq!(report.protected_scores_moved, 0);
        for (i, key, at) in [(0, "LT", 2), (1, "ЬТ", 3)] {
            let pair = &report.lines[i].pairs[at];
            assert_eq!((pair.pair.as_str(), pair.at), (key, [at, at + 1]));
            assert!((pair.current.gap - 50.).abs() < distance::TOUCH);
            assert!(pair.current.concern.is_none());
            assert_eq!(
                pair.candidate.unwrap().concern,
                (count > 0).then_some(clearance::Concern::Touch)
            );
        }
    }
}

#[test]
fn curved_gap_and_intentional_overlaps_survive_a_second_review() {
    use clearance::Concern::*;
    let root = trial("toovo");
    let dir = root.join("project");
    let labels = read(&root, "labels.json").unwrap();
    let report = clearance(&dir, &labels, None).unwrap();
    assert_eq!(report.concerns, 1);
    assert!(report.concern_changes.is_none());
    assert_eq!(report.lines[0].pairs[0].current.concern, Some(Overlap));
    for (n, gap, problem) in [(-142, 2.847, Some(TooClose)), (-89, 46.085, None)] {
        let patch = proposal(&dir, json!({"TO":n}).to_string().as_bytes());
        let r = clearance(&dir, &labels, Some(&patch)).unwrap();
        assert_eq!(r.concerns, usize::from(problem.is_some()));
        let change = r.lines[0].pairs[0].candidate.unwrap();
        assert_eq!(change.concern, problem);
        assert!((change.gap - gap).abs() < 0.002, "{change:?}");
        for line in &r.lines {
            let oo = &line.pairs[1];
            assert!(oo.join);
            let joined = oo.candidate.unwrap();
            assert_eq!(joined.relation, Relation::Overlap);
            assert_eq!(joined.left, joined.right);
            assert_eq!(joined.concern, None);
        }
    }
    let patch = proposal(&dir, br#"{"TO":-89,"OO":null}"#);
    let r = clearance(&dir, &labels, Some(&patch)).unwrap();
    assert_eq!(r.concerns, 1);
    // A scalar issue count alone hides the regression.
    let totals = r.concern_changes.unwrap();
    assert_eq!((totals.introduced, totals.resolved), (1, 1));
    assert_eq!(
        r.lines[0].pairs[0].change,
        Some(clearance::Change::Resolved)
    );
    assert_eq!(
        r.lines[0].pairs[1].change,
        Some(clearance::Change::Introduced)
    );
    assert_eq!(
        r.lines[0].pairs[1].candidate.unwrap().concern,
        Some(OpenedJoin)
    );
}

#[test]
fn overhangs_can_hit_a_distant_letter_and_moving_a_digit_is_separate() {
    let (_owner, dir) = draft();
    let labels = br#"[{"text":"AAA0","guard":true,"joins":["AA"]},"A A"]"#;
    let patch = proposal(&dir, br#"{"AA":-600}"#);
    let r = clearance(&dir, labels, Some(&patch)).unwrap();
    assert_eq!(r.protected_scores_moved, 1);
    assert!(r.lines[0].score_moved);
    assert!(!r.lines[1].score_moved);
    assert!(r.lines[1].pairs.is_empty());
    let hit = r.lines[0]
        .pairs
        .iter()
        .find(|pair| pair.at == [0, 2])
        .unwrap();
    assert!(!hit.join);
    assert!(hit.current.concern.is_none());
    assert_eq!(
        hit.candidate.unwrap().concern,
        Some(clearance::Concern::Overlap)
    );
    let former = read(&dir, "art/A.svg").unwrap();
    fs::write(dir.join("art/A.svg"), [former.as_slice(), b"\n"].concat()).unwrap();
    assert!(
        clearance(&dir, labels, Some(&patch))
            .unwrap_err()
            .contains("conflict")
    );
    assert!(!dir.join("Flare.ttf").exists());
}

#[test]
fn policies_are_local_to_each_label_and_join_keys_must_occur() {
    let (_owner, dir) = draft();
    for joins in [
        json!(["0A"]),
        json!(["AA", "AA"]),
        json!(["A "]),
        json!(["AAA"]),
    ] {
        let data = json!([{"text":"AA 0","joins":joins}]);
        assert!(
            clearance(&dir, data.to_string().as_bytes(), None)
                .unwrap_err()
                .contains("join")
        );
    }
    for bad in [
        br#"[{"text":"AA","min_gap":-1}]"#.as_slice(),
        br#"[{"text":"AA","join":["AA"]}]"#,
    ] {
        assert!(label::sample_texts(bad).is_err());
    }
    let data = br#"["AA",{"text":"AA","min_gap":60},{"text":"AA","joins":["AA"]}]"#;
    let r = clearance(&dir, data, None).unwrap();
    assert_eq!(r.concerns, 2);
    assert_eq!(r.lines[0].pairs[0].current.concern, None);
    assert_eq!(
        r.lines[1].pairs[0].current.concern,
        Some(clearance::Concern::TooClose)
    );
    assert_eq!(
        r.lines[2].pairs[0].current.concern,
        Some(clearance::Concern::OpenedJoin)
    );
}

#[test]
fn clearance_proof_escapes_punctuation_and_handles_a_single_character() {
    let (_owner, dir) = draft();
    let filename = dir.join("outline.json");
    let data = fs::read_to_string(&filename)
        .unwrap()
        .replace("\"A\":", "\"A<&\":");
    fs::write(&filename, data).unwrap();
    let labels = br#"["<&","0"]"#;
    let (report, svg) = clearance::proof(&dir, labels, None).unwrap();
    assert_eq!(report.lines[0].pairs[0].pair, "<&");
    assert!(svg.contains("&lt;&amp;") && svg.contains("No adjacent ink"));
    assert!(!svg.contains("PROPOSED") && !svg.contains("<&") && !svg.contains("NaN"));
}

#[test]
fn review_an_entire_table_including_removals_and_unadjusted_neighbors() {
    use clearance::Pairs;
    let (_root, dir) = draft();
    assert!(Pairs::Kerned.check(&dir, 0, None).unwrap().lines.is_empty());
    apply(&dir, &proposal(&dir, br#"{"AA":-100,"A0":25}"#)).unwrap();
    let changes = proposal(&dir, br#"{"AA":null,"0A":-70}"#);
    let (report, svg) = Pairs::Kerned.proof(&dir, 40, Some(&changes)).unwrap();
    let names: Vec<_> = report
        .lines
        .iter()
        .map(|line| line.pairs[0].pair.as_str())
        .collect();
    assert_eq!(names, ["0A", "A0", "AA"]);
    assert!(svg.contains("Showing 3 of 3 kerned pairs"));
    for (line, delta) in report.lines.iter().zip([-70, 0, 100]) {
        let p = &line.pairs[0];
        assert_eq!(p.at, [0, 1]);
        assert_eq!(
            p.candidate.unwrap().origin_delta - p.current.origin_delta,
            delta
        );
    }
    let full = Pairs::All.check(&dir, 1000, Some(&changes)).unwrap();
    assert_eq!(full.lines.len(), 4);
    let coverage = full.coverage.unwrap();
    assert_eq!(
        (
            coverage.characters,
            coverage.checked,
            coverage.clear_by_bounds
        ),
        (2, 4, 0)
    );
    for line in full.lines {
        let p = &line.pairs[0];
        let sample = serde_json::to_vec(&json!([{"text":p.pair,"min_gap":1000}])).unwrap();
        let solo = clearance(&dir, &sample, Some(&changes)).unwrap();
        assert_eq!(json!(line.pairs), json!(solo.lines[0].pairs));
    }
    apply(&dir, &changes).unwrap();
    assert!(Pairs::All.proof(&dir, 10, Some(&changes)).is_err());
}

#[test]
fn pairs_include_unadjusted_ink_that_only_moves_in_the_candidate() {
    use clearance::Pairs;
    let root = tempfile::tempdir().unwrap();
    let dir = root.path().join("drawing");
    outline::init_empty(&dir, "Corners").unwrap();
    let sheet = r#"<svg xmlns="http://www.w3.org/2000/svg">
        <g data-chars="IІ" data-width="500"><rect x="80" y="0" width="350" height="700"/></g>
        <g data-char="1" data-width="500"><rect x="1" y="0" width="400" height="700"/></g>
        </svg>"#;
    let first = outline::sheet::propose(&dir, sheet, None, None, Some("1"), None).unwrap();
    apply(&dir, &serde_json::to_vec(&first).unwrap()).unwrap();
    let base = Pairs::All.check(&dir, 25, None).unwrap();
    assert!(base.lines.is_empty());
    let scope = base.coverage.unwrap();
    assert_eq!(
        (scope.characters, scope.checked, scope.clear_by_bounds),
        (3, 7, 7)
    );
    let changed = sheet.replace("350", "417");
    let edit =
        outline::sheet::propose(&dir, &changed, Some(sheet.as_bytes()), None, None, None).unwrap();
    let data = serde_json::to_vec(&edit).unwrap();
    let review = Pairs::All.check(&dir, 25, Some(&data)).unwrap();
    assert_eq!((review.lines.len(), review.concerns), (2, 2));
    assert_eq!(review.coverage.unwrap().clear_by_bounds, 5);
    for line in review.lines {
        let pair = &line.pairs[0];
        assert!(matches!(pair.pair.as_str(), "I1" | "І1"));
        assert_eq!(pair.current.gap, 71.);
        assert_eq!(pair.candidate.unwrap().gap, 4.);
    }
}
