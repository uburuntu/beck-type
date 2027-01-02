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
fn tight_accents_use_curve_distance_without_flagging_every_dot() {
    let root = project();
    let dir = root.path();
    let mut body = String::new();
    for (c, y) in [('Á', 128), ('É', 127), ('i', 135), ('!', 135)] {
        body.push_str(&format!(
            r#"<g data-chars="{c}" data-width="500">
            <rect x="90" y="180" width="300" height="490"/>
            <circle cx="240" cy="{y}" r="40"/></g>"#
        ));
    }
    body.push_str(
        r#"<g data-chars="Ạ" data-width="500">
        <rect x="90" y="100" width="300" height="410"/>
        <circle cx="235" cy="560" r="40"/></g>
        <g data-chars="Ẵ" data-width="500">
        <rect x="90" y="220" width="300" height="450"/>
        <circle cx="180" cy="100" r="40"/><circle cx="266" cy="100" r="40"/></g>"#,
    );
    fs::write(dir.join("art.svg"), sheet(&body)).unwrap();
    let check_sheet = |name: &str, status| {
        check(
            dir,
            &["sketch", "face", "art.svg", "--proof", name, "--strict"],
            status,
        )
    };
    let report = check_sheet("tight.html", 1);
    let rows = report["outline_review"]["findings"].as_array().unwrap();
    assert_eq!(rows.len(), 3);
    for (c, expected) in [("Á", 12.), ("Ạ", 10.), ("Ẵ", 6.)] {
        let item = rows.iter().find(|r| r["group"] == c).unwrap();
        assert_eq!(item["kind"], "crowded_accent");
        assert!((item["measurement"]["gap"].as_f64().unwrap() - expected).abs() < 1e-5);
    }
    let after = body
        .replace("cy=\"128\"", "cy=\"120\"")
        .replace("cy=\"560\"", "cy=\"580\"")
        .replace("cx=\"266\"", "cx=\"286\"");
    fs::write(dir.join("art.svg"), sheet(&after)).unwrap();
    assert_eq!(check_sheet("clean.png", 0)["lint"]["warnings"], 0);
}

#[test]
fn trace_a_rounded_join_in_a_sheet_and_a_loose_page() {
    let root = project();
    let dir = root.path();
    let svg = include_str!("../../../qa/join-controls.svg");
    fs::write(dir.join("joins.svg"), svg).unwrap();
    let args = [
        "sketch",
        "face",
        "joins.svg",
        "--strict",
        "--patch",
        "edit.json",
        "--refresh",
        "joins.png",
    ];
    let review = check(dir, &args, 1);
    assert_eq!(review["complete"], true);
    assert!(!dir.join("edit.json").exists());
    assert!(dir.join("joins.png").exists());
    let findings = review["outline_review"]["findings"].as_array().unwrap();
    assert_eq!(findings.len(), 4);
    for (f, c) in findings.iter().zip(["R", "Я"]) {
        assert_eq!(f["kind"], "rounded_turn");
        assert_eq!(f["group"], c);
        assert_eq!(f["svg_bounds"], json!([194., 394., 206., 406.]));
        let m = &f["measurement"];
        assert_eq!(m["point"], json!([200., 300.]));
        assert!(m["source_degrees"].as_f64().unwrap() < 0.001);
        assert!((14.03..14.04).contains(&m["turn_degrees"].as_f64().unwrap()));
    }
    assert_eq!(findings[2]["kind"], "edge_projection");
    assert_eq!(findings[2]["measurement"]["excess"], 6.);
    assert_eq!(findings[3]["kind"], "narrow_opening");
    assert!((4.86..4.88).contains(&findings[3]["measurement"]["gap"].as_f64().unwrap()));

    let page = r#"<svg xmlns="http://www.w3.org/2000/svg" width="400" height="800" viewBox="0 -50 400 800">
        <path d="M100 440 Q197 400 200 399.571428571429 Q204 399 300 440 L300 580 L100 580 Z"/></svg>"#;
    fs::write(dir.join("loose.svg"), page).unwrap();
    let loose = check(dir, &["propose", "face", "--add", "R", "loose.svg"], 0);
    fs::write(dir.join("loose.json"), loose.to_string()).unwrap();
    let audit = check(
        dir,
        &[
            "sketch",
            "face",
            "--review",
            "loose.json",
            "--proof",
            "loose.html",
            "--strict",
        ],
        1,
    );
    let loose = audit["outline_review"]["findings"].as_array().unwrap();
    assert_eq!(loose.len(), 1);
    for key in ["group", "kind", "svg_bounds"] {
        assert_eq!(loose[0][key], findings[0][key]);
    }
    assert_eq!(
        loose[0]["measurement"]["turn_degrees"],
        findings[0]["measurement"]["turn_degrees"]
    );
    let decision = &review["lint"]["diagnostics"][0];
    let policy = json!({"version":1,"exceptions":[{
        "rule":"rounded_turn","group":"R","fingerprint":decision["fingerprint"],
        "reason":"Keep this ridge for the synthetic control"
    }]});
    fs::write(dir.join("face/lint.json"), policy.to_string()).unwrap();
    fs::write(dir.join("joins.svg"), svg.replace("M120 390", "M119 390")).unwrap();
    let retained = check(dir, &args, 1);
    assert_eq!(retained["lint"]["accepted"], 1);
    let repaired = svg.replacen("Q197 400 200 399.571428571429", "Q196 400 200 399.5", 1);
    fs::write(dir.join("joins.svg"), repaired).unwrap();
    let retired = check(dir, &args, 1);
    assert_eq!(retired["lint"]["unused_exceptions"], json!([0]));
    assert_eq!(retired["outline_review"]["findings"][0]["group"], "Я");
}

