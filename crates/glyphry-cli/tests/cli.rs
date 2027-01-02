use std::process::{Command, Output};

fn run(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_glyphry"))
        .args(args)
        .output()
        .expect("run the workspace binary")
}

#[cfg(unix)]
#[test]
fn a_reader_can_stop_early() {
    use std::process::Stdio;
    let font = concat!(env!("CARGO_MANIFEST_DIR"), "/../../vendor/inter/roman.ttf");
    let mut child = Command::new(env!("CARGO_BIN_EXE_glyphry"))
        .args(["paths", font, &"A".repeat(256)])
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    drop(child.stdout.take());
    let out = child.wait_with_output().unwrap();
    assert!(out.status.success());
    assert!(out.stderr.is_empty());
}

#[test]
fn discovery_reports_the_linked_sdk() {
    let output = run(&["describe"]);
    assert!(output.status.success());
    assert!(output.stderr.is_empty());
    let body = String::from_utf8(output.stdout).unwrap();
    assert!(body.contains(glyphry::VERSION));
}

#[test]
fn help_and_version_are_available_without_a_project() {
    for flag in ["--help", "-h", "--version", "-V"] {
        let output = run(&[flag]);
        assert!(output.status.success());
        assert!(output.stderr.is_empty());
        let text = String::from_utf8(output.stdout).unwrap();
        assert!(text.contains("glyphry"));
    }
}

#[test]
fn invalid_invocations_do_not_echo_user_input() {
    for args in [&[][..], &["private"], &["describe", "private"]] {
        let output = run(args);
        assert_eq!(output.status.code(), Some(2));
        assert!(output.stdout.is_empty());
        let error = String::from_utf8(output.stderr).unwrap();
        assert!(error.contains("invalid_arguments"));
        assert!(!error.contains("private"));
    }
}

#[test]
fn installed_guide_and_capabilities_agree() {
    let desc: serde_json::Value = serde_json::from_slice(&run(&["describe"]).stdout).unwrap();
    let help = String::from_utf8(run(&["--help"]).stdout).unwrap();
    for command in desc["commands"].as_array().unwrap() {
        let name = command.as_str().unwrap();
        assert!(
            help.lines()
                .any(|line| line.split_whitespace().next() == Some(name))
        );
    }
    assert!(
        String::from_utf8(run(&["guide"]).stdout)
            .unwrap()
            .contains("glyphry init")
    );
    let doctor: serde_json::Value = serde_json::from_slice(&run(&["doctor"]).stdout).unwrap();
    assert!(doctor["matches_pins"]["ttf"].is_boolean());
}

#[test]
fn installed_skill_is_versioned_and_never_overwrites_local_guidance() {
    let parent = tempfile::tempdir().unwrap();
    let dest = parent.path().join("glyphry/SKILL.md");
    let args = ["skill", parent.path().to_str().unwrap()];
    let info: serde_json::Value = serde_json::from_slice(&run(&["describe"]).stdout).unwrap();
    let export: serde_json::Value = serde_json::from_slice(&run(&args).stdout).unwrap();
    let skill = std::fs::read_to_string(&dest).unwrap();
    assert!(skill.starts_with("---\nname: glyphry\ndescription: "));
    assert!(skill.contains(&format!("  version: \"{}\"", info["skill"]["version"])));
    assert_eq!(export["version"], info["skill"]["version"]);
    assert_eq!(export["bytes"], skill.len());
    assert_eq!(
        info["handoffs"],
        serde_json::json!([
            "glyphry-outline/1",
            "glyphry-outline/2",
            "glyphry-masters/1"
        ])
    );
    std::fs::write(&dest, "local guidance").unwrap();
    assert!(!run(&args).status.success());
    assert_eq!(std::fs::read_to_string(&dest).unwrap(), "local guidance");
}

#[test]
fn a_managed_compiler_cannot_fall_back_to_another_python() {
    let out = Command::new(env!("CARGO_BIN_EXE_glyphry"))
        .env("GLYPHRY_PYTHON", "python3")
        .arg("doctor")
        .output()
        .unwrap();
    assert!(out.status.success());
    let doctor: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
    assert!(doctor["installed"].is_null());
    assert_eq!(doctor["matches_pins"]["ttf"], false);
    assert_eq!(doctor["matches_pins"]["web"], false);
}

#[test]
fn web_help_explains_selection_cost_and_installation() {
    for command in ["web", "web-plan", "web-update"] {
        let output = run(&[command, "--help"]);
        assert!(output.status.success());
        let text = String::from_utf8(output.stdout).unwrap();
        for term in [
            "web-plan",
            "web-update",
            "next-kit",
            "max_bytes",
            "preview_files",
            "--bind 127.0.0.1",
        ] {
            assert!(text.contains(term));
        }
    }
}

#[test]
fn anchor_help_supplies_a_complete_repair_project() {
    let output = run(&["anchors", "--help"]);
    assert!(output.status.success());
    let text = String::from_utf8(output.stdout).unwrap();
    for word in [
        "additions.json",
        "notice_sha256",
        "source_sha256",
        "unchecked_marks",
        "preview",
    ] {
        assert!(text.contains(word), "{word}");
    }
    assert_eq!(
        text,
        String::from_utf8(run(&["help", "anchors"]).stdout).unwrap()
    );
}

#[test]
fn family_guide_and_actual_terminal_overhang() {
    let dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../arcade/rally/fonts");
    let preview = run(&["show", dir.to_str().unwrap(), "ПИТ-СТОП"]);
    assert!(preview.status.success());
    let output = String::from_utf8(preview.stdout).unwrap();
    let (regular, italic) = output.split_once("\n\n").unwrap();
    for (block, style, width) in [(regular, "Regular", 60), (italic, "Italic", 61)] {
        let mut lines = block.lines();
        assert_eq!(lines.next(), Some(style));
        assert_eq!(
            lines.map(|l| l.chars().count()).collect::<Vec<_>>(),
            vec![width; 8]
        );
    }
    let help = String::from_utf8(run(&["init", "--help"]).stdout).unwrap();
    for term in [
        "--styles",
        "family.json",
        "match_advances",
        "spacing",
        "BoldItalic",
    ] {
        assert!(help.contains(term), "{term}");
    }
}

#[test]
fn family_starter_proposes_a_for_every_selected_style_without_touching_the_source() {
    use serde_json::{Value, json};
    use std::fs;
    let root = tempfile::tempdir().unwrap();
    for styles in [
        "Regular,Bold",
        "Regular,Italic",
        "Regular,BoldItalic",
        "Regular,Bold,Italic",
        "Regular,Bold,BoldItalic",
        "Regular,Italic,BoldItalic",
        "Italic,BoldItalic,Bold,Regular",
    ] {
        let dir = root.path().join(styles);
        let path = dir.to_str().unwrap();
        let result = run(&["init", path, "Toy Press", "--styles", styles]);
        assert!(result.status.success(), "{styles}: {result:?}");
        let readme = fs::read_to_string(dir.join("README.md")).unwrap();
        assert!(readme.contains("glyphry propose . changes.json > first.patch"));
        assert!(readme.contains("glyphry preview . first.patch \"A AA\" first.svg"));
        assert!(readme.contains("array index 11"));

        let source = dir.join("family.json");
        let before = fs::read(&source).unwrap();
        let cuts: Value = serde_json::from_slice(&before).unwrap();
        let file = dir.join("changes.json");
        let result = run(&["propose", path, file.to_str().unwrap()]);
        assert!(result.status.success(), "{styles}: {result:?}");
        let patch: Value = serde_json::from_slice(&result.stdout).unwrap();
        assert_eq!(
            patch["styles"].as_object().unwrap().len(),
            styles.split(',').count()
        );
        for style in styles.split(',') {
            assert!(readme.contains(&format!("`{style}`")));
            assert_eq!(cuts[style]["art"], json!({" ":vec!["...";16]}));
            let edits = patch["styles"][style].as_array().unwrap();
            assert_eq!(edits.len(), 1);
            assert_eq!(edits[0]["target"], "A");
            let rows = edits[0]["after"].as_array().unwrap();
            assert_eq!(rows.len(), 16);
            for (i, row) in rows.iter().enumerate() {
                assert_eq!(row.as_str().unwrap().contains('#'), (3..12).contains(&i));
            }
            assert_eq!(
                rows[3].as_str().unwrap().starts_with("...."),
                style.contains("Italic")
            );
            assert_eq!(
                rows[3].as_str().unwrap().contains("####"),
                style.starts_with("Bold")
            );
        }
        assert_eq!(fs::read(source).unwrap(), before);
        assert!(!dir.join("dist").exists());
    }
}

#[test]
fn grid_starts_blank_without_a_family_example() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path().join("grid");
    assert!(
        run(&["init", dir.to_str().unwrap(), "Toy Press"])
            .status
            .success()
    );
    assert!(dir.join("art.json").exists());
    assert!(!dir.join("changes.json").exists());
    assert!(
        std::fs::read_to_string(dir.join("README.md"))
            .unwrap()
            .contains("array index 11")
    );
}