#[test]
fn strict_review_catches_a_severed_leg_and_an_almost_closed_counter() {
    let root = project();
    let dir = root.path();
    let path = dir.join("letters.svg");
    fs::write(&path, include_str!("../../../outlines/selvedge/broken.svg")).unwrap();
    let args = [
        "sketch",
        "face",
        "letters.svg",
        "--strict",
        "--refresh",
        "test.png",
        "--patch",
        "edit",
    ];
    let blocked = check(dir, &args, 1);
    assert_eq!(blocked["complete"], true);
    assert_eq!(blocked["lint"]["warnings"], 5);
    assert!(!dir.join("edit").exists());
    let report = &blocked["outline_review"];
    assert_eq!(report["shown"], json!([0, 1, 2, 3, 4]));
    let rows = report["findings"].as_array().unwrap();
    for (row, c) in rows.iter().zip(["R", "я", "Я", "6", "9"]) {
        assert_eq!(row["group"], c);
        if c == "6" || c == "9" {
            assert_eq!(row["kind"], "narrow_opening");
            let gap = row["measurement"]["gap"].as_f64().unwrap();
            assert!((2.37..2.38).contains(&gap));
        } else {
            assert_eq!(row["kind"], "detached_foot");
        }
    }
    // The dotted i and the two parts of the exclamation mark survive
    // both versions. The five bad joins can be fixed on the same pass.
    fs::write(&path, include_str!("../../../outlines/selvedge/joined.svg")).unwrap();
    let fixed = check(dir, &args, 0);
    assert_eq!(fixed["lint"]["warnings"], 0);
    assert!(dir.join("edit").is_file());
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
fn label_coverage_and_geometry_are_independent_even_beyond_the_png() {
    let root = project();
    let dir = root.path();
    let svg = sheet(&(ink("A", 50) + &ink("B", 60)));
    fs::write(dir.join("art.svg"), svg).unwrap();
    let mut words = vec!["ABA"; 12];
    words.push("BAdd");
    let path = dir.join("words.json");
    fs::write(&path, json!(words).to_string()).unwrap();
    let args = [
        "sketch",
        "face",
        "art.svg",
        "--strict",
        "--samples",
        "words.json",
        "--refresh",
        "page.png",
    ];
    let first = check(dir, &[&args[..], &["--patch", "edit.json"]].concat(), 0);
    assert_eq!(first["complete"], true);
    assert_eq!(first["lint"]["blocked"], false);
    assert!(dir.join("edit.json").is_file());
    assert_eq!(first["samples"]["complete"], false);
    assert_eq!(first["samples"]["incomplete"], json!([13]));
    assert_eq!(first["samples"]["missing"], json!(["U+0064"]));
    assert_eq!(first["image"]["samples"], 12);
    assert!(!first.to_string().contains("BAdd"));
    let warning = fs::read(dir.join("page.png")).unwrap();
    words[12] = "BAB";
    fs::write(path, json!(words).to_string()).unwrap();
    let next = check(dir, &args, 0);
    assert_eq!(next["samples"]["complete"], true);
    assert_eq!(next["samples"]["incomplete"], json!([]));
    assert_eq!(first["candidate_sha256"], next["candidate_sha256"]);
    assert_eq!(first["image"], next["image"]);
    assert_ne!(warning, fs::read(dir.join("page.png")).unwrap());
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

fn optical_project() -> tempfile::TempDir {
    let root = project();
    let dir = root.path();
    let body = r#"
    <g data-chars="HН" data-width="600"><rect x="40" y="0" width="520" height="700"/></g>
    <g data-chars="L" data-width="600"><path d="M40 0H140V600H560V700H40Z"/></g>
    <g data-chars="TТ" data-width="600"><path d="M40 0H560V100H350V700H250V100H40Z"/></g>
    <g data-chars="I" data-width="100"><rect x="25" y="0" width="50" height="700"/></g>
    <g data-chars="0" data-width="430"><rect x="50" y="0" width="300" height="700"/></g>
    "#;
    fs::write(dir.join("sheet.svg"), sheet(body)).unwrap();
    fs::write(dir.join("values.json"), r#"{"TL":-10}"#).unwrap();
    check(
        dir,
        &[
            "sketch",
            "face",
            "sheet.svg",
            "--proof",
            "first.png",
            "--kern",
            "values.json",
            "--patch",
            "first.json",
        ],
        0,
    );
    check(dir, &["apply", "face", "first.json"], 0);
    root
}

#[test]
fn scaled_optical_spacing_rechecks_clearance_and_counts_both_scopes() {
    let root = optical_project();
    let dir = root.path();
    fs::write(
        dir.join("list"),
        r#"[{"text":"LT","min_gap":140},{"text":"HH","min_gap":120},{"text":"HT0","guard":true}]"#,
    )
    .unwrap();
    let flags = [
        "optical",
        "face",
        "--target",
        "180",
        "--all-pairs",
        "--samples",
        "list",
        "--tuning",
        "tune",
        "--threshold",
        "1",
    ];
    let write = |a: u8, b: u8| {
        fs::write(
            dir.join("tune"),
            json!({"version":1,"sampled_percent":a,"unseen_percent":b}).to_string(),
        )
        .unwrap()
    };
    write(25, 50);
    let report = check(dir, &flags, 0);
    let rows = report["suggestions"].as_array().unwrap();
    let find = |p: &str| rows.iter().find(|s| s["pair"] == p).unwrap();
    assert_eq!(find("HH")["full_adjustment"], 100);
    // A quarter of 100 is 25, but this sample needs 40 extra units.
    assert_eq!(find("HH")["adjustment"], 40);
    assert_eq!(find("HH")["gap_after"], 120.);
    assert_eq!(find("НН")["adjustment"], 50);
    assert_eq!(find("НН")["occurrences"], 0);
    let lt = find("LT");
    assert!(lt["adjustment"].as_i64().unwrap() < 0);
    assert!(lt["gap_after"].as_f64().unwrap() >= 140.);
    assert!(rows.iter().all(|s| s["pair"] != "TL" && s["pair"] != "HT"));
    assert_eq!(report["selection"]["sampled"]["selected"], 2);
    write(100, 0);
    let only = check(dir, &flags, 0);
    assert_eq!(only["proposed"], 2);
    assert_eq!(only["selection"]["unseen"]["eligible"], 0);
    write(100, 100);
    let full = check(dir, &flags, 0);
    assert!(
        full["suggestions"]
            .as_array()
            .unwrap()
            .iter()
            .all(|s| s["full_adjustment"] == s["adjustment"])
    );
    assert_eq!(
        cli(dir, &[&flags[..], &["--method", "minimum-gap"]].concat())
            .status
            .code(),
        Some(1)
    );
    write(100, 101);
    assert_eq!(cli(dir, &flags).status.code(), Some(1));
}

#[test]
fn reversible_optical_spacing_respects_manual_values_joins_and_scores() {
    let root = optical_project();
    let dir = root.path();
    let before = fs::read(dir.join("face/outline.json")).unwrap();
    fs::write(dir.join("list"),r#"[{"text":"LTLT","min_gap":140},{"text":"LH","joins":["LH"]},{"text":"TH0","guard":true},"HH","НН"]"#).unwrap();
    let args = [
        "optical",
        "face",
        "--samples",
        "list",
        "--proof",
        "advice.png",
        "--patch",
        "choices",
    ];
    let result = check(dir, &args, 0);
    assert_eq!(result["proposed"], 1);
    assert_eq!(result["profiles"]["H"]["left"], 40.);
    assert_eq!(result["profiles"]["H"]["right"], 40.);
    assert_eq!(result["profiles"]["H"]["interior"], 0.);
    let best = &result["suggestions"][0];
    assert_eq!(best["pair"], "LT");
    assert_eq!(best["reference"], "HH");
    assert_eq!(best["target"], 80.);
    assert_eq!(best["occurrences"], 2);
    assert_eq!(best["adjustment"], -150);
    assert_eq!(best["limited"], true);
    assert_eq!(best["gap_after"], 140.);
    assert_eq!(
        result["skipped"],
        json!({"guarded_label":2,"existing":1,"intentional_join":1,"within_threshold":2})
    );
    let line = &result["image"]["placements"][0];
    assert_eq!(line["origins"][1][0], 450);
    assert_eq!(line["original_origins"][1][0], 600);
    assert_eq!(before, fs::read(dir.join("face/outline.json")).unwrap());
    let choices = fs::read_to_string(dir.join("choices")).unwrap();
    assert!(!choices.contains("LTLT"));
    assert_eq!(
        serde_json::from_str::<Value>(&choices).unwrap()["edits"],
        json!({"LT":{"before":null,"after":-150}})
    );
    assert!(!cli(dir, &args).status.success());
    check(
        dir,
        &[
            "spacing",
            "face",
            "choices",
            "--samples",
            "list",
            "words.html",
        ],
        0,
    );
    let applied = check(dir, &["apply", "face", "choices"], 0);
    assert_eq!(applied["sha256"], result["candidate_sha256"]);
    let rerun = check(
        dir,
        &[
            "optical",
            "face",
            "--samples",
            "list",
            "--patch",
            "redundant",
        ],
        0,
    );
    assert_eq!(rerun["proposed"], 0);
    assert!(!dir.join("redundant").exists());
    assert!(!cli(dir, &["apply", "face", "choices"]).status.success());
}

#[test]
fn optical_controls_and_scope() {
    let root = optical_project();
    let dir = root.path();
    fs::write(dir.join("list"), r#"["HH","НН","TH","LT","H0"]"#).unwrap();
    let run = |flags: &[&str]| {
        check(
            dir,
            &[&["optical", "face", "--samples", "list"], flags].concat(),
            0,
        )
    };
    let by_gap = run(&["--minimum-only", "--min-gap", "44"]);
    assert_eq!(by_gap["skipped"]["figures"], 1);
    for s in by_gap["suggestions"].as_array().unwrap() {
        assert_eq!(s["gap_after"], 44.);
    }
    let chosen = run(&["--target", "120"]);
    assert!(
        chosen["suggestions"]
            .as_array()
            .unwrap()
            .iter()
            .any(|s| s["pair"] == "HH" && s["adjustment"] == 40)
    );
    let single = run(&["--reference", "НН", "--limit", "1"]);
    assert_eq!(single["proposed"], 1);
    assert_eq!(single["suggestions"][0]["pair"], "LT");
    let all = check(
        dir,
        &[
            "optical",
            "face",
            "--all-pairs",
            "--min-gap",
            "61",
            "--threshold",
            "1",
        ],
        0,
    );
    assert_eq!(all["checked"], 20);
    for s in all["suggestions"].as_array().unwrap() {
        assert!(s["gap_after"].as_f64().unwrap() >= 61.);
        assert_ne!(s["pair"], "TL");
        let p = s["pair"].as_str().unwrap();
        assert!(p.is_ascii() || p.chars().all(|c| "ТН".contains(c)));
    }
    for extra in [
        &[][..],
        &["--reference", "TT"],
        &["--all-pairs", "--reference", "TТ"],
        &["--all-pairs", "--threshold", "0"],
        &["--all-pairs", "--target", "30", "--minimum-only"],
        &["--all-pairs", "--all-pairs"],
    ] {
        assert!(
            !cli(dir, &[&["optical", "face"][..], extra].concat())
                .status
                .success()
        );
    }
}

#[test]
fn set_sides_before_pairs_and_reopen_the_fitted_master() {
    let root = project();
    let dir = root.path();
    let original = r##"<svg xmlns="http://www.w3.org/2000/svg" data-em="2000">
    <defs><rect id="bar" x="80" y="40" width="600" height="1340"/></defs>
    <g data-chars='HН' data-advance='820' transform="translate(300 0)"><!-- stem --><use href="#bar"/></g>
    <g data-chars='L' data-width='920'><use href="#bar"/></g>
    <g data-chars='0' data-width='850'><use href="#bar"/></g>
    <g data-chars='S' data-width='850'><use href="#bar"/></g>
    </svg>"##;
    fs::write(dir.join("art.svg"), original).unwrap();
    fs::write(dir.join("exceptions"), r#"{"HН":[72,null]}"#).unwrap();
    fs::write(dir.join("labels"), r#"["HLL","НН","S0"]"#).unwrap();
    let args = [
        "bearings",
        "face",
        "art.svg",
        "--target",
        "120",
        "--set",
        "exceptions",
        "--sheet",
        "fit.svg",
        "--proof",
        "comparison.png",
        "--patch",
        "draft",
        "--tabular",
        "0S",
        "--samples",
        "labels",
    ];
    let report = check(dir, &args, 0);
    assert_eq!(report["adjusted"], 2);
    assert_eq!(report["fixed"], json!(["0", "S"]));
    assert_eq!(report["groups"][0]["after"], json!([72., 70.]));
    assert_eq!(report["groups"][0]["advance"], 442);
    assert_eq!(report["groups"][1]["after"], json!([60., 60.]));
    assert_eq!(report["groups"][1]["advance"], 420);
    let line = &report["image"]["placements"][0];
    assert_eq!(line["original_origins"][2][0], 870);
    assert_eq!(line["origins"][2][0], 862);
    let master = fs::read_to_string(dir.join("fit.svg")).unwrap();
    assert!(
        master.contains("data-advance='884'")
            && master.contains("<!-- stem -->")
            && master.contains("translate(64 0)")
    );
    assert!(master.contains("data-width='850'"));
    assert_eq!(original, fs::read_to_string(dir.join("art.svg")).unwrap());
    assert!(!dir.join("face/Morning.ttf").exists());
    assert!(!cli(dir, &args).status.success());
    assert_eq!(
        report["candidate_sha256"],
        check(dir, &["apply", "face", "draft"], 0)["sha256"]
    );
    check(dir, &["redraw", "face", "--sheet", "again.svg"], 0);
    assert_eq!(master, fs::read_to_string(dir.join("again.svg")).unwrap());
    let deny = [
        "bearings", "face", "art.svg", "--target", "100", "--sheet", "bad.svg", "--proof",
        "bad.png",
    ];
    assert!(!cli(dir, &deny).status.success());
    assert!(!dir.join("bad.svg").exists());
}

#[test]
fn bearing_choices_name_whole_groups_and_leave_figures_alone() {
    let root = project();
    let dir = root.path();
    fs::write(dir.join("s.svg"), sheet(&(ink("OО", 70) + &ink("7", 40)))).unwrap();
    for bad in [
        r#"{"O":[80,80]}"#,
        r#"{"OО":[40,50],"OО":[20,60]}"#,
        r#"{"7":[80,null]}"#,
        r#"{"OО":[-5,10]}"#,
        r#"{"OО":[4000,null]}"#,
    ] {
        fs::write(dir.join("set"), bad).unwrap();
        let out = cli(
            dir,
            &[
                "bearings", "face", "s.svg", "--set", "set", "--sheet", "fit.svg", "--proof",
                "test.png",
            ],
        );
        assert!(!out.status.success());
        assert!(!dir.join("fit.svg").exists() && !dir.join("test.png").exists());
    }
}

#[test]
fn open_tight_even_by_one_unit_and_change_nothing_else() {
    let root = optical_project();
    let dir = root.path();
    fs::write(
        dir.join("words"),
        r#"["HH","TLT",{"text":"НН0","guard":true},{"text":"TH","joins":["TH"]}]"#,
    )
    .unwrap();
    let args = [
        "optical",
        "face",
        "--samples",
        "words",
        "--min-gap",
        "81",
        "--open-tight",
    ];
    let report = check(dir, &[&args[..], &["--patch", "wider"]].concat(), 0);
    assert_eq!(report["method"], "open_tight");
    assert_eq!(report["proposed"], 1);
    assert_eq!(report["deferred"], 0);
    assert_eq!(report["suggestions"][0]["pair"], "HH");
    assert_eq!(report["suggestions"][0]["adjustment"], 1);
    assert_eq!(report["skipped"]["existing"], 1);
    assert_eq!(report["skipped"]["already_clear"], 1);
    for extra in [
        &["--minimum-only"][..],
        &["--threshold", "1"],
        &["--target", "80"],
    ] {
        assert!(!cli(dir, &[&args[..], extra].concat()).status.success());
    }
    check(dir, &["apply", "face", "wider"], 0);
    assert_eq!(check(dir, &args, 0)["proposed"], 0);
}

#[test]
fn inherit_each_edge_once_protect_local_work_and_check_blocked_pairs() {
    let root = optical_project();
    let dir = root.path();
    let rule = r#"{"right":{"T":"H"},"left":{"L":"H"}}"#;
    fs::write(dir.join("rule"), rule).unwrap();
    let args = ["optical", "face", "--inherit", "rule"];
    let result = check(dir, &args, 0);
    let pairs = result["suggestions"].as_array().unwrap();
    assert_eq!(
        pairs
            .iter()
            .map(|s| s["pair"].as_str().unwrap())
            .collect::<Vec<_>>(),
        ["HH", "HL", "TH"]
    );
    assert!(
        pairs
            .iter()
            .all(|s| s["donor"] == "TL" && s["adjustment"] == -10)
    );
    let relaxed = check(
        dir,
        &[&args[..], &["--min-gap", "75", "--adapt"]].concat(),
        0,
    );
    let alts = relaxed["alternatives"].as_array().unwrap();
    let hh = alts.iter().find(|item| item["pair"] == "HH").unwrap();
    assert_eq!(hh["adjustment"], -10);
    assert_eq!(hh["alternative"], -5);
    assert_eq!(hh["gap"], 70.);
    assert!(
        relaxed["suggestions"]
            .as_array()
            .unwrap()
            .iter()
            .any(|s| s["pair"] == "HH" && s["adjustment"] == -5)
    );
    let tight = check(dir, &[&args[..], &["--min-gap", "90"]].concat(), 0);
    assert!(
        tight["blocked"]
            .as_array()
            .unwrap()
            .iter()
            .any(|s| s["pair"] == "HH")
    );
    fs::write(
        dir.join("rule"),
        r#"{"right":{"T":"H"},"left":{"L":"H"},"exclude":["TH"]}"#,
    )
    .unwrap();
    let except = check(dir, &args, 0);
    assert_eq!(except["proposed"], 2);
    fs::write(
        dir.join("words"),
        r#"[{"text":"HL0","guard":true},"HH","TH"]"#,
    )
    .unwrap();
    fs::write(dir.join("rule"), rule).unwrap();
    fs::write(dir.join("values"), r#"{"TH":-7}"#).unwrap();
    let manual = check(dir, &["kern", "face", "values"], 0);
    fs::write(dir.join("hand"), manual.to_string()).unwrap();
    let result = check(
        dir,
        &[
            &args[..],
            &["--review", "hand", "--samples", "words", "--patch", "both"],
        ]
        .concat(),
        0,
    );
    assert_eq!(result["proposed"], 1);
    assert_eq!(result["suggestions"][0]["pair"], "HH");
    assert_eq!(result["skipped"], json!({"existing":1,"guarded_label":1}));
    let applied = check(dir, &["apply", "face", "both"], 0);
    assert_eq!(applied["sha256"], result["candidate_sha256"]);
    let saved: Value =
        serde_json::from_slice(&fs::read(dir.join("face/outline.json")).unwrap()).unwrap();
    assert_eq!(saved["kern"], json!({"TL":-10,"TH":-7,"HH":-10}));
    assert!(
        !cli(dir, &[&args[..], &["--review", "hand"]].concat())
            .status
            .success()
    );
    for bad in [
        r#"{"left":{"L":"T","T":"H"}}"#,
        r#"{"left":{"T":"H","L":"H"}}"#,
        r#"{"right":{"L":"0"}}"#,
        r#"{"right":{"L":"O"}}"#,
        r#"{"right":{"L":"T","L":"H"}}"#,
    ] {
        fs::write(dir.join("rule"), bad).unwrap();
        assert!(!cli(dir, &args).status.success());
    }
}

#[test]
fn extend_mark_groups_retains_a_hand_anchor_and_rejects_precomposed_shortcuts() {
    let root = project();
    let dir = root.path();
    let master = sheet(
        r#"<g data-chars="xzoа" data-width="500"><rect x="110" y="350" width="300" height="350"/></g>
    <g data-chars="&#x323;" data-width="200"><circle cx="80" cy="390" r="20"/></g>
    <g data-chars="&#x301;" data-width="200"><rect x="70" y="390" width="60" height="70"/></g>
    <g data-chars="ó" data-width="500"><rect x="95" y="220" width="310" height="480"/></g>"#,
    );
    fs::write(dir.join("page.svg"), master).unwrap();
    let art = check(dir, &["propose", "face", "--sheet", "page.svg"], 0);
    fs::write(dir.join("art"), art.to_string()).unwrap();
    let positions = json!([{"mark":"́","on":"x","anchor":[70,210],"at":[230,400]}]);
    fs::write(dir.join("recipe"), positions.to_string()).unwrap();
    let hand = check(dir, &["attach", "face", "recipe", "--review", "art"], 0);
    fs::write(dir.join("edit"), hand.to_string()).unwrap();
    check(dir, &["apply", "face", "edit"], 0);
    let inventory = ["attach", "face", "--samples", "labels"];
    fs::write(
        dir.join("labels"),
        json!(["x́x́", "ź", "ź", "ó", "β́"]).to_string(),
    )
    .unwrap();
    let report = check(dir, &inventory, 0);
    assert_eq!(report["incomplete"], json!([5]));
    assert_eq!(report["review_marks"], json!([2, 3]));
    // Decompositions and repeated clusters count once per label. The
    // precomposed ó has no separate acute. Leave the authored x alone.
    assert_eq!(
        report["pairs"],
        json!([
            {"on":"x","mark":"́","labels":[1],"review":[],"seated":true},
            {"on":"z","mark":"́","labels":[2,3],"review":[2,3],"seated":false}
        ])
    );
    assert_eq!(report["draft"]["extend"][0]["on"], "z");
    let args = ["attach", "face", "recipe"];
    fs::write(dir.join("recipe"), report["draft"].to_string()).unwrap();
    let proposal = check(dir, &args, 0);
    assert_eq!(proposal[0]["attachments"][0], positions[0]);
    fs::write(dir.join("extra"), proposal.to_string()).unwrap();
    let revised = [&inventory[..], &["--review", "extra"]].concat();
    let staged = check(dir, &revised, 0);
    assert_eq!(staged["draft"], json!({"extend":[]}));
    assert_eq!(staged["pairs"][1]["seated"], true);
    assert_eq!(staged["review_marks"], json!([]));
    assert_eq!(staged["incomplete"], report["incomplete"]);
    assert_ne!(staged["font_sha256"], report["font_sha256"]);
    assert_eq!(check(dir, &inventory, 0), report);
    let put = |group: Value| {
        fs::write(dir.join("recipe"), json!({"extend":[group]}).to_string()).unwrap()
    };
    put(json!({"on":"zа","marks":"̣́","gap":46,"shift":-5}));
    let patch = check(dir, &args, 0);
    let seats = &patch[0]["attachments"];
    assert_eq!(seats[0], positions[0]);
    assert_eq!(seats.as_array().unwrap().len(), 5);
    // Keep the artist's anchor. Acute starts at 396, dot ends at -46.
    assert_eq!(seats[1]["anchor"], json!([70, 210]));
    assert_eq!(seats[1]["at"], json!([225, 366]));
    assert_eq!(seats[3]["at"], json!([255, -46]));
    for (host, mark, msg) in [
        ("o", "́", "U+00F3"),
        ("x", "́", "already has"),
        ("z", "̸", "explicit position"),
        ("aa", "́", "draw U+0061"),
        ("zz", "́", "already has"),
    ] {
        put(json!({"on":host,"marks":mark,"gap":44}));
        let err = cli(dir, &args);
        assert!(
            !err.status.success() && String::from_utf8_lossy(&err.stderr).contains(msg),
            "{err:?}"
        );
    }
    assert_eq!(
        check(dir, &["inspect", "face/Morning.ttf", "x́"], 0)["glyphs"][1]["y_offset"],
        190
    );
    check(dir, &["apply", "face", "extra"], 0);
    assert!(!cli(dir, &revised).status.success());
}

#[test]
fn accent_inventory_keeps_valid_seats_when_a_stacked_name_has_an_unusable_suggestion() {
    let root = project();
    let dir = root.path();
    let master = sheet(
        r#"<g data-chars="e" data-width="480"><rect x="70" y="400" width="300" height="280"/></g>
        <g data-chars="ê" data-width="480"><rect x="70" y="400" width="300" height="280"/>
            <path d="M140 370L220 300L300 370L265 370L220 337L180 370Z"/></g>
        <g data-chars="t" data-width="480"><rect x="70" y="-45" width="300" height="650"/></g>
        <g data-chars="&#x302;" data-width="260"><path d="M65 370L145 300L225 370L190 370L145 337L105 370Z"/></g>
        <g data-chars="&#x303;" data-width="260"><path d="M75 500L128 476L163 497L210 472V503L162 526L125 506L75 530Z"/></g>
        <g data-chars="&#x323;" data-width="260"><rect x="120" y="460" width="50" height="44"/></g>"#,
    );
    fs::write(dir.join("page.svg"), master).unwrap();
    let art = check(dir, &["propose", "face", "--sheet", "page.svg"], 0);
    fs::write(dir.join("art"), art.to_string()).unwrap();
    check(dir, &["apply", "face", "art"], 0);
    fs::write(dir.join("pairs"), r#"{"ee":-9,"eê":-5}"#).unwrap();
    let kern = check(dir, &["kern", "face", "pairs"], 0);
    fs::write(dir.join("kern"), kern.to_string()).unwrap();
    fs::write(
        dir.join("names"),
        json!(["eễe", "eệe", "eê\u{323}e", "et\u{303}e"]).to_string(),
    )
    .unwrap();
    let args = ["attach", "face", "--samples", "names"];
    let unkerned = check(dir, &args, 0);
    let staged = [&args[..], &["--review", "kern"]].concat();
    let before = check(dir, &staged, 0);
    for report in [&unkerned, &before] {
        assert_eq!(report["incomplete"], json!([]));
        assert_eq!(report["unchecked_marks"], json!([]));
        assert_eq!(report["different_layout"], json!([2, 3]));
        let pairs = report["pairs"].as_array().unwrap();
        let dot = pairs
            .iter()
            .find(|p| p["on"] == "ê" && p["mark"] == "\u{323}")
            .unwrap();
        assert_eq!(dot["labels"], json!([2, 3]));
    }
    let pairs = before["pairs"].as_array().unwrap();
    let blocked = |on, mark| {
        pairs
            .iter()
            .find(|p| p["on"] == on && p["mark"] == mark)
            .unwrap()["blocked"]
            .as_str()
            .unwrap()
    };
    assert!(blocked("e", "\u{302}").contains("mapped U+00EA"));
    assert!(blocked("t", "\u{303}").contains("leaves the advance or line"));
    fs::write(dir.join("draft"), before["draft"].to_string()).unwrap();
    let approval = check(dir, &["attach", "face", "draft", "--review", "kern"], 0);
    fs::write(dir.join("edit"), approval.to_string()).unwrap();
    check(dir, &["apply", "face", "edit"], 0);
    let after = check(dir, &args, 0);
    assert_eq!(after["different_layout"], before["different_layout"]);
    assert_eq!(after["review_marks"], json!([4]));
    assert_eq!(after["unchecked_marks"], json!([2, 3]));
    assert_eq!(
        after["pairs"]
            .as_array()
            .unwrap()
            .iter()
            .filter(|p| p["seated"] == true)
            .count(),
        2
    );
}

#[test]
fn compose_a_mixed_spelling_only_by_explicit_canonical_pair() {
    let root = project();
    let dir = root.path();
    let master = sheet(
        r#"<g data-chars="aă" data-width="500"><rect x="60" y="350" width="350" height="350"/></g>
    <g data-chars="ặ" data-width="535"><rect x="70" y="220" width="350" height="480"/></g>
    <g data-chars="&#x323;" data-width="200"><circle cx="95" cy="390" r="20"/></g>"#,
    );
    fs::write(dir.join("page.svg"), master).unwrap();
    let art = check(dir, &["propose", "face", "--sheet", "page.svg"], 0);
    fs::write(dir.join("art"), art.to_string()).unwrap();
    let args = ["attach", "face", "rules", "--review", "art"];
    // The input never uses the intermediate ă. Detect the mismatch
    // once, retain its word numbers and include staged drawings.
    fs::write(dir.join("words"), json!(["ặặ", "a", "ặ"]).to_string()).unwrap();
    let probe = ["attach", "face", "--samples", "words"];
    let inventory = check(dir, &[&probe[..], &["--review", "art"]].concat(), 0);
    let mixed = &inventory["mixed"];
    assert_eq!(mixed["checked"], 3);
    let entry = mixed["issues"]
        .as_array()
        .unwrap()
        .iter()
        .find(|v| v["spelling"] == "ặ")
        .unwrap();
    assert_eq!(entry["labels"], json!([1, 3]));
    assert_eq!(entry["missing_ink"], false);
    assert!(
        mixed["recipe"]["compose"]
            .as_array()
            .unwrap()
            .contains(&json!("ặ"))
    );

    for (pairs, problem) in [
        (json!(["ă"]), "one letter"),
        (json!(["ăa"]), "single NFC"),
        (json!(["ạ"]), "U+1EA1"),
        (json!(["ặ", "ặ"]), "one composition"),
    ] {
        fs::write(dir.join("rules"), json!({"compose":pairs}).to_string()).unwrap();
        let out = cli(dir, &args);
        assert!(
            !out.status.success() && String::from_utf8_lossy(&out.stderr).contains(problem),
            "{out:?}"
        );
    }
    fs::write(dir.join("rules"), json!({"compose":["ặ"]}).to_string()).unwrap();
    let combined = check(dir, &args, 0);
    fs::write(dir.join("patch"), combined.to_string()).unwrap();
    check(dir, &["apply", "face", "patch"], 0);
    let font = "face/Morning.ttf";
    let inspect =
        |text: &str, opts: &[&str]| check(dir, &[&["inspect", font, text], opts].concat(), 0);
    let one = inspect("ặ", &[]);
    let after = check(dir, &probe, 0);
    assert!(
        after["mixed"]["issues"]
            .as_array()
            .unwrap()
            .iter()
            .all(|v| v["spelling"] != "ặ")
    );
    let check_pair = || {
        let pair = inspect("ặ", &[]);
        assert_eq!(pair["glyphs"].as_array().unwrap().len(), 1);
        assert_eq!(pair["glyphs"][0]["id"], one["glyphs"][0]["id"]);
        assert_eq!(pair["glyphs"][0]["advance"], 535);
    };
    check_pair();
    let off = inspect("ặ", &["--feature", "ccmp=0"]);
    assert_eq!(off["glyphs"].as_array().unwrap().len(), 2);
    assert_eq!(off["glyphs"][1]["advance"], 0);
    assert!(!cli(dir, &["apply", "face", "patch"]).status.success());
    // A later change to a different seat must not discard the substitution.
    fs::write(
        dir.join("rules"),
        json!({"extend":[{"on":"a","marks":"̣","gap":35}]}).to_string(),
    )
    .unwrap();
    let next = check(dir, &args[..3], 0);
    fs::write(dir.join("more"), next.to_string()).unwrap();
    check(dir, &["apply", "face", "more"], 0);
    check_pair();
    let off = inspect("ặ", &["--feature", "ccmp=0"]);
    let seated = inspect("ạ", &[]);
    // Removal is explicit and preserves the dot position on a.
    fs::write(dir.join("rules"), r#"{"compose":[]}"#).unwrap();
    let remove = check(dir, &args[..3], 0);
    fs::write(dir.join("remove"), remove.to_string()).unwrap();
    check(dir, &["apply", "face", "remove"], 0);
    assert_eq!(inspect("ặ", &[])["glyphs"], off["glyphs"]);
    assert_eq!(inspect("ạ", &[])["glyphs"], seated["glyphs"]);
}

#[test]
fn a_real_stack_has_zero_advances_and_is_checked_after_every_move() {
    let root = project();
    let dir = root.path();
    let master = sheet(
        r#"<g data-chars="x" data-width="500"><rect x="60" y="350" width="380" height="350"/></g>
    <g data-chars="&#x302;" data-width="200"><rect x="10" y="415" width="180" height="60"/></g>
    <g data-chars="&#x301;" data-width="200"><rect x="75" y="415" width="50" height="60"/></g>"#,
    );
    fs::write(dir.join("marks.svg"), master).unwrap();
    let art = check(dir, &["propose", "face", "--sheet", "marks.svg"], 0);
    fs::write(dir.join("art"), art.to_string()).unwrap();
    let recipe = json!([
        {"on":"x","at":[250,420],"mark":"̂","anchor":[100,225]},
        {"on":"̂","at":[100,355],"mark":"́","anchor":[100,225]}
    ]);
    let args = ["attach", "face", "seats", "--review", "art"];
    fs::write(dir.join("seats"), recipe.to_string()).unwrap();
    let patch = check(dir, &args, 0);
    let groups = json!({"extend":[
        {"on":"x","marks":"̂","gap":70},
        {"on":"̂","marks":"́","gap":70}
    ]});
    fs::write(dir.join("seats"), groups.to_string()).unwrap();
    assert_eq!(patch, check(dir, &args, 0));
    fs::write(dir.join("placement"), patch.to_string()).unwrap();
    assert!(!dir.join("face/Morning.ttf").exists());
    check(dir, &["apply", "face", "placement"], 0);
    let line = check(dir, &["inspect", "face/Morning.ttf", "x̂́"], 0);
    let glyphs = &line["glyphs"];
    assert_eq!(glyphs[0]["advance"], 500);
    assert_eq!(glyphs[1]["advance"], 0);
    assert_eq!(glyphs[2]["advance"], 0);
    assert_eq!(glyphs[2]["x"], 150);
    assert_eq!(glyphs[2]["y_offset"], 325);
    assert_eq!(line["available_features"], json!(["mark", "mkmk"]));
    let bytes = fs::read(dir.join("face/Morning.ttf")).unwrap();
    let update = ["attach", "face", "seats"];
    for (at, msg) in [
        (json!([250, 320]), "touches or overlaps"),
        (json!([5, 420]), "leaves the advance"),
        (json!([250, 673]), "leaves the advance"),
        (json!([250, 4001]), "4000"),
    ] {
        let mut bad = recipe.clone();
        bad[0]["at"] = at;
        fs::write(dir.join("seats"), bad.to_string()).unwrap();
        let output = cli(dir, &update);
        assert!(!output.status.success());
        assert!(
            String::from_utf8_lossy(&output.stderr).contains(msg),
            "{output:?}"
        );
    }
    assert!(!cli(dir, &["apply", "face", "placement"]).status.success());
    let mut changed = recipe;
    changed[0]["at"] = json!([231, 436]);
    fs::write(dir.join("seats"), changed.to_string()).unwrap();
    let edit = check(dir, &update, 0);
    fs::write(dir.join("new"), edit.to_string()).unwrap();
    assert_eq!(bytes, fs::read(dir.join("face/Morning.ttf")).unwrap());
    check(dir, &["apply", "face", "new"], 0);
    let shifted = check(dir, &["inspect", "face/Morning.ttf", "x̂́"], 0);
    assert_eq!(shifted["glyphs"][2]["x"], 131);
    assert_eq!(shifted["glyphs"][2]["y_offset"], 341);
    assert!(!cli(dir, &update).status.success());
}

#[test]
fn family_diagnoses_incompatible_masters_and_degenerate_inbetweens_before_handoff() {
    let temp = tempfile::tempdir().unwrap();
    let root = temp.path();
    for dir in ["one", "two"] {
        check(root, &["init", dir, "Column", "--outline"], 0);
    }
    let square = |dir: &str, path: &str| {
        fs::write(root.join(dir).join("art/A.svg"),format!(r#"<svg xmlns="http://www.w3.org/2000/svg" width="640" height="800" viewBox="0 -50 640 800"><path d="{path}"/></svg>"#)).unwrap();
    };
    let fail = |needle: &str| {
        let out = cli(root, &["weights", "one", "two", "out"]);
        assert_eq!(out.status.code(), Some(1), "{out:?}");
        let report: Value = serde_json::from_slice(&out.stderr).unwrap();
        assert!(
            report["error"].as_str().unwrap().contains(needle),
            "{report}"
        );
        assert!(!root.join("out").exists());
    };
    fail("different Regular");
    square("one", "M50 50H590V650H50Z");
    fail("A U+0041");
    square("two", "M590 650H50V50H590Z");
    // A different start on exactly the same square isn't a second design.
    fail("different Regular");
    let equal = check(root, &["masters", "one", "two"], 1);
    assert_eq!(equal["alignment"][0]["reason"], "point_travel");
    assert_eq!(equal["alignment"][0]["second_start_offset"], 2);
    // When location changes substantially, refuse to guess. Pairing
    // opposite corners collapses an otherwise valid shape at the midpoint.
    square("one", "M50 200H250V400H50Z");
    square("two", "M550 400H350V200H550Z");
    fail("wght 550");
    let matched = check(
        root,
        &["masters", "one", "two", "--proof", "collapsed.html"],
        1,
    );
    assert_eq!(matched["issues"][0]["stage"], "interpolation");
    assert!(
        matched["issues"][0]["message"]
            .as_str()
            .unwrap()
            .contains("50%")
    );
    let bad_sizes = cli(root, &["sizes", "one", "two", "sizes"]);
    assert!(!bad_sizes.status.success());
    assert!(String::from_utf8_lossy(&bad_sizes.stderr).contains("opsz 42"));
    assert!(!root.join("sizes").exists());
    square("one", "M50 50H590V650H50Z");
    square("two", "M10 50H630V650H10Z");
    let sizes = check(root, &["sizes", "one", "two", "sizes"], 0);
    assert_eq!(sizes["axis"], "opsz");
    assert_eq!(sizes["checked_sizes"], json!([12, 24, 27, 42, 48, 57, 72]));
    assert!(root.join("sizes/sizes.html").is_file());
    assert!(root.join("sizes/Sources/Text.ufo").is_dir());
    assert!(root.join("sizes/Sources/Display.ufo").is_dir());
    let result = check(root, &["weights", "one", "two", "out"], 0);
    assert_eq!(
        result["checked_weights"],
        json!([400, 475, 500, 550, 600, 625, 700])
    );
    assert_eq!(
        fs::read(root.join("one/RIGHTS.txt")).unwrap(),
        fs::read(root.join("out/RIGHTS.txt")).unwrap()
    );
    let old = fs::read(root.join("out/Variable.ttf")).unwrap();
    assert!(
        !cli(root, &["weights", "one", "two", "out"])
            .status
            .success()
    );
    assert_eq!(fs::read(root.join("out/Variable.ttf")).unwrap(), old);
    fs::write(root.join("two/RIGHTS.txt"), "changed").unwrap();
    assert!(
        !cli(root, &["weights", "one", "two", "other"])
            .status
            .success()
    );
    assert!(!root.join("other").exists());
}

#[test]
fn repeat_checks_the_pair_after_an_alternate_and_can_travel_with_kerning() {
    let temp = tempfile::tempdir().unwrap();
    let root = temp.path();
    check(root, &["init", "letters", "Signal", "--outline"], 0);
    let page = |right: i32| {
        format!(
            r#"<svg xmlns="http://www.w3.org/2000/svg" width="640" height="800" viewBox="0 -50 640 800"><path d="M150 0H{right}V700H150Z"/></svg>"#
        )
    };
    fs::write(root.join("letters/art/A.svg"), page(490)).unwrap();
    fs::write(root.join("wide.svg"), page(638)).unwrap();
    fs::write(root.join("safe.svg"), page(520)).unwrap();
    fs::write(root.join("pairs"), r#"{"AA":-180}"#).unwrap();
    let kern = check(root, &["kern", "letters", "pairs"], 0);
    fs::write(root.join("kern"), kern.to_string()).unwrap();
    let bad = cli(
        root,
        &["repeat", "letters", "A", "wide.svg", "--review", "kern"],
    );
    assert!(
        String::from_utf8_lossy(&bad.stderr).contains("introduces contact"),
        "{bad:?}"
    );
    let change = check(
        root,
        &[
            "repeat", "letters", "U+0041", "safe.svg", "--review", "kern",
        ],
        0,
    );
    fs::write(root.join("changes"), change.to_string()).unwrap();
    check(root, &["apply", "letters", "changes"], 0);
    let fork = check(root, &["ufo", "letters", "Independent"], 0);
    assert_eq!(fork["repeats"], 1);
    assert_eq!(fork["pairs"], 1);
    let get = |name| fs::read(root.join(name)).unwrap();
    assert_eq!(get("Independent/Original.ttf"), get("letters/Signal.ttf"));
    assert_eq!(get("Independent/RIGHTS.txt"), get("letters/RIGHTS.txt"));
    let features = get("Independent/Regular.ufo/features.fea");
    assert!(
        String::from_utf8(features)
            .unwrap()
            .contains("u00041.repeat")
    );
    let pairs = get("Independent/Regular.ufo/kerning.plist");
    assert_eq!(
        String::from_utf8(pairs)
            .unwrap()
            .matches("<integer>-180</integer>")
            .count(),
        4
    );
    fs::write(root.join("Independent/Regular.ufo/features.fea"), "edited").unwrap();
    assert!(
        !cli(root, &["ufo", "letters", "Independent"])
            .status
            .success()
    );
    assert_eq!(get("Independent/Regular.ufo/features.fea"), b"edited");
    let read = |flag| {
        check(
            root,
            &["inspect", "letters/Signal.ttf", "AAAA", "--feature", flag],
            0,
        )["glyphs"]
            .clone()
    };
    let (on, off) = (read("calt=1"), read("calt=0"));
    for i in 0..4 {
        assert_eq!(on[i]["id"] != off[i]["id"], i % 2 == 1);
        assert_eq!(on[i]["x"], 460 * i);
        assert_eq!(on[i]["advance"], off[i]["advance"]);
    }
    assert!(
        !cli(root, &["repeat", "letters", "A", "letters/art/A.svg"])
            .status
            .success()
    );
    assert!(
        !cli(
            root,
            &["repeat", "letters", "--remove", "A", "--remove", "A"]
        )
        .status
        .success()
    );
}

#[test]
fn detail_reports_a_counter_below_pixel_threshold_and_its_svg_coordinates() {
    let temp = tempfile::tempdir().unwrap();
    let root = temp.path();
    check(root, &["init", "stamp", "Stamp", "--outline"], 0);
    let svg = |w: i32| {
        format!(
            r#"<svg xmlns="http://www.w3.org/2000/svg" width="640" height="800" viewBox="0 -50 640 800"><path fill-rule="evenodd" d="M20 0H620V700H20Z M250 250h{w}v{w}h-{w}Z"/></svg>"#
        )
    };
    fs::write(root.join("stamp/art/A.svg"), svg(16)).unwrap();
    fs::write(root.join("large.svg"), svg(160)).unwrap();
    let flags = [
        "detail",
        "stamp",
        "--letters",
        "A",
        "--sizes",
        "16,96",
        "--proof",
        "first.png",
    ];
    let old = check(root, &flags, 0);
    assert_eq!(old["review"], 1);
    let mark = &old["rows"][0]["details"][1];
    assert_eq!(mark["kind"], "counter");
    assert_eq!(mark["svg_bounds"], json!([250.0, 250.0, 266.0, 266.0]));
    assert_eq!(mark["sizes"]["16"]["pixels"], json!([0, 0, 0, 0]));
    assert!(
        mark["sizes"]["96"]["pixels"]
            .as_array()
            .unwrap()
            .iter()
            .all(|v| v.as_u64().unwrap() > 0)
    );
    let edit = check(root, &["propose", "stamp", "A", "large.svg"], 0);
    fs::write(root.join("edit"), edit.to_string()).unwrap();
    let updated = check(
        root,
        &[
            "detail",
            "stamp",
            "--review",
            "edit",
            "--letters",
            "A",
            "--refresh",
            "first.png",
        ],
        0,
    );
    assert_eq!(updated["review"], 0);
    assert_eq!(
        fs::read_to_string(root.join("stamp/art/A.svg")).unwrap(),
        svg(16)
    );
    assert!(
        !cli(root, &["detail", "stamp", "--letters", "?"])
            .status
            .success()
    );
    assert!(
        !cli(root, &["detail", "stamp", "--sizes", "8,8"])
            .status
            .success()
    );
}

#[test]
fn sweep_keeps_comments_and_other_groups_and_rejects_ambiguous_targets() {
    let work = project();
    let dir = work.path();
    let original = sheet(&(ink("AH", 42) + "<!-- preserve this -->" + &ink("I", 33)));
    fs::write(dir.join("a.svg"), &original).unwrap();
    let initial = check(dir, &["propose", "face", "--sheet", "a.svg"], 0);
    fs::write(dir.join("a.json"), initial.to_string()).unwrap();
    check(dir, &["apply", "face", "a.json"], 0);
    fs::write(dir.join("words"), r#"["HAHA"]"#).unwrap();
    let flags = [
        "sweep",
        "face",
        "out",
        "--group",
        "AH",
        "--attribute",
        "x",
        "--values",
        "42,65,280",
        "--samples",
        "words",
    ];
    let report = check(dir, &flags, 0);
    assert_eq!(report["available"], 1);
    assert_eq!(report["choices"][1]["status"], "unchanged");
    assert_eq!(report["choices"][2]["changed"], "AH");
    assert_eq!(report["choices"][3]["status"], "rejected");
    assert_eq!(
        fs::read_to_string(dir.join("out/02.svg")).unwrap(),
        original.replacen("x=\"42\"", "x=\"65\"", 1)
    );
    assert!(!dir.join("out/03.json").exists());
    assert!(!cli(dir, &flags).status.success());
    let busy = original.replacen("</g>", r#"<rect x="4" y="4" width="6" height="6"/></g>"#, 1);
    fs::write(dir.join("busy.svg"), busy).unwrap();
    let bad = cli(
        dir,
        &[
            &flags[..2],
            &["ambiguous"],
            &flags[3..],
            &["--sheet", "busy.svg", "--from", "a.svg"],
        ]
        .concat(),
    );
    assert!(String::from_utf8_lossy(&bad.stderr).contains("multiple x"));
    let edit = check(dir, &["apply", "face", "out/02.json"], 0);
    assert_eq!(edit["sha256"], report["choices"][2]["sha256"]);
    assert!(
        !cli(
            dir,
            &[
                &flags[..2],
                &["other"],
                &flags[3..],
                &["--sheet", "a.svg", "--from", "a.svg"]
            ]
            .concat()
        )
        .status
        .success()
    );
}

#[test]
fn guard_holds_only_the_patch_and_distinguishes_projections_from_recesses() {
    let root = project();
    let dir = root.path();
    let page = |point: i32| {
        sheet(&format!(
            r#"<g data-chars="IІ" data-width="360"><path d="M50 10 H250 V200 L{point} 210 L250 220 V500 Q{point} 535 250 570 V690 H50 Z"/></g>"#
        ))
    };
    fs::write(dir.join("trial.svg"), page(262)).unwrap();
    let args = [
        "sketch",
        "face",
        "trial.svg",
        "--refresh",
        "desk.png",
        "--patch",
        "draft.json",
        "--guard-outlines",
    ];
    let guarded = check(dir, &args, 1);
    assert_eq!(guarded["complete"], true);
    assert_eq!(guarded["outline_review"]["blocked"], true);
    assert_eq!(guarded["outline_review"]["shown"], json!([0, 1]));
    let findings = guarded["outline_review"]["findings"].as_array().unwrap();
    assert_eq!(findings.len(), 2);
    assert!(
        findings
            .iter()
            .all(|f| f["kind"] == "edge_projection" && f["group"] == "IІ")
    );
    assert!(
        findings
            .iter()
            .any(|f| f["svg_bounds"] == json!([250., 200., 262., 220.]))
    );
    assert!(findings.iter().any(|f| f["measurement"]["excess"] == 6.));
    assert!(dir.join("desk.png").exists());
    assert!(!dir.join("draft.json").exists());
    let passing = check(dir, &args[..7], 0);
    assert_eq!(passing["outline_review"]["blocked"], false);
    assert_eq!(passing["candidate_sha256"], guarded["candidate_sha256"]);
    let proposed = check(
        dir,
        &[
            "sketch",
            "face",
            "--guard-outlines",
            "--review",
            "draft.json",
            "--refresh",
            "desk.png",
        ],
        1,
    );
    assert_eq!(proposed["outline_review"], guarded["outline_review"]);
    fs::write(dir.join("trial.svg"), page(238)).unwrap();
    let mut fixed = args;
    fixed[6] = "next.json";
    let good = check(dir, &fixed, 0);
    assert_eq!(good["outline_review"]["findings"], json!([]));
    assert!(dir.join("next.json").exists());
}

#[test]
fn shared_detail_requires_visible_evidence_on_another_drawing() {
    let root = project();
    let dir = root.path();
    let make = |y| {
        sheet(&format!(
            r##"<defs><g id="detail"><path d="M-40 0L0 -80L40 0Z"/><circle cy="40" r="15" fill="white"/></g></defs>
        <g data-chars="A" data-width="400"><rect x="50" y="120" width="300" height="560"/><use href="#detail" x="140" y="{y}"/></g>
        <g data-chars="MМ" data-width="400"><rect x="40" y="100" width="300" height="590"/><use href="#detail" x="180" y="280"/></g>"##
        ))
    };
    let args = [
        "sketch",
        "face",
        "trial.svg",
        "--refresh",
        "desk.png",
        "--cutout",
        "white",
    ];
    fs::write(dir.join("trial.svg"), make(125)).unwrap();
    let review = &check(dir, &args, 0)["outline_review"];
    assert_eq!(review["shared_layers"], 2);
    let findings = review["findings"].as_array().unwrap();
    assert_eq!(findings.len(), 1);
    assert_eq!(findings[0]["group"], "MМ");
    assert_eq!(findings[0]["kind"], "hidden_layer");
    assert_eq!(findings[0]["measurement"]["peer"], "A");
    assert_eq!(findings[0]["measurement"]["exposed_fraction"], 0.);
    fs::write(dir.join("trial.svg"), make(260)).unwrap();
    assert_eq!(
        check(dir, &args, 0)["outline_review"]["findings"],
        json!([])
    );
}

#[test]
fn compare_round_stems_and_keep_part_corners_separate_from_join_turns() {
    let root = project();
    let dir = root.path();
    let make = |part, last| {
        let mut body = format!(r#"<defs><path id="tip" d="{part}"/></defs>"#);
        for (c, x) in [('a', 140), ('n', 200), ('i', 160)] {
            body.push_str(&format!(r#"<g data-chars="{c}" data-width="400"><path d="M{x} 220V650" stroke="black" fill="none" stroke-width="100" stroke-linecap="round"/>"#));
            if c != 'i' || last {
                body.push_str(&format!(r##"<use x="{x}" y="650" href="#tip"/>"##));
            }
            body.push_str("</g>");
        }
        sheet(&body)
    };
    let args = ["sketch", "face", "trial.svg", "--refresh", "desk.png"];
    fs::write(dir.join("trial.svg"), make("M20 -12H84L20 34Z", false)).unwrap();
    let review = &check(dir, &args, 0)["outline_review"];
    let findings = review["findings"].as_array().unwrap();
    assert_eq!(
        findings
            .iter()
            .filter(|f| f["kind"] == "abrupt_terminal")
            .count(),
        2
    );
    let peers = findings
        .iter()
        .find(|f| f["kind"] == "terminal_distribution")
        .unwrap();
    assert_eq!(peers["measurement"]["with"], json!(["a", "n"]));
    assert_eq!(peers["measurement"]["without"], json!(["i"]));
    // Tangent to the vertical on top and the rounded bottom at the baseline.
    fs::write(
        dir.join("trial.svg"),
        make("M50 -20V0Q50 10 84 10L84 50H0V-20Z", true),
    )
    .unwrap();
    let clean = check(dir, &args, 0);
    assert_eq!(clean["outline_review"]["findings"], json!([]));
}

#[test]
fn guard_distinguishes_a_clean_scan_from_a_truncated_one() {
    let root = project();
    let dir = root.path();
    let id = "x".repeat(257);
    let svg = sheet(&format!(
        r##"<defs><rect id="{id}" x="50" y="10" width="110" height="640"/></defs>
        <g data-chars="I" data-width="260"><use href="#{id}"/></g>"##
    ));
    fs::write(dir.join("trial.svg"), svg).unwrap();
    let args = [
        "sketch",
        "face",
        "trial.svg",
        "--refresh",
        "desk.png",
        "--patch",
        "draft.json",
        "--guard-outlines",
    ];
    let guarded = check(dir, &args, 1);
    assert_eq!(guarded["complete"], true);
    let review = &guarded["outline_review"];
    assert_eq!(review["findings"], json!([]));
    assert_eq!(review["truncated"], true);
    assert_eq!(review["blocked"], true);
    assert!(!dir.join("draft.json").exists());
    assert_eq!(
        check(dir, &args[..7], 0)["outline_review"]["blocked"],
        false
    );
    assert!(dir.join("draft.json").exists());
}

fn exception(diagnostic: &Value) -> Value {
    json!({
        "rule": diagnostic["rule"],
        "group": diagnostic["group"],
        "fingerprint": diagnostic["fingerprint"],
        "reason":"Intentional direction marker on the index tab"
    })
}

#[test]
fn accept_one_measured_detail_and_reopen_it_after_a_redraw() {
    let root = project();
    let dir = root.path();
    let config = dir.join("face/lint.json");
    let drawing = |group: &str, left| {
        format!(
            r#"<g data-chars="{group}" data-width="400"><path d="M{left} 10H250V200L262 210L250 220V690H{left}Z"/></g>"#
        )
    };
    let save = |body: String| fs::write(dir.join("art.svg"), sheet(&body)).unwrap();
    let args = [
        "sketch",
        "face",
        "art.svg",
        "--refresh",
        "desk.png",
        "--patch",
        "draft.json",
    ];
    save(drawing("IІ", 50));
    let first = check(dir, &args[..5], 0);
    let d = &first["lint"]["diagnostics"][0];
    assert_eq!(d["level"], "warning");
    assert_eq!(d["rule"], "edge_projection");
    assert_eq!(
        first.pointer(d["location"].as_str().unwrap()).unwrap()["group"],
        "IІ"
    );
    let policy = json!({"version":1,"strict":true,"exceptions":[exception(d)]});
    fs::write(&config, policy.to_string()).unwrap();
    let accepted = check(dir, &args, 0);
    assert_eq!(first["candidate_sha256"], accepted["candidate_sha256"]);
    assert_eq!(accepted["lint"]["diagnostics"][0]["level"], "note");
    assert_eq!(accepted["lint"]["diagnostics"][0]["exception"], 0);
    assert_eq!(accepted["lint"]["warnings"], 0);
    assert_eq!(accepted["outline_review"]["shown"], json!([]));
    assert!(!accepted.to_string().contains("index tab"));
    let review = check(
        dir,
        &[
            "sketch",
            "face",
            "--review",
            "draft.json",
            "--refresh",
            "desk.png",
        ],
        0,
    );
    assert_eq!(review["lint"], accepted["lint"]);

    // An identical outline in a different group needs an independent decision.
    save(drawing("H", 50) + &drawing("IІ", 50));
    let next = check(dir, &args[..5], 1);
    assert_eq!(next["lint"]["accepted"], 1);
    assert_eq!(next["lint"]["warnings"], 1);
    assert_eq!(next["lint"]["unused_exceptions"], json!([]));
    assert_eq!(next["outline_review"]["shown"], json!([0]));
    // The projection itself is unchanged, but the weight of the stem changed.
    save(drawing("IІ", 70));
    let changed = check(dir, &args[..5], 1);
    assert_eq!(changed["lint"]["unused_exceptions"], json!([0]));
    assert_eq!(changed["lint"]["warnings"], 1);
    assert_ne!(
        changed["lint"]["diagnostics"][0]["fingerprint"],
        d["fingerprint"]
    );
    // The finding disappeared. Remove the stale exception before sign-off.
    save(ink("IІ", 50));
    let clean = check(dir, &args[..5], 1);
    assert_eq!(clean["lint"]["warnings"], 0);
    assert_eq!(clean["lint"]["unused_exceptions"], json!([0]));
    assert_eq!(clean["lint"]["blocked"], true);
}

#[test]
fn strict_covers_lower_bars_and_never_waives_broken_drawings() {
    let root = project();
    let dir = root.path();
    let base = ink("Ш", 40) + &ink("Щ", 40).replace("670", "620");
    fs::write(dir.join("art.svg"), sheet(&base)).unwrap();
    let args = [
        "sketch",
        "face",
        "art.svg",
        "--refresh",
        "desk.png",
        "--patch",
        "draft.json",
        "--strict",
    ];
    let config = dir.join("face/lint.json");
    fs::write(&config, r#"{"version":1,"strict":false}"#).unwrap();
    let report = check(dir, &args, 1);
    assert!(!dir.join("draft.json").exists());
    let d = &report["lint"]["diagnostics"][0];
    assert_eq!(d["rule"], "lower_bar_spread");
    assert_eq!(d["location"], "/lower_bars/0");
    assert_eq!(d["group"], "ШЩ");
    fs::write(
        &config,
        json!({"version":1,"exceptions":[exception(d)]}).to_string(),
    )
    .unwrap();
    let clean = check(dir, &args[..5], 0);
    assert_eq!(clean["lint"]["accepted"], 1);
    fs::write(dir.join("art.svg"), sheet(&(base + &ink("A", 290)))).unwrap();
    let broken = check(dir, &args, 1);
    assert_eq!(broken["complete"], false);
    assert_eq!(broken["lint"]["accepted"], 1);
    assert_eq!(broken["omitted"], json!(["A"]));
    assert!(!dir.join("draft.json").exists());
}

#[test]
fn review_page_keeps_the_png_evidence_and_never_refreshes_or_releases_a_held_patch() {
    let root = project();
    let dir = root.path();
    fs::write(
        dir.join("art.svg"),
        include_str!("../../../outlines/selvedge/broken.svg"),
    )
    .unwrap();
    let mut args = [
        "sketch",
        "face",
        "art.svg",
        "--proof",
        "drawing.html",
        "--patch",
        "edit",
        "--strict",
    ];
    let report = check(dir, &args, 1);
    assert!(!dir.join("edit").exists());
    let file = dir.join("drawing.html");
    let page = fs::read_to_string(&file).unwrap();
    assert!(page.contains("data:image/png;base64,"));
    assert!(!page.contains("@@DATA@@"));
    assert!(page.contains("narrow_opening"));
    assert!(page.contains("detached_foot"));
    assert!(
        page.contains(
            report["lint"]["diagnostics"][0]["fingerprint"]
                .as_str()
                .unwrap()
        )
    );
    assert!(!cli(dir, &args).status.success());
    args[3] = "--refresh";
    assert!(!cli(dir, &args).status.success());
    assert_eq!(fs::read_to_string(file).unwrap(), page);
    args[4] = "drawing.png";
    let png = check(dir, &args, 1);
    assert_eq!(report, png);
    assert!(!dir.join("edit").exists());
}

#[test]
fn invalid_lint_policy_cannot_silently_relax_checks_or_replace_a_proof() {
    let root = project();
    let dir = root.path();
    fs::write(dir.join("art.svg"), sheet(&ink("I", 50))).unwrap();
    let args = ["sketch", "face", "art.svg", "--refresh", "desk.png"];
    check(dir, &args, 0);
    let image = fs::read(dir.join("desk.png")).unwrap();
    fs::write(dir.join("art.svg"), sheet(&ink("H", 40))).unwrap();
    let valid =
        json!({"rule":"edge_projection","group":"I","fingerprint":"0".repeat(64),"reason":"tab"});
    let mut missing = valid.clone();
    missing["reason"] = json!("  ");
    let mut typo = valid.clone();
    typo["rule"] = json!("edge_projecion");
    for config in [
        json!({"version":2}),
        json!({"version":1,"ignore":true}),
        json!({"version":1,"exceptions":[typo]}),
        json!({"version":1,"exceptions":[missing]}),
        json!({"version":1,"exceptions":[valid,valid]}),
    ] {
        fs::write(dir.join("face/lint.json"), config.to_string()).unwrap();
        let out = cli(dir, &args);
        assert!(!out.status.success() && out.stdout.is_empty());
        assert!(String::from_utf8_lossy(&out.stderr).contains("lint.json"));
        assert_eq!(image, fs::read(dir.join("desk.png")).unwrap());
    }
}

#[test]
fn a_private_handoff_can_recover_an_exact_review_without_activating_it_by_default() {
    let root = project();
    let dir = root.path();
    let art = sheet(
        r#"<g data-chars="IІ" data-width="400"><path d="M50 10H250V200L262 210L250 220V690H50Z"/></g>"#,
    );
    fs::write(dir.join("art.svg"), art).unwrap();
    let trial = check(
        dir,
        &[
            "sketch",
            "face",
            "art.svg",
            "--proof",
            "draft.png",
            "--patch",
            "edit.json",
        ],
        0,
    );
    let decision = exception(&trial["lint"]["diagnostics"][0]);
    fs::write(
        dir.join("face/lint.json"),
        json!({"version":1,"strict":true,"exceptions":[decision]}).to_string(),
    )
    .unwrap();
    check(dir, &["apply", "face", "edit.json"], 0);
    let sketch = |project, code| {
        check(
            dir,
            &["sketch", project, "--refresh", "draft.png", "--strict"],
            code,
        )
    };
    let before = sketch("face", 0);
    let packed = check(
        dir,
        &["pack", "face", "--source", "--with-lint", "private.json"],
        0,
    );
    assert_eq!(packed["lint"]["exceptions"], 1);
    assert!(!packed.to_string().contains("index tab"));
    let pending = check(dir, &["unpack", "private.json", "pending"], 0);
    assert_eq!(pending["lint"]["active"], false);
    assert_eq!(sketch("pending", 1)["lint"]["warnings"], 1);
    let activated = check(dir, &["unpack", "private.json", "active", "--with-lint"], 0);
    assert_eq!(activated["lint"]["active"], true);
    assert_eq!(activated["sha256"], pending["sha256"]);
    assert_eq!(sketch("active", 0)["lint"], before["lint"]);
}
#[test]
fn reserve_an_odd_gap_on_automatic_sides_but_report_protected_edges() {
    let root = project();
    let dir = root.path();
    let art =
        sheet(&(ink("HН", 22) + &ink("XХ", 102) + &ink("T", 12) + &ink("0", 4) + &ink("/", 110)));
    fs::write(dir.join("s.svg"), art).unwrap();
    fs::write(dir.join("set"), r#"{"T":[null,24]}"#).unwrap();
    let fit = [
        "bearings",
        "face",
        "s.svg",
        "--min-gap",
        "45",
        "--set",
        "set",
        "--sheet",
        "fit.svg",
        "--proof",
        "fit.png",
        "--patch",
        "fit.json",
    ];
    for extra in [vec!["--target", "44"], vec!["--min-gap", "44"]] {
        assert!(!cli(dir, &[&fit[..], &extra].concat()).status.success());
    }
    for bad in ["0", "1001", "4.5"] {
        let mut invalid = fit;
        invalid[4] = bad;
        assert!(!cli(dir, &invalid).status.success());
    }
    assert!(!dir.join("fit.svg").exists());
    let report = check(dir, &fit, 0);
    assert_eq!(report["side_floor"], 23);
    assert_eq!(report["groups"][0]["after"], json!([23., 98.]));
    assert_eq!(report["groups"][1]["after"], json!([102., 23.]));
    assert_eq!(report["groups"][2]["after"], json!([12., 24.]));
    assert_eq!(
        report["below_floor"],
        json!([
            {"group":"T","after":[12.,24.]},
            {"group":"0","after":[4.,116.]},
            {"group":"/","after":[110.,10.]}
        ])
    );
    assert_eq!(report["fixed"], json!(["0", "/"]));
    assert_eq!(
        check(dir, &["apply", "face", "fit.json"], 0)["sha256"],
        report["candidate_sha256"]
    );
    fs::write(
        dir.join("lines"),
        r#"[{"text":"XH","min_gap":45},{"text":"ХН","min_gap":45}]"#,
    )
    .unwrap();
    let clean = check(dir, &["clearance", "face", "--samples", "lines"], 0);
    assert_eq!(clean["concerns"], 0);
    assert_eq!(clean["lines"][0]["pairs"][0]["current"]["gap"], 46.);
}

#[test]
fn batch_clearance_checks_every_label_and_shows_distinct_priorities() {
    let root = project();
    let dir = root.path();
    let art = sheet(&(ink("X", 110) + &ink("Y", 10) + &ink("Z", 60)));
    fs::write(dir.join("art.svg"), art).unwrap();
    check(
        dir,
        &[
            "sketch",
            "face",
            "art.svg",
            "--proof",
            "deck.png",
            "--patch",
            "art.patch",
        ],
        0,
    );
    check(dir, &["apply", "face", "art.patch"], 0);
    let mut labels = vec![json!("XY"); 1022];
    labels.push(json!({"text":"ZZ","min_gap":140}));
    labels.push(json!({"text":"YX","joins":["YX"]}));
    let write = |list: &[Value]| {
        fs::write(dir.join("batch"), serde_json::to_vec(list).unwrap()).unwrap();
    };
    write(&labels);
    let args = [
        "clearance",
        "face",
        "--samples",
        "batch",
        "--min-gap",
        "44",
        "--proof",
        "pick.svg",
    ];
    let report = check(dir, &args, 0);
    let lines = report["lines"].as_array().unwrap();
    assert_eq!(lines.len(), 1024);
    assert_eq!(report["concerns"], 1024);
    assert_eq!(lines[0]["min_gap"], 44);
    assert_eq!(lines[1022]["min_gap"], 140);
    assert_eq!(lines[1023]["pairs"][0]["current"]["concern"], "opened_join");
    let svg = fs::read_to_string(dir.join("pick.svg")).unwrap();
    for text in [
        "3 details · 1024 labels checked",
        ">Label 1<",
        ">Label 1023<",
        ">Label 1024<",
    ] {
        assert!(svg.contains(text), "{text}");
    }
    assert!(!svg.contains(">Label 2<"));
    assert!(
        !cli(
            dir,
            &["spacing", "face", "--samples", "batch", "review.html"]
        )
        .status
        .success()
    );
    labels.push(json!("XY"));
    write(&labels);
    assert!(!cli(dir, &args[..6]).status.success());
}

#[test]
fn arrange_preserves_local_artwork_and_the_proof_on_a_scaled_sheet() {
    let root = project();
    let dir = root.path();
    let master = r##"<s:svg xmlns:s="http://www.w3.org/2000/svg" data-em="100" width='1cm' viewBox='0 0 1 1'>
  <!-- Проект -->
  <s:defs><s:path id="stem" d="M2 0H12V70H2Z"/></s:defs>
  <s:g id="art" fill="#123">
    <s:g data-chars="IІ" data-width="20" transform='translate(100 20)'><s:use href="#stem" transform="translate(2 0)"/></s:g>
    <s:g data-char="!" data-advance="22"><s:rect x="6" y="0" width="10" height="48"/><s:circle cx="11" cy="64" r="5"/></s:g>
  </s:g>
</s:svg>"##;
    fs::write(dir.join("input.svg"), master).unwrap();
    let args = [
        "board",
        "face",
        "input.svg",
        "--sheet",
        "grid.svg",
        "--columns",
        "2",
    ];
    let original = check(dir, &args, 0);
    let grid = fs::read_to_string(dir.join("grid.svg")).unwrap();
    assert!(grid.contains("viewBox='0 0 68 "));
    assert!(grid.contains("transform='translate(6 "));
    assert!(grid.contains("transform=\"translate(40 "));
    for part in [
        "<!-- Проект -->",
        r##"<s:use href="#stem" transform="translate(2 0)"/>"##,
        "data-chars=\"IІ\"",
    ] {
        assert!(grid.contains(part), "{grid}");
    }
    let arranged = check(
        dir,
        &["board", "face", "grid.svg", "--sheet", "copy.svg"],
        0,
    );
    assert_eq!(original["panels"], arranged["panels"]);
    assert_ne!(original["sheet_sha256"], arranged["sheet_sha256"]);
    assert_eq!(fs::read_to_string(dir.join("copy.svg")).unwrap(), grid);
    for source in ["input", "grid"] {
        check(
            dir,
            &[
                "sketch",
                "face",
                &format!("{source}.svg"),
                "--proof",
                &format!("{source}.png"),
            ],
            0,
        );
    }
    assert_eq!(
        fs::read(dir.join("input.png")).unwrap(),
        fs::read(dir.join("grid.png")).unwrap()
    );
    assert!(!cli(dir, &args).status.success());
    assert_eq!(fs::read_to_string(dir.join("grid.svg")).unwrap(), grid);
    assert_eq!(fs::read_to_string(dir.join("input.svg")).unwrap(), master);
}

#[test]
fn arranging_reserves_space_for_overhangs_and_respects_existing_guides() {
    let root = project();
    let dir = root.path();
    let art = ink("A", -150) + &ink("B", 230);
    fs::write(dir.join("art.svg"), sheet(&art)).unwrap();
    let mut args = [
        "board",
        "face",
        "art.svg",
        "--sheet",
        "grid.svg",
        "--columns",
        "0",
    ];
    for count in ["0", "33", "-1", "auto"] {
        args[6] = count;
        assert!(!cli(dir, &args).status.success());
        assert!(!dir.join("grid.svg").exists());
    }
    args[6] = "1";
    check(dir, &args, 0);
    let grid = fs::read_to_string(dir.join("grid.svg")).unwrap();
    assert_eq!(grid.matches("transform=\"translate(210 ").count(), 2);
    assert!(grid.contains("viewBox=\"0 0 800 "));
    fs::write(
        dir.join("art.svg"),
        sheet(&format!(r#"<g id="board"><line x2="400"/></g>{art}"#)),
    )
    .unwrap();
    check(dir, &["board", "face", "art.svg"], 0);
    args[4] = "stale.svg";
    assert!(String::from_utf8_lossy(&cli(dir, &args).stderr).contains("guides"));
    assert!(!dir.join("stale.svg").exists());
}

#[test]
fn restrained_fit_tucks_open_pairs_without_crowding_nearby_strokes() {
    let root = optical_project();
    let dir = root.path();
    fs::write(dir.join("set"), r#"["HT","TH","LT","TL","HH","НТ","H0"]"#).unwrap();
    let args = ["optical", "face", "--samples", "set"];
    let run = |extra: &[&str]| check(dir, &[&args[..], extra].concat(), 0);
    let legacy = run(&[]);
    assert_eq!(legacy, run(&["--method", "optical"]));
    assert!(
        legacy["suggestions"]
            .as_array()
            .unwrap()
            .iter()
            .any(|s| s["pair"] == "TH" && s["gap_after"] == 41.)
    );
    let fit = run(&["--method", "restrained", "--patch", "adjust"]);
    assert_eq!(fit["proposed"], 1);
    assert_eq!(fit["skipped"]["already_close"], 3);
    assert_eq!(fit["skipped"]["existing"], 1);
    assert_eq!(fit["skipped"]["figures"], 1);
    let pair = &fit["suggestions"][0];
    assert_eq!(pair["pair"], "LT");
    assert_eq!(pair["target"], 80.);
    assert_eq!(pair["minimum"], 80);
    assert_eq!(pair["gap_after"], 80.);
    assert_eq!(pair["limited"], true);
    let higher = run(&[
        "--method",
        "restrained",
        "--reference",
        "HH",
        "--min-gap",
        "110",
    ]);
    assert_eq!(higher["suggestions"][0]["gap_after"], 110.);
    let wider = run(&["--method", "restrained", "--target", "120"]);
    assert!(
        wider["suggestions"]
            .as_array()
            .unwrap()
            .iter()
            .any(|s| s["pair"] == "HH" && s["adjustment"] == 40)
    );
    assert_eq!(run(&["--method", "minimum-gap"]), run(&["--minimum-only"]));
    assert_eq!(run(&["--method", "open-tight"]), run(&["--open-tight"]));
    for extra in [
        &["--method", "more"][..],
        &["--method", "optical", "--open-tight"],
        &["--minimum-only", "--method", "restrained"],
        &["--method", "minimum-gap", "--target", "140"],
        &["--method", "open-tight", "--threshold", "10"],
    ] {
        assert!(!cli(dir, &[&args[..], extra].concat()).status.success());
    }
    assert_eq!(
        check(dir, &["apply", "face", "adjust"], 0)["sha256"],
        fit["candidate_sha256"]
    );
}

#[test]
fn family_aligns_only_staged_straight_lines_and_unique_starts() {
    let temp = tempfile::tempdir().unwrap();
    let root = temp.path();
    let paths = [
        ("one", "M50 50H400Q590 50 590 310V650H50Z"),
        ("two", "M610 310V650H300H30V50H420Q610 50 610 310Z"),
    ];
    for (dir, path) in paths {
        check(root, &["init", dir, "Column", "--outline"], 0);
        fs::write(root.join(dir).join("art/A.svg"),format!(r#"<svg xmlns="http://www.w3.org/2000/svg" width="640" height="800" viewBox="0 -50 640 800"><path d="{path}"/></svg>"#)).unwrap();
    }
    let dry = check(root, &["masters", "one", "two"], 0);
    assert_eq!(dry["matches"], true);
    for command in ["weights", "sizes"] {
        let result = check(root, &[command, "one", "two", command], 0);
        assert_eq!(result["alignment"], dry["alignment"]);
        assert_eq!(result["alignment"].as_array().unwrap().len(), 1);
        let change = &result["alignment"][0];
        assert_eq!(change["character"], "A");
        assert_eq!(change["removed_collinear"], json!([0, 1]));
        assert!(change["second_start_offset"].as_u64().unwrap() > 0);
        for (dir, path) in paths {
            assert!(
                fs::read_to_string(root.join(dir).join("art/A.svg"))
                    .unwrap()
                    .contains(path)
            );
        }
    }
}

#[test]
fn review_draft_masters_before_export_and_keep_every_problem_visible() {
    let root = project();
    let dir = root.path();
    let square = ink("HН", 50);
    let triangle = r#"<g data-chars="HН" data-width="420"><path d="M50 20L350 690H50Z"/></g>"#;
    fs::write(
        dir.join("left.svg"),
        sheet(&(square.clone() + &ink("D", 60) + &ink("Z", 50))),
    )
    .unwrap();
    fs::write(
        dir.join("right.svg"),
        sheet(&(triangle.to_owned() + &ink("E", 60) + &ink("Z", 90))),
    )
    .unwrap();
    let args = [
        "masters",
        "face",
        "--sheets",
        "left.svg",
        "right.svg",
        "--proof",
        "inspect.html",
    ];
    let report = check(dir, &args, 1);
    assert_eq!(report["checked"], 5);
    assert_eq!(report["matches"], false);
    let issues = report["issues"].as_array().unwrap();
    assert_eq!(issues.len(), 4);
    for ch in ["H", "Н"] {
        let row = issues.iter().find(|row| row["character"] == ch).unwrap();
        assert_eq!(row["stage"], "structure");
        assert_eq!(row["at"]["contour"], 1);
        assert_eq!(row["at"]["endpoints"][1]["kind"], "end");
        assert_eq!(
            row["at"]["endpoints"][1]["svg"].as_array().unwrap().len(),
            2
        );
    }
    assert_eq!(issues.iter().filter(|r| r["stage"] == "missing").count(), 2);
    let html = fs::read_to_string(dir.join("inspect.html")).unwrap();
    assert!(html.contains("Master comparison"));
    assert!(!html.contains("@@DATA@@"));
    assert!(!cli(dir, &args).status.success());
    assert_eq!(fs::read_to_string(dir.join("inspect.html")).unwrap(), html);
    assert!(!dir.join("face/Morning.ttf").exists());
    fs::write(
        dir.join("right.svg"),
        sheet(&(square + &ink("D", 60) + &ink("Z", 90))),
    )
    .unwrap();
    let revised = check(dir, &args[..5], 0);
    assert_eq!(revised["matches"], true);
    assert_ne!(report["source_sha256"][1], revised["source_sha256"][1]);
}

#[test]
fn family_stages_zero_only_for_missing_pairs_in_either_direction() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    for (name, x, kern) in [
        ("one", 55, json!({"AA": -37, "AV": -49})),
        ("two", 42, json!({"VA": 10, "AV": -14})),
    ] {
        check(dir, &["init", name, "Parade", "--outline", "--empty"], 0);
        fs::write(dir.join("ink.svg"), sheet(&(ink("A", x) + &ink("V", 70)))).unwrap();
        let patch = check(dir, &["propose", name, "--sheet", "ink.svg"], 0);
        fs::write(dir.join("ink.patch"), patch.to_string()).unwrap();
        check(dir, &["apply", name, "ink.patch"], 0);
        let path = dir.join(name).join("outline.json");
        let mut file: Value = serde_json::from_slice(&fs::read(&path).unwrap()).unwrap();
        file["kern"] = kern;
        fs::write(path, file.to_string()).unwrap();
    }
    let read = |name: &str| fs::read(dir.join(name).join("outline.json")).unwrap();
    let original = (read("one"), read("two"));
    let inspect = check(dir, &["masters", "one", "two"], 0);
    let expected = json!({"first":["VA"], "second":["AA"]});
    assert_eq!(inspect["implicit_zero_pairs"], expected);
    let family = check(dir, &["weights", "one", "two", "cuts"], 0);
    assert_eq!(family["pairs"], 3);
    assert_eq!(family["implicit_zero_pairs"], expected);
    assert_eq!((read("one"), read("two")), original);

    // No pairs at all on the default master.
    let mut blank: Value = serde_json::from_slice(&original.0).unwrap();
    blank.as_object_mut().unwrap().remove("kern");
    fs::write(dir.join("one/outline.json"), blank.to_string()).unwrap();
    let axis = check(dir, &["sizes", "one", "two", "opsz"], 0);
    assert_eq!(
        axis["implicit_zero_pairs"],
        json!({"first":["AV","VA"], "second":[]})
    );
}

#[test]
fn spaces_have_widths_but_no_pages_or_pairs() {
    let home = project();
    let dir = home.path();
    let file = dir.join("face/outline.json");
    let original = fs::read_to_string(&file).unwrap();
    let add = |spaces: &str| original.replacen('{', &format!("{{\"spaces\":{{{spaces}}},"), 1);
    for bad in [
        r#"" ":220"#,
        r#""\t":220"#,
        r#""\u2028":220"#,
        r#""\u200b":220"#,
        r#""A":220"#,
        r#""\u2009":0"#,
        r#""\u2009":4001"#,
        r#""\u00a0":220,"\u00a0":120"#,
    ] {
        fs::write(&file, add(bad)).unwrap();
        let status = cli(dir, &["board", "face", "--sheet", "bad.svg"]);
        assert!(!status.status.success());
        assert!(
            String::from_utf8(status.stderr)
                .unwrap()
                .contains(if bad.contains(',') {
                    "invalid outline.json"
                } else {
                    "spaces"
                }),
            "{bad}"
        );
    }
    let valid = add(r#""\u00a0":220,"\u202f":120,"\u2007":420"#);
    fs::write(&file, &valid).unwrap();
    fs::write(dir.join("a.svg"), sheet(&ink("Ag", 60))).unwrap();
    fs::write(
        dir.join("samples.json"),
        r#"["AA\u00a0g","A\u202fg","A\u2007gA"]"#,
    )
    .unwrap();
    let proof = check(
        dir,
        &[
            "sketch",
            "face",
            "a.svg",
            "--samples",
            "samples.json",
            "--proof",
            "a.png",
            "--patch",
            "edit.json",
        ],
        0,
    );
    assert_eq!(proof["samples"]["complete"], true);
    check(dir, &["apply", "face", "edit.json"], 0);
    let saved = fs::read_to_string(&file).unwrap();
    fs::write(&file, saved.replacen('{', r#"{"kern":{"A\u00a0":-30},"#, 1)).unwrap();
    assert!(!cli(dir, &["build", "face"]).status.success());
    fs::write(&file, &saved).unwrap();
    let all = check(
        dir,
        &["clearance", "face", "--all-pairs", "--min-gap", "44"],
        0,
    );
    assert_eq!(all["coverage"]["checked"], 4);
    let a = check(
        dir,
        &[
            "optical",
            "face",
            "--samples",
            "samples.json",
            "--target",
            "90",
        ],
        0,
    );
    assert_eq!(a["checked"], 2);
    check(
        dir,
        &[
            "clearance",
            "face",
            "--samples",
            "samples.json",
            "--proof",
            "check.svg",
        ],
        0,
    );
    check(
        dir,
        &["spacing", "face", "--samples", "samples.json", "fit.html"],
        0,
    );
    let packed = check(dir, &["pack", "face", "send.html"], 0);
    assert_eq!(packed["characters"], 6);
    let reopened = check(dir, &["unpack", "send.html", "copy"], 0);
    assert_eq!(reopened["sha256"], packed["sha256"]);
    for (c, width) in [
        (' ', 220),
        ('\u{a0}', 220),
        ('\u{202f}', 120),
        ('\u{2007}', 420),
    ] {
        let shaped = check(dir, &["inspect", "copy/Morning.ttf", &format!("A{c}g")], 0);
        let blank = &shaped["glyphs"][1];
        assert_eq!(blank["advance"], width);
        assert!(blank.get("ink").is_none());
        assert_eq!(shaped["glyphs"][2]["x"], 420 + width);
    }
    fs::write(&file, saved.replace(r#""\u202f":120"#, r#""\u202f":180"#)).unwrap();
    fs::write(
        dir.join("b.svg"),
        sheet(&ink("Ag", 40)).replace("300", "340"),
    )
    .unwrap();
    check(
        dir,
        &[
            "sketch",
            "face",
            "b.svg",
            "--from",
            "a.svg",
            "--proof",
            "b.png",
            "--patch",
            "bold.json",
        ],
        0,
    );
    check(dir, &["apply", "face", "bold.json"], 0);
    check(dir, &["weights", "copy", "face", "Cuts"], 0);
    let shaped = check(dir, &["inspect", "Cuts/Medium.ttf", "A\u{202f}g"], 0);
    assert_eq!(shaped["glyphs"][1]["advance"], 140);
}

#[test]
fn open_below_the_baseline_without_inventing_an_optical_measure() {
    let home = project();
    let dir = home.path();
    let body = r#"
    <g data-chars="_" data-width="420"><rect x="60" y="720" width="354" height="24"/></g>
    <g data-chars="j" data-width="420"><path d="M260 200H360V744H14V678H260Z"/></g>
    <g data-chars="0" data-width="420"><rect x="14" y="30" width="345" height="714"/></g>"#;
    fs::write(dir.join("sheet.svg"), sheet(body)).unwrap();
    check(
        dir,
        &[
            "sketch",
            "face",
            "sheet.svg",
            "--proof",
            "first.png",
            "--patch",
            "first.json",
        ],
        0,
    );
    check(dir, &["apply", "face", "first.json"], 0);
    let base = [
        "optical",
        "face",
        "--all-pairs",
        "--min-gap",
        "30",
        "--open-tight",
    ];
    let a = check(dir, &[&base[..], &["--patch", "wider.json"]].concat(), 0);
    assert_eq!(a["checked"], 9);
    assert_eq!(a["proposed"], 1);
    let pair = &a["suggestions"][0];
    assert_eq!(pair["pair"], "_j");
    assert_eq!(pair["adjustment"], 10);
    assert_eq!(pair["gap_after"], 30.);
    assert_eq!(pair["optical_before"], Value::Null);
    assert_eq!(pair["optical_after"], Value::Null);
    for text in [
        r#"[{"text":"_j0","guard":true}]"#,
        r#"[{"text":"_j","joins":["_j"]}]"#,
    ] {
        fs::write(dir.join("words"), text).unwrap();
        let r = check(dir, &[&base[..], &["--samples", "words"]].concat(), 0);
        assert_eq!(r["proposed"], 0);
    }
    check(dir, &["apply", "face", "wider.json"], 0);
    let review = check(
        dir,
        &["clearance", "face", "--all-pairs", "--min-gap", "30"],
        0,
    );
    assert_eq!(review["concerns"], 1); // _0 remains protected.
    assert_eq!(check(dir, &base, 0)["proposed"], 0);
}

#[test]
fn grouped_kerning_covers_pending_pages_then_respects_a_hand_edit() {
    let home = project();
    let dir = home.path();
    let body = ink("OО", 60) + &ink("HН", 40) + &ink("TТ", 50);
    fs::write(dir.join("a.svg"), sheet(&body)).unwrap();
    fs::write(
        dir.join("fit"),
        r#"{"version":1,"rules":[["OT","H",-12],["ОТ","Н",-12]],"pairs":{"TH":-17},"keep":["ТН"]}"#,
    )
    .unwrap();
    check(
        dir,
        &[
            "sketch", "face", "a.svg", "--kern", "fit", "--proof", "a.png", "--patch", "a.json",
        ],
        0,
    );
    check(dir, &["apply", "face", "a.json"], 0);
    let manifest = dir.join("face/outline.json");
    let saved = fs::read(&manifest).unwrap();
    assert_eq!(
        serde_json::from_slice::<Value>(&saved).unwrap()["kern"],
        json!({"OH":-12,"ОН":-12,"TH":-17})
    );
    fs::write(
        dir.join("group"),
        r#"{"version":1,"rules":[["OT","HO",-12]]}"#,
    )
    .unwrap();
    let err = cli(dir, &["kern", "face", "group"]);
    assert!(!err.status.success() && String::from_utf8_lossy(&err.stderr).contains("TH"));
    assert_eq!(fs::read(&manifest).unwrap(), saved);
    fs::write(
        dir.join("group"),
        r#"{"version":1,"rules":[["OT","HO",-12]],"keep":["TH"]}"#,
    )
    .unwrap();
    fs::write(dir.join("flat"), r#"{"OO":-12,"TO":-12}"#).unwrap();
    let pair = check(dir, &["kern", "face", "group"], 0);
    assert_eq!(pair, check(dir, &["kern", "face", "flat"], 0));
    fs::write(dir.join("change"), serde_json::to_vec(&pair).unwrap()).unwrap();
    check(dir, &["apply", "face", "change"], 0);
    let after: Value = serde_json::from_slice(&fs::read(&manifest).unwrap()).unwrap();
    assert_eq!(
        after["kern"],
        json!({"TH":-17,"OH":-12,"ОН":-12,"TO":-12,"OO":-12})
    );
}

#[test]
fn ufo_fork_never_stages_a_broken_drawing_or_stale_notice() {
    let temp = tempfile::tempdir().unwrap();
    let root = temp.path();
    check(root, &["init", "letters", "Signal", "--outline"], 0);
    let notice = root.join("letters/RIGHTS.txt");
    let saved = fs::read(&notice).unwrap();
    fs::write(&notice, "changed").unwrap();
    assert!(!cli(root, &["ufo", "letters", "Fork"]).status.success());
    assert!(!root.join("Fork").exists());
    fs::write(notice, saved).unwrap();
    fs::write(root.join("letters/art/A.svg"), "not an SVG").unwrap();
    assert!(!cli(root, &["ufo", "letters", "Fork"]).status.success());
    assert!(!root.join("Fork").exists());
}

#[test]
fn a_reviewed_zero_teaches_the_fit_without_becoming_an_edit() {
    let root = optical_project();
    let dir = root.path();
    fs::write(dir.join("choices"), r#"{"HH":40,"НН":40}"#).unwrap();
    let proposal = check(dir, &["kern", "face", "choices"], 0);
    fs::write(dir.join("values"), proposal.to_string()).unwrap();
    let flags = [
        "optical",
        "face",
        "--review",
        "values",
        "--target",
        "180",
        "--tuning",
        "lesson",
        "--all-pairs",
        "--threshold",
        "1",
    ];
    let tune = |list: Value| {
        fs::write(
            dir.join("lesson"),
            json!({"version":2,"reviewed_pairs":list}).to_string(),
        )
        .unwrap()
    };
    // All three have two 40-unit sides, hence a full opening of 100.
    // Two approved +40 choices and one deliberate zero give a median +40.
    let pinned = |values: Value| {
        fs::write(
            dir.join("lesson"),
            json!({
                "version":2, "reviewed_pairs":["HH","НН","HL"], "expected":values
            })
            .to_string(),
        )
        .unwrap();
    };
    for wrong in [
        json!([]),
        json!([40, 40]),
        json!([40, 40, 1]),
        json!([0, 40, 0]),
    ] {
        pinned(wrong);
        let output = cli(dir, &[&flags[..], &["--patch", "bad"]].concat());
        assert_eq!(output.status.code(), Some(1), "{output:?}");
        assert!(!dir.join("bad").exists());
    }
    pinned(json!([40, 40, 0]));
    let report = check(dir, &[&flags[..], &["--patch", "calibrated"]].concat(), 0);
    tune(json!(["HH", "НН", "HL"]));
    assert_eq!(check(dir, &flags, 0)["tuning"], report["tuning"]);
    let group = &report["tuning"]["groups"]["capital_open"];
    assert_eq!(group["examples"], 3);
    assert_eq!(group["percent"], 40);
    assert_eq!(
        group["absolute_error"],
        json!({"plain":80,"full":220,"fitted":40})
    );
    assert_eq!(
        report["tuning"]["groups"]["lowercase_open"]["insufficient"],
        true
    );
    let rows = report["suggestions"].as_array().unwrap();
    assert!(
        rows.iter()
            .any(|r| r["pair"] == "LH" && r["adjustment"] == 31)
    );
    assert!(rows.iter().all(|r| r["adjustment"].as_i64().unwrap() > 0));
    assert!(
        rows.iter()
            .all(|r| !["HH", "НН", "HL", "TL"].contains(&r["pair"].as_str().unwrap()))
    );
    assert_eq!(report["skipped"]["reviewed"], 3);

    for bad in [
        json!(["HH", "HH", "НН"]),
        json!(["HH", "НН", "HX"]),
        json!(["HH", "НН", "HН"]),
        json!(["HH", "НН", "H0"]),
        json!(["HH", "НН", "LT"]),
    ] {
        tune(bad);
        let output = cli(dir, &[&flags[..], &["--patch", "bad"]].concat());
        assert_eq!(output.status.code(), Some(1), "{output:?}");
        assert!(!dir.join("bad").exists());
    }

    check(dir, &["apply", "face", "calibrated"], 0);
    let accepted: Value =
        serde_json::from_slice(&fs::read(dir.join("face/outline.json")).unwrap()).unwrap();
    assert_eq!(accepted["kern"]["TL"], -10);
    assert_eq!(accepted["kern"]["HH"], 40);
    assert_eq!(accepted["kern"]["НН"], 40);
    assert!(accepted["kern"].get("HL").is_none());
}

#[test]
fn axis_clearance_finds_interior_gaps_and_keeps_passing_controls() {
    let temp = tempfile::tempdir().unwrap();
    let dir = temp.path();
    for (style, y) in [("one", 90), ("two", 520)] {
        check(dir, &["init", style, "Moving", "--outline", "--empty"], 0);
        let body = format!(
            r#"<g data-chars="T" data-width="500"><rect x="150" y="300" width="320" height="110"/></g>
        <g data-chars="A" data-width="500"><rect x="25" y="{y}" width="325" height="100"/></g>"#
        );
        fs::write(dir.join("ink.svg"), sheet(&body)).unwrap();
        let patch = check(dir, &["propose", style, "--sheet", "ink.svg"], 0);
        fs::write(dir.join("apply.json"), patch.to_string()).unwrap();
        check(dir, &["apply", style, "apply.json"], 0);
    }
    check(dir, &["weights", "one", "two", "cuts"], 0);
    let font = "cuts/Variable.ttf";
    let all = check(
        dir,
        &["clearance", font, "--all-pairs", "--min-gap", "60"],
        0,
    );
    assert_eq!(all["checked"], 4);
    assert_eq!(all["clear_by_bounds"], 3);
    assert_eq!(all["interior_only"], 1);
    assert_eq!(all["concerns"][0]["pair"], "TA");
    assert_eq!(all["concerns"][0]["priority"], "tight");
    assert_eq!(all["within_one_unit"], 0);
    let close = check(
        dir,
        &["clearance", font, "--all-pairs", "--min-gap", "56"],
        0,
    );
    assert_eq!(close["within_one_unit"], 1);
    assert_eq!(close["concerns"][0]["priority"], "within_one_unit");
    assert_eq!(all["locations"].as_array().unwrap().len(), 7);
    let samples = dir.join("pairs");
    fs::write(&samples, r#"["TA TT","TA"]"#).unwrap();
    let args = [
        "clearance",
        font,
        "--samples",
        "pairs",
        "--min-gap",
        "60",
        "--proof",
        "gaps.html",
    ];
    let focused = check(dir, &args, 0);
    assert_eq!(focused["checked"], 2);
    assert_eq!(focused["locations"].as_array().unwrap().len(), 301);
    let row = &focused["concerns"][0];
    assert_eq!(row["pair"], "TA");
    assert_eq!(row["interior_only"], true);
    assert!((row["readings"][150]["gap"].as_f64().unwrap() - 55.).abs() < 1e-6);
    assert!(row["readings"][0].get("concern").is_none());
    assert!(row["readings"][300].get("concern").is_none());
    assert_eq!(focused["controls"][0]["pair"], "TT");
    assert_eq!(focused["controls"][0]["priority"], "clear");
    assert!(
        (focused["controls"][0]["readings"][150]["gap"]
            .as_f64()
            .unwrap()
            - 180.)
            .abs()
            < 1e-6
    );
    let page = dir.join("gaps.html");
    let html = fs::read_to_string(&page).unwrap();
    assert!(html.contains("Axis clearance") && html.contains("Tightest sample"));
    assert!(!cli(dir, &args).status.success());
    assert_eq!(fs::read_to_string(page).unwrap(), html);
    for bad in [r#"["T A"]"#, r#"["AZ"]"#, r#"[{"text":"TA"}]"#] {
        fs::write(&samples, bad).unwrap();
        assert!(!cli(dir, &args[..6]).status.success());
    }
    assert!(
        !cli(dir, &["clearance", "cuts/Regular.ttf", "--all-pairs"])
            .status
            .success()
    );
}

#[test]
fn family_preserves_mixed_spellings_with_and_without_tabular_figures() {
    let temp = tempfile::tempdir().unwrap();
    let root = temp.path();
    let accept = |dir: &str, patch: &Value| {
        fs::write(root.join("proposed"), patch.to_string()).unwrap();
        check(root, &["apply", dir, "proposed"], 0);
    };
    for (dir, x) in [("light", 60), ("dark", 35)] {
        check(root, &["init", dir, "Chapters", "--outline", "--empty"], 0);
        let body = format!(
            r#"<g data-chars="aă" data-width="500"><rect x="{x}" y="350" width="350" height="350"/></g>
        <g data-chars="ặ" data-width="535"><rect x="{x}" y="220" width="350" height="480"/></g>
        <g data-chars="&#x323;" data-width="200"><circle cx="95" cy="390" r="20"/></g>"#
        ) + &ink("0123456789", 55);
        fs::write(root.join("art.svg"), sheet(&body)).unwrap();
        let art = check(root, &["propose", dir, "--sheet", "art.svg"], 0);
        accept(dir, &art);
    }
    let add = |dir: &str| {
        fs::write(root.join("rules"), json!({"compose":["ặ"]}).to_string()).unwrap();
        accept(dir, &check(root, &["attach", dir, "rules"], 0));
    };
    add("light");
    let fail = cli(root, &["weights", "light", "dark", "missing", "--tnum"]);
    assert!(!fail.status.success());
    assert!(String::from_utf8_lossy(&fail.stderr).contains("Bold needs U+0103 U+0323"));
    assert!(!root.join("missing").exists());
    add("dark");
    let compare = |file: &str, options: &[&str]| {
        let inspect = |word: &str, extra: &[&str]| {
            check(
                root,
                &[&["inspect", file, word], options, extra].concat(),
                0,
            )
        };
        let actual = inspect("ặ", &[]);
        let expected = inspect("ặ", &[]);
        for key in ["id", "advance", "ink"] {
            assert_eq!(actual["glyphs"][0][key], expected["glyphs"][0][key]);
        }
        assert_eq!(actual["glyphs"].as_array().unwrap().len(), 1);
        let off = inspect("ặ", &["--feature", "ccmp=0"]);
        assert_eq!(off["glyphs"].as_array().unwrap().len(), 2);
        assert_eq!(off["glyphs"][1]["advance"], 0);
    };
    let words = root.join("samples");
    fs::write(&words, json!(["ặ", "ă", "ệ"]).to_string()).unwrap();
    let args = [
        "weights",
        "light",
        "dark",
        "cuts",
        "--samples",
        "samples",
        "--tnum",
    ];
    let missing = cli(root, &args);
    assert!(!missing.status.success());
    assert!(String::from_utf8_lossy(&missing.stderr).contains("sample 3"));
    assert!(!root.join("cuts").exists());
    fs::write(&words, json!(["ặ", "ă"]).to_string()).unwrap();
    let report = check(root, &args, 0);
    assert!(
        fs::read_to_string(root.join("cuts/weights.html"))
            .unwrap()
            .contains("ă")
    );
    assert_eq!(report["compositions"], 1);
    for style in ["Regular", "Medium", "Semibold", "Bold"] {
        compare(&format!("cuts/{style}.ttf"), &["--feature", "tnum=1"]);
    }
    for w in ["400", "475", "500", "550", "600", "625", "700"] {
        compare(
            "cuts/Variable.ttf",
            &["--axis", &format!("wght={w}"), "--feature", "tnum=1"],
        );
    }
    for style in ["Regular", "Bold"] {
        let features =
            fs::read_to_string(root.join(format!("cuts/Sources/{style}.ufo/features.fea")))
                .unwrap();
        assert!(features.contains("feature tnum") && features.contains("feature ccmp"));
    }
    check(root, &["sizes", "light", "dark", "sizes"], 0);
    compare("sizes/Variable.ttf", &["--axis", "opsz=27"]);
}

#[test]
fn shared_kerning_survives_family_handoff_but_excludes_a_one_master_exception() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    for (style, x, pairs) in [
        ("one", 52, json!({"AV":-30,"ÀV":-30,"ÁV":-30})),
        (
            "two",
            42,
            json!({"AV":-10,"ÀV":-10,"ÁV":-25,"AW":-20,"ÀW":-20}),
        ),
    ] {
        check(dir, &["init", style, "Accent", "--outline", "--empty"], 0);
        fs::write(
            dir.join("sheet.svg"),
            sheet(&(ink("AÀÁ", x) + &ink("VW", 70))),
        )
        .unwrap();
        fs::write(dir.join("pairs"), pairs.to_string()).unwrap();
        let ink = check(
            dir,
            &["propose", style, "--sheet", "sheet.svg", "--kern", "pairs"],
            0,
        );
        fs::write(dir.join("patch"), ink.to_string()).unwrap();
        check(dir, &["apply", style, "patch"], 0);
    }
    let report = check(dir, &["weights", "one", "two", "cuts"], 0);
    assert_eq!(
        report["kerning_classes"]["left"],
        json!({"classes":2,"characters":3})
    );
    assert_eq!(report["implicit_zero_pairs"]["first"], json!(["AW", "ÀW"]));
    let kit = check(
        dir,
        &["pack", "one", "--weights", "two", "--source", "family.json"],
        0,
    );
    let source = fs::read(dir.join("family.json")).unwrap();
    let file: Value = serde_json::from_slice(&source).unwrap();
    assert_eq!(file["shared_kerning"], true);
    let restored = check(dir, &["unpack", "family.json", "copy"], 0);
    assert_eq!(restored["sha256"], kit["sha256"]);
    assert_eq!(report["sha256"], kit["sha256"]);
    let position = |pair: &str| {
        let sample = check(
            dir,
            &[
                "inspect",
                "copy/Cuts/Variable.ttf",
                pair,
                "--axis",
                "wght=550",
            ],
            0,
        );
        sample["glyphs"][1]["x"].as_i64().unwrap()
    };
    assert_eq!(position("AV"), 400);
    assert_eq!(position("ÀV"), 400);
    assert_eq!(position("AW"), 410);
    assert_eq!(position("ÀW"), 410);
    assert_eq!(position("ÁW"), 420);
    assert!(position("ÁV") < 400);
}

#[test]
fn review_detects_a_bold_only_redraw_and_shift_at_the_requested_location() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    for (style, top, adjustment) in [("one", 90, -30), ("two", 40, -20), ("edit", 60, -40)] {
        check(dir, &["init", style, "Moving", "--outline", "--empty"], 0);
        let body = ink("A", 50)
            .replace("670", "500")
            .replace(r#"y="20""#, &format!(r#"y="{top}""#));
        fs::write(dir.join("sheet.svg"), sheet(&(body + &ink("V", 70)))).unwrap();
        fs::write(dir.join("pairs"), json!({"AV":adjustment}).to_string()).unwrap();
        let patch = check(
            dir,
            &["propose", style, "--sheet", "sheet.svg", "--kern", "pairs"],
            0,
        );
        fs::write(dir.join("patch"), patch.to_string()).unwrap();
        check(dir, &["apply", style, "patch"], 0);
    }
    for (master, out) in [("two", "old"), ("edit", "new")] {
        check(dir, &["weights", "one", master, out], 0);
    }
    let base = [
        "check",
        "old/Variable.ttf",
        "new/Variable.ttf",
        "plan",
        "--samples",
        "lines",
    ];
    fs::write(dir.join("lines"), r#"["AVAVA","VV"]"#).unwrap();
    fs::write(
        dir.join("plan"),
        r#"{"version":1,"preserve_ink_bounds":true}"#,
    )
    .unwrap();
    let same = check(dir, &base, 0);
    assert_eq!(same["settings"]["axes"][0]["wght"]["value"], 400.);
    assert_eq!(same["actual"]["unchanged"], 3);
    let at = ["--axis", "wght=550", "--language", "en"];
    let mismatch = check(
        dir,
        &[&base[..], &at, &["--proof", "check.html"]].concat(),
        1,
    );
    assert!(!mismatch.to_string().contains("AVAVA"));
    assert_eq!(mismatch["unexpected"]["redrawn"], json!(["A"]));
    assert_eq!(mismatch["settings"]["axes"][1]["wght"]["normalized"], 8192);
    assert_eq!(mismatch["settings"]["language"], "en");
    let bounds = &mismatch["changed_ink_bounds"]["A"];
    assert_eq!(
        bounds[0][3].as_f64().unwrap() - bounds[1][3].as_f64().unwrap(),
        10.
    );
    let shifted = mismatch["shifted"].as_array().unwrap();
    assert_eq!(shifted.len(), 1);
    assert_eq!(shifted[0]["sample"]["index"], 0);
    let advances = &shifted[0]["advances"];
    assert_eq!(
        advances[0].as_i64().unwrap() - advances[1].as_i64().unwrap(),
        20
    );
    let html = fs::read_to_string(dir.join("check.html")).unwrap();
    assert!(html.contains("AVAVA") && html.contains(r#""ink":[0]"#));
    fs::write(dir.join("plan"), r#"{"version":1,"redrawn":["A"]}"#).unwrap();
    let accepted = check(dir, &[&base[..], &at, &["--feature", "kern=0"]].concat(), 0);
    assert_eq!(accepted["settings"]["features"]["kern"], 0);
    let mut plan = json!({"version":2,"axis":"wght","language":"en","features":{"kern":0},"cases":[
        {"at":[400],"expect":{"version":1}},
        {"at":[550,700],"expect":{"version":1,"redrawn":["A"]}}
    ]});
    let save = |data: &Value| fs::write(dir.join("plan"), data.to_string()).unwrap();
    save(&plan);
    let family = check(dir, &base, 0);
    assert_eq!(family["locations"][1], accepted);
    assert_eq!(family["locations"][0]["actual"], same["actual"]);
    assert!(!family.to_string().contains("AVAVA"));
    // Mark the interior location as unchanged. Still inspect the end.
    plan["cases"][0]["at"] = json!([400, 550]);
    plan["cases"][1]["at"] = json!([700]);
    save(&plan);
    let failed = check(dir, &[&base[..], &["--proof", "series.html"]].concat(), 1);
    assert_eq!(failed["matches"], false);
    assert_eq!(failed["locations"][0]["matches"], true);
    assert_eq!(
        failed["locations"][1]["unexpected"]["redrawn"],
        json!(["A"])
    );
    assert_eq!(failed["locations"][2]["matches"], true);
    let html = fs::read_to_string(dir.join("series.html")).unwrap();
    assert!(html.contains("AVAVA") && html.contains("Review locations"));
    let reject = |bad: &Value, flags: &[&str]| {
        save(bad);
        let output = cli(
            dir,
            &[&base[..], flags, &["--proof", "broken.html"]].concat(),
        );
        assert!(!output.status.success());
        assert!(
            output.stdout.is_empty() && !dir.join("broken.html").exists(),
            "{bad} {flags:?}"
        );
    };
    reject(&plan, &["--axis", "wght=500"]);
    for invalid in [
        json!([]),
        json!([400, 700]),
        json!([550, 550.001]),
        json!([400, 710]),
        json!((400..=432).collect::<Vec<_>>()),
    ] {
        let mut bad = plan.clone();
        bad["cases"][0]["at"] = invalid;
        reject(&bad, &[]);
    }
    plan["cases"][0]["expect"]["redrow"] = json!(["A"]);
    reject(&plan, &[]);
    fs::write(dir.join("plan"), r#"{"version":1}"#).unwrap();
    for flags in [
        &["--axis", "wght=800"][..],
        &["--axis", "wght=500", "--axis", "wght=700"],
        &["--feature", "xxxx=1"],
    ] {
        let failure = cli(dir, &[&base[..], flags, &["--proof", "bad.html"]].concat());
        assert!(!failure.status.success());
        assert!(!dir.join("bad.html").exists());
    }
}
#[test]
fn fused_accents_require_two_named_sources_and_one_surviving_upper_contour() {
    let temp = project();
    let dir = temp.path();
    let source = |gap: i32| {
        let mut body = String::from(
            r##"<defs>
            <g id="ridge"><rect x="90" y="80" width="180" height="56"/></g>
            <g id="wave"><circle cx="0" cy="95" r="45"/></g></defs>"##,
        );
        // Ễ has two top marks. The other samples have a single accent,
        // an upper and lower mark, or two deliberately unified strokes.
        for c in ['Ễ', 'Ê', 'Ệ', 'Ẫ'] {
            let accents = if c == 'Ẫ' {
                r#"<rect x="90" y="80" width="270" height="56"/>"#.into()
            } else {
                format!(
                    r##"<use href="#ridge"/><use href="#wave" x="{}"/>"##,
                    315 + gap
                )
            };
            body.push_str(&format!(
                r#"<g data-chars="{c}" data-width="500">
                <rect x="55" y="195" width="375" height="470"/>{accents}</g>"#
            ));
        }
        fs::write(dir.join("sheet.svg"), sheet(&body)).unwrap();
    };
    let sketch = |dest: &str, code| {
        check(
            dir,
            &[
                "sketch",
                "face",
                "sheet.svg",
                "--strict",
                "--proof",
                dest,
                "--patch",
                "candidate",
            ],
            code,
        )
    };
    source(-10);
    let merged = sketch("unsafe.html", 1);
    assert_eq!(merged["lint"]["warnings"], 1);
    let only = &merged["outline_review"]["findings"][0];
    assert_eq!(only["kind"], "fused_accent");
    assert_eq!(only["group"], "Ễ");
    assert_eq!(only["measurement"]["parts"], json!(["ridge", "wave"]));
    assert!(!dir.join("candidate").exists());
    source(5);
    let crowded = sketch("near.png", 1);
    assert_eq!(
        crowded["outline_review"]["findings"][0]["kind"],
        "crowded_accent"
    );
    assert!(!dir.join("candidate").exists());
    source(40);
    let separated = sketch("apart.png", 0);
    assert_eq!(separated["lint"]["warnings"], 0);
    assert!(dir.join("candidate").exists());
}

#[test]
fn a_brief_contact_between_the_named_cuts_blocks_both_axes() {
    let temp = tempfile::tempdir().unwrap();
    let dir = temp.path();
    for (style, x, y) in [("one", 130, 30), ("two", 130, 510), ("safe", 130, 12)] {
        check(dir, &["init", style, "Orbit", "--outline", "--empty"], 0);
        let svg = sheet(&format!(
            r#"<g data-chars="i" data-width="600">
        <rect x="255" y="300" width="90" height="400"/>
        <path d="M125 66L148 90L125 116L102 90Z"/>
        <circle cx="{x}" cy="{y}" r="21"/></g>"#
        ));
        let file = format!("{style}.svg");
        fs::write(dir.join(&file), svg).unwrap();
        let patch = check(dir, &["propose", style, "--sheet", &file], 0);
        fs::write(dir.join("patch"), patch.to_string()).unwrap();
        check(dir, &["apply", style, "patch"], 0);
    }
    let projects = check(dir, &["masters", "one", "two", "--proof", "show.html"], 1);
    let sheets = check(
        dir,
        &["masters", "one", "--sheets", "one.svg", "two.svg"],
        1,
    );
    assert_eq!(projects["issues"], sheets["issues"]);
    let issue = &projects["issues"][0];
    assert_eq!(issue["character"], "i");
    assert_eq!(issue["percent"], 12.5);
    assert!(issue["message"].as_str().unwrap().contains("near SVG"));
    assert_eq!(projects["contour_intervals"], 16384);
    for (command, coordinate) in [("weights", "wght 437.5"), ("sizes", "opsz 19.5")] {
        let invalid = cli(dir, &[command, "one", "two", "cuts"]);
        assert_eq!(invalid.status.code(), Some(1));
        assert!(String::from_utf8_lossy(&invalid.stderr).contains(coordinate));
        assert!(!dir.join("cuts").exists());
    }
    let pack = cli(dir, &["pack", "one", "--weights", "two", "unsafe.html"]);
    assert!(!pack.status.success() && !dir.join("unsafe.html").exists());
    let control = check(dir, &["weights", "one", "safe", "pass"], 0);
    assert_eq!(control["contour_intervals"], 16384);
}

#[test]
fn missing_members_precede_contour_errors_and_distinguish_stale_originals() {
    let root = project();
    let dir = root.path();
    let accepted = sheet(&format!(
        r#"<g id="art">{}{}</g>"#,
        ink("AА", 30),
        ink("B", 30)
    ));
    fs::write(dir.join("first.svg"), &accepted).unwrap();
    let patch = check(dir, &["propose", "face", "--sheet", "first.svg"], 0);
    fs::write(dir.join("first.json"), patch.to_string()).unwrap();
    check(dir, &["apply", "face", "first.json"], 0);
    let broken = r#"<g data-char="Ә" data-width="420"><path d="M0 0L9 9L0 9L9 0Z"/></g>"#;
    fs::write(dir.join("new.svg"), sheet(broken)).unwrap();
    for command in [
        vec!["propose", "face", "--sheet", "new.svg"],
        vec![
            "sketch", "face", "new.svg", "--proof", "bad.png", "--patch", "bad.json",
        ],
    ] {
        for previous in [None, Some("first.svg"), Some("new.svg")] {
            let mut args = command.clone();
            if let Some(file) = previous {
                args.extend(["--from", file]);
            }
            let out = cli(dir, &args);
            assert!(!out.status.success() && out.stdout.is_empty());
            let diagnostic: Value = serde_json::from_slice(&out.stderr).unwrap();
            let message = diagnostic["error"].as_str().unwrap();
            if previous == Some("new.svg") {
                assert!(message.contains("stale --from") && !message.contains("drop"));
            } else {
                for part in [
                    "drop",
                    "3 characters",
                    "2 of 2",
                    "AА",
                    "U+0042",
                    "--unite",
                    "--add",
                    "--from",
                ] {
                    assert!(message.contains(part), "{message}");
                }
            }
        }
    }
    assert!(!dir.join("bad.png").exists() && !dir.join("bad.json").exists());
    let partial = accepted
        .replace("AА", "A")
        .replace("</svg>", &format!("{broken}</svg>"));
    fs::write(dir.join("partial.svg"), partial).unwrap();
    let error = cli(
        dir,
        &[
            "propose",
            "face",
            "--sheet",
            "partial.svg",
            "--from",
            "first.svg",
        ],
    );
    assert!(String::from_utf8_lossy(&error.stderr).contains("U+0410"));
    let all = accepted.replace(
        "</svg>",
        &format!("{broken}{}</svg>", broken.replace('Ә', "Ұ")),
    );
    fs::write(dir.join("all.svg"), all).unwrap();
    let report = check(
        dir,
        &[
            "sketch",
            "face",
            "all.svg",
            "--from",
            "first.svg",
            "--proof",
            "all.png",
            "--patch",
            "bad.json",
        ],
        1,
    );
    assert_eq!(report["issues"][0]["group"], "Ә");
    assert_eq!(report["issues"][1]["group"], "Ұ");
    assert!(dir.join("all.png").is_file() && !dir.join("bad.json").exists());
    assert_eq!(
        fs::read_to_string(dir.join("face/art/sheet.svg")).unwrap(),
        accepted
    );
}