#[test]
fn propose_help_and_two_illustrated_drawings() {
    let help = run(&["propose", "fake-dir", "--help"]);
    assert!(help.status.success());
    assert!(
        String::from_utf8(help.stdout)
            .unwrap()
            .contains("Draw smooth letters")
    );
    let orbit = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../outlines/orbit");
    let project = orbit.join("fonts");
    let letter = orbit.join("split.svg");
    let zero = orbit.join("diamond.svg");
    let args = [
        "propose",
        project.to_str().unwrap(),
        "OО",
        letter.to_str().unwrap(),
        "0",
        zero.to_str().unwrap(),
    ];
    let output = run(&args);
    assert!(output.status.success());
    let patch: Vec<glyphry::outline::Proposal> = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(patch.len(), 2);
    assert_eq!(patch[0].group, "OО");
    assert_eq!(patch[1].group, "0");
    assert_eq!(patch[0].source_sha256, patch[1].source_sha256);
    assert!(!run(&args[..5]).status.success());
}

#[test]
fn compare_samples_keeps_private_text_out_of_results_and_diagnostics() {
    use std::io::Write;
    use std::process::Stdio;
    let font = concat!(env!("CARGO_MANIFEST_DIR"), "/../../arcade/pip/revised.ttf");
    let check = |samples: &str| {
        let mut child = Command::new(env!("CARGO_BIN_EXE_glyphry"))
            .args(["compare-text", font, font, "--samples", "-"])
            .stdin(Stdio::piped())
            .stderr(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        child
            .stdin
            .take()
            .unwrap()
            .write_all(samples.as_bytes())
            .unwrap();
        let result = child.wait_with_output().unwrap();
        for stream in [&result.stdout, &result.stderr] {
            assert!(!String::from_utf8_lossy(stream).contains("Vera"));
        }
        result
    };
    let matched = check(r#"["Vera","00"]"#);
    assert!(matched.status.success());
    let report: serde_json::Value = serde_json::from_slice(&matched.stdout).unwrap();
    assert_eq!(report["checked"], 2);
    assert_eq!(report["matches"], true);
    for samples in [
        r#"["Vera", "Ж🪷"]"#,
        r#"["Vera",""]"#,
        r#"["Vera\n00"]"#,
        r#"["Vera",1]"#,
        "[]",
        "Vera",
    ] {
        let error = check(samples);
        assert!(!error.status.success());
        assert!(error.stdout.is_empty());
        assert!(
            serde_json::from_slice::<serde_json::Value>(&error.stderr).unwrap()["error"]
                .is_string()
        );
    }
}

#[test]
fn redraw_help_explains_the_new_family_and_plain_svg_workflow() {
    let output = run(&["redraw", "--help"]);
    assert!(output.status.success());
    let help = String::from_utf8(output.stdout).unwrap();
    for term in [
        "--from",
        "OFL.txt",
        "--inkscape",
        "Plain SVG",
        "control bounds",
        "glyphry preview",
        "glyphry apply",
    ] {
        assert!(help.contains(term), "{term} missing");
    }
}

#[test]
fn accept_explicit_codepoints_without_registering_keyboard_aliases() {
    let root = tempfile::tempdir().unwrap();
    let input = root.path().join("study");
    let dir = input.to_str().unwrap();
    let page = input.join("diamond.svg");
    let svg = page.to_str().unwrap();
    let dest = root.path().join("copy.svg");
    assert!(run(&["init", dir, "Evening", "--outline"]).status.success());
    let result = run(&["redraw", dir, "U+0041", dest.to_str().unwrap()]);
    assert!(result.status.success());
    assert_eq!(
        std::fs::read(&dest).unwrap(),
        std::fs::read(input.join("art/A.svg")).unwrap()
    );
    let propose = |group: &str| run(&["propose", dir, "--add", group, svg, "--tabular", group]);
    let icons = propose("U+E701");
    assert!(
        icons.status.success(),
        "{}",
        String::from_utf8_lossy(&icons.stderr)
    );
    let patch: serde_json::Value = serde_json::from_slice(&icons.stdout).unwrap();
    assert_eq!(patch["add"], "\u{E701}");
    assert_eq!(patch["tabular"], "\u{E701}");
    assert_eq!(patch["file"], "uE701.svg");
    let group = propose("u+e120,U+F0000,U+10FFFD");
    let patch: serde_json::Value = serde_json::from_slice(&group.stdout).unwrap();
    assert_eq!(patch["add"], "\u{E120}\u{F0000}\u{10FFFD}");
    for value in [
        "U+E71",
        "U+1234567",
        "U+E1x0",
        "u+D800",
        "U+110000",
        "U+1F340,moon",
        "U+E000,",
        "U++0041",
    ] {
        let failed = propose(value);
        assert!(
            !failed.status.success() && failed.stdout.is_empty(),
            "{value}"
        );
        assert!(String::from_utf8_lossy(&failed.stderr).contains("Unicode scalar"));
    }
    let literal = propose("literal:U+E713");
    let patch: serde_json::Value = serde_json::from_slice(&literal.stdout).unwrap();
    assert_eq!(patch["add"], "U+E713");
}

#[test]
fn named_art_and_literal_groups_have_distinct_targets() {
    let help = run(&["icons", "--help"]);
    let body = String::from_utf8(help.stdout).unwrap();
    for example in ["--icons", "--proof", "@key", "before", "literal:"] {
        assert!(body.contains(example), "{example}");
    }
    let root = tempfile::tempdir().unwrap();
    let project = root.path().join("bag");
    let dir = project.to_str().unwrap();
    assert!(run(&["init", dir, "Bag", "--outline"]).status.success());
    let file = root.path().join("gem.svg");
    std::fs::copy(project.join("diamond.svg"), &file).unwrap();
    let list = root.path().join("list.json");
    std::fs::write(
        &list,
        r#"{"icons":{"gem":{"code":"U+E120","label":"Gem"}}}"#,
    )
    .unwrap();
    let icons = run(&["propose", dir, "--icons", list.to_str().unwrap()]);
    let old = run(&["propose", dir, "--add", "@gem", file.to_str().unwrap()]);
    assert!(icons.status.success() && old.status.success());
    let mut patch: Vec<serde_json::Value> = serde_json::from_slice(&icons.stdout).unwrap();
    patch.push(serde_json::from_slice(&old.stdout).unwrap());
    let path = root.path().join("both.json");
    std::fs::write(&path, serde_json::to_vec(&patch).unwrap()).unwrap();
    let save = root.path().join("proof.html");
    let review = || {
        run(&[
            "icons",
            dir,
            path.to_str().unwrap(),
            "--proof",
            save.to_str().unwrap(),
        ])
    };
    let output = review();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    assert!(!review().status.success());
    let report: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(report["map"]["gem"], "\u{e120}");
    assert!(
        run(&["apply", dir, path.to_str().unwrap()])
            .status
            .success()
    );
    let copy = root.path().join("copy.svg");
    assert!(
        run(&["redraw", dir, "@gem", copy.to_str().unwrap()])
            .status
            .success()
    );
    assert_eq!(std::fs::read(copy).unwrap(), std::fs::read(file).unwrap());
    let zero = project.join("art/zero.svg");
    let change = |key: &str| run(&["propose", dir, key, zero.to_str().unwrap()]);
    let ambiguous = change("@gem");
    assert!(!ambiguous.status.success());
    assert!(String::from_utf8_lossy(&ambiguous.stderr).contains("literal:@gem"));
    for (key, group) in [("literal:@gem", "@gem"), ("U+E120", "\u{e120}")] {
        let output = change(key);
        let patch: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
        assert_eq!(patch["group"], group);
    }
}

#[test]
fn compare_spelling_pairs_at_the_requested_weight_without_exposing_text() {
    use std::fs;
    let root = tempfile::tempdir().unwrap();
    let input = root.path().join("pairs.json");
    let page = root.path().join("proof.html");
    let font = concat!(env!("CARGO_MANIFEST_DIR"), "/../../vendor/inter/roman.ttf");
    fs::write(&input, r#"[["O","0"],["Private","<tag>"],["I","l"]]"#).unwrap();
    let call = |weight: &str| {
        run(&[
            "distinguish",
            font,
            "--samples",
            input.to_str().unwrap(),
            "--sizes",
            "16,31",
            "--axis",
            weight,
            "--feature",
            "kern=0",
            "--proof",
            page.to_str().unwrap(),
        ])
    };
    let out = call("wght=400");
    assert!(out.status.success(), "{out:?}");
    assert!(out.stderr.is_empty());
    let output = String::from_utf8(out.stdout).unwrap();
    assert!(!output.contains("Private"));
    let report: serde_json::Value = serde_json::from_str(&output).unwrap();
    assert_eq!(report["checked"], 3);
    assert_eq!(report["settings"]["features"][0][0], "kern");
    let source = fs::read_to_string(&page).unwrap();
    assert!(source.contains("Private"));
    assert!(!source.contains("<tag>"));
    assert!(!call("wght=750").status.success());
    assert_eq!(fs::read_to_string(&page).unwrap(), source);
    fs::rename(&page, root.path().join("previous.html")).unwrap();
    let other = call("wght=750");
    assert!(other.status.success(), "{other:?}");
    let changed: serde_json::Value = serde_json::from_slice(&other.stdout).unwrap();
    assert_ne!(
        report["pairs"][0]["readings"],
        changed["pairs"][0]["readings"]
    );
    assert!(
        !run(&[
            "distinguish",
            font,
            "--samples",
            input.to_str().unwrap(),
            "--sizes",
            "2"
        ])
        .status
        .success()
    );
}

#[test]
fn score_numbered_png_readings_without_copy_in_the_report() {
    use serde_json::{Value, json};
    use std::fs;
    let a = concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../arcade/port/PortPicnic.ttf"
    );
    let b = concat!(env!("CARGO_MANIFEST_DIR"), "/../../arcade/pip/revised.ttf");
    let dir = tempfile::tempdir().unwrap();
    let samples = dir.path().join("labels.json");
    fs::write(&samples, r#"["Зоя","Эоя","3оя","Тася"]"#).unwrap();
    let page = dir.path().join("trial.png");
    let file = dir.path().join("report.json");
    let review = dir.path().join("answer.json");
    let args = [
        "audition",
        a,
        b,
        "--samples",
        samples.to_str().unwrap(),
        "--sizes",
        "17",
        "--rotate",
        "1",
        "--proof",
        page.to_str().unwrap(),
    ];
    let out = run(&args);
    assert!(out.status.success(), "{out:?}");
    let before = fs::read(&page).unwrap();
    assert!(before.starts_with(b"\x89PNG"));
    assert!(!run(&args).status.success());
    assert_eq!(fs::read(&page).unwrap(), before);
    assert!(!run(&args[..9]).status.success());
    let report: Value = serde_json::from_slice(&out.stdout).unwrap();
    fs::write(&file, &out.stdout).unwrap();
    let key = &report["transcription"];
    let response = json!({"sheet":key["sheet"],"readings":["Зоя","PRIVATE","3оя",null]});
    fs::write(&review, response.to_string()).unwrap();
    let score = run(&[
        "tally",
        file.to_str().unwrap(),
        review.to_str().unwrap(),
        "--samples",
        samples.to_str().unwrap(),
    ]);
    assert!(score.status.success());
    let result: Value = serde_json::from_slice(&score.stdout).unwrap();
    assert_eq!(
        result["by_font"][key["font_order"][1].as_u64().unwrap() as usize - 1]["transcriptions"]["misses"],
        json!({"2":1})
    );
    for v in [&report, &result] {
        assert!(!v.to_string().contains("PRIVATE"));
        assert!(!v.to_string().contains("Зоя"));
    }
}

#[test]
fn spellings_keep_the_same_report_with_a_private_proof() {
    let dir = tempfile::tempdir().unwrap();
    let labels = dir.path().join("labels.json");
    let proof = dir.path().join("read.html");
    let font = concat!(env!("CARGO_MANIFEST_DIR"), "/../../vendor/inter/roman.ttf");
    std::fs::write(&labels, r#"["PRIVATE </script><i>name","MỘC","é"]"#).unwrap();
    let opts = [
        "inspect",
        font,
        "--samples",
        labels.to_str().unwrap(),
        "--axis",
        "wght=533",
        "--language",
        "vi",
    ];
    let plain = run(&opts);
    let full = [opts.as_slice(), &["--proof", proof.to_str().unwrap()]].concat();
    let output = run(&full);
    assert!(output.status.success(), "{output:?}");
    assert_eq!(output.stdout, plain.stdout);
    let value: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(value["axes"]["wght"]["value"], 533.);
    assert_eq!(value["checked"], 3);
    assert!(!value.to_string().contains("PRIVATE"));
    let html = std::fs::read_to_string(&proof).unwrap();
    assert!(!html.contains("</script><i>name"));
    assert!(html.contains("PRIVATE \\u003c/script>"));
    assert!(!run(&full).status.success());
    assert_eq!(std::fs::read_to_string(proof).unwrap(), html);
}
