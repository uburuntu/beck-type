use super::*;
use crate::{apply, build, outline, write};
use std::fs;

const ART: &str = r##"<svg xmlns="http://www.w3.org/2000/svg">
<defs><g id="bulb"><rect x="30" y="10" width="450" height="660" rx="70"/></g></defs>
<g data-chars="OО0" data-width="530"><use href="#bulb"/></g>
<g data-chars="I" data-width="250"><rect width="150" height="690" x="50"/></g>
</svg>"##;

fn source() -> (tempfile::TempDir, std::path::PathBuf) {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path().join("original");
    outline::init_empty(&dir, "Train Window").unwrap();
    let patch = sheet::propose(&dir, ART, None, None, Some("0"), Some(br#"{"OI":-12}"#)).unwrap();
    apply(&dir, &serde_json::to_vec(&patch).unwrap()).unwrap();
    (root, dir)
}

#[test]
fn exact_hand_edit_survives_without_copying_unrelated_files() {
    let (root, dir) = source();
    let file = dir.join("art/u0049.svg");
    let mut ink = fs::read_to_string(&file).unwrap();
    ink.push_str("\r\n");
    fs::write(&file, &ink).unwrap();
    let text = fs::read_to_string(dir.join("outline.json")).unwrap();
    fs::write(dir.join("outline.json"), format!("\n{text}\t\r\n")).unwrap();
    let current = build(&dir).unwrap();
    write(&dir, "TrainWindow.ttf", b"stale export").unwrap();
    write(&dir, "samples.json", b"Unrelated").unwrap();
    write(&dir, "art/extra.svg", b"Unrelated").unwrap();
    let pack1 = pack(&dir).unwrap();
    assert_eq!(pack1.report["sha256"], current["sha256"]);
    assert_eq!(pack1.report["independent"], json!(["I"]));
    assert_eq!(pack1.report["regenerated"], 1);
    assert_eq!(pack1.report["pairs"], 1);
    assert_eq!(read(&dir, "TrainWindow.ttf").unwrap(), b"stale export");
    assert!(!pack1.html.contains("Unrelated"));
    assert!(!pack1.report.to_string().contains("svg"));
    for (file, name) in [(&pack1.html, "html"), (&pack1.json, "json")] {
        let new = root.path().join(name);
        let restored = unpack(file.as_bytes(), &new).unwrap();
        assert_eq!(restored["sha256"], current["sha256"]);
        assert_eq!(read(&new, "art/u0049.svg").unwrap(), ink.as_bytes());
        assert_eq!(read(&new, "art/sheet.svg").unwrap(), ART.as_bytes());
        assert_eq!(
            read(&new, "outline.json").unwrap(),
            read(&dir, "outline.json").unwrap()
        );
        assert!(!new.join("samples.json").exists());
        assert!(!new.join("art/extra.svg").exists());
        assert!(
            unpack(file.as_bytes(), &new)
                .unwrap_err()
                .contains("new directory")
        );
        assert_eq!(build(&new).unwrap(), current);
        let next = pack(&new).unwrap();
        assert_eq!(next.json, pack1.json);
        assert_eq!(next.html, pack1.html);
        let work = ART.replace("rx=\"70\"", "rx=\"48\"");
        let patch = sheet::propose(&new, &work, Some(ART.as_bytes()), None, None, None).unwrap();
        apply(&new, &serde_json::to_vec(&patch).unwrap()).unwrap();
        assert_eq!(read(&new, "art/u0049.svg").unwrap(), ink.as_bytes());
    }
}

#[test]
fn foreign_versions_distinguish_incompatible_kits_from_corruption() {
    let root = tempfile::tempdir().unwrap();
    let dest = root.path().join("missing");
    let new = br#"{"extra":[1],"format":"glyphry-outline/99-private"}"#;
    let error = unpack(new, &dest).unwrap_err();
    for supported in FORMATS {
        assert!(error.contains(supported));
    }
    assert!(error.contains("sender"));
    assert!(!error.contains("private"));
    for damaged in [
        r#"{"format":"glyphry-outline/1","extra":[1]}"#,
        r#"{"format":"glyphry-outline/1","format":"glyphry-outline/3"}"#,
    ] {
        assert!(
            unpack(damaged.as_bytes(), &dest)
                .unwrap_err()
                .contains("invalid editable handoff")
        );
    }
    assert!(!dest.exists());
}

#[test]
fn damaged_handoffs_leave_no_project() {
    let (root, dir) = source();
    let package = pack(&dir).unwrap();
    let dest = root.path().join("copy");
    let reject = |text: &str| {
        assert!(unpack(text.as_bytes(), &dest).is_err());
        assert!(!dest.exists());
        assert_eq!(fs::read_dir(root.path()).unwrap().count(), 1);
    };
    reject(&package.html[..package.html.find("</script>").unwrap()]);
    reject(&package.html.replace("\"font\":\"", "\"font\":\"x"));
    reject(
        &package
            .html
            .replacen("\"pair_count\":1", "\"pair_count\":0", 1),
    );
    reject(&package.json.replace("bulb", "bowl"));
    let value: Value = serde_json::from_str(&package.json).unwrap();
    for (field, replacement) in [
        ("format", json!("glyphry-outline/2")),
        ("source_sha256", json!("changed")),
        ("sha256", json!("changed")),
        ("notice", json!("changed")),
        ("extra", json!("changed")),
        ("sheet", Value::Null),
        (
            "outline",
            json!(
                value["outline"]
                    .as_str()
                    .unwrap()
                    .replace("u0049.svg", "../out.svg")
            ),
        ),
        ("drawings", json!({"../out.svg":"bad"})),
    ] {
        let mut damaged = value.clone();
        damaged[field] = replacement;
        reject(&damaged.to_string());
    }
    reject(
        &package
            .json
            .replace("\"drawings\":{}", r#""drawings":{"a.svg":"b","a.svg":"a"}"#),
    );
    assert!(!root.path().join("out.svg").exists());
}

#[test]
fn loose_pages_need_no_master_and_preserve_the_notice() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path().join("local");
    outline::init(&dir, "Arch").unwrap();
    let mut project: Value = serde_json::from_slice(&read(&dir, "project.json").unwrap()).unwrap();
    let notice = b"Example </script> & <aside>\r\n";
    project["draft"] = json!(false);
    project["notice_sha256"] = json!(digest(notice));
    write(&dir, "project.json", project.to_string().as_bytes()).unwrap();
    write(&dir, "OFL.txt", notice).unwrap();
    let kit = pack(&dir).unwrap();
    assert!(!kit.html.contains("Example </script>"));
    let fresh = root.path().join("new");
    let mut value: Value = serde_json::from_str(&kit.json).unwrap();
    value["drawings"]
        .as_object_mut()
        .unwrap()
        .remove("A.svg")
        .unwrap();
    assert!(
        unpack(value.to_string().as_bytes(), &fresh)
            .unwrap_err()
            .contains("missing drawing")
    );
    assert!(!fresh.exists());
    let result = unpack(kit.html.as_bytes(), &fresh).unwrap();
    assert_eq!(result["sheet"], false);
    assert_eq!(result["draft"], false);
    assert_eq!(read(&fresh, "OFL.txt").unwrap(), notice);
    assert!(!fresh.join("RIGHTS.txt").exists());
    assert_eq!(
        read(&fresh, "art/A.svg").unwrap(),
        read(&dir, "art/A.svg").unwrap()
    );
}

#[test]
fn pack_needs_accepted_outline_sources() {
    let tmp = tempfile::tempdir().unwrap();
    let grid = tmp.path().join("grid");
    crate::init(&grid, "Box").unwrap();
    assert!(pack(&grid).is_err());
    let fresh = tmp.path().join("fresh");
    outline::init_empty(&fresh, "Box").unwrap();
    assert!(pack(&fresh).is_err());
    let (_root, dir) = source();
    write(&dir, "art/sheet.svg", b"changes").unwrap();
    assert!(pack(&dir).is_err());
}

#[test]
fn legacy_spelling_list_may_omit_a_new_alias_but_never_remap_it() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path().join("original");
    outline::init_empty(&dir, "Old Proof").unwrap();
    let svg = ART.replace("OО0", "K");
    let patch = sheet::propose(&dir, &svg, None, None, None, None).unwrap();
    apply(&dir, &serde_json::to_vec(&patch).unwrap()).unwrap();
    let package = pack(&dir).unwrap();
    let entry = r#""forms":{"K":"K"}"#;
    assert!(package.html.contains(entry));
    let legacy = package.html.replace(entry, r#""forms":{}"#);
    let copy = root.path().join("copy");
    unpack(legacy.as_bytes(), &copy).unwrap();
    assert_eq!(pack(&copy).unwrap().json, package.json);
    for changed in [
        r#""forms":{"K":"I"}"#,
        r#""forms":{"x":"K"}"#,
        r#""forms":null"#,
    ] {
        let dest = root.path().join("damaged");
        let result = unpack(package.html.replace(entry, changed).as_bytes(), &dest);
        assert!(result.unwrap_err().contains("embedded specimen"));
        assert!(!dest.exists());
    }
}

#[test]
fn transmitting_and_activating_review_decisions_are_separate_choices() {
    let (root, dir) = source();
    let ordinary = pack(&dir).unwrap();
    let destination = root.path().join("unsupported");
    assert!(pack_with_lint(&dir).is_err());
    assert!(unpack_with_lint(ordinary.json.as_bytes(), &destination).is_err());
    assert!(!destination.exists());

    let text = format!(
        "{{\"version\":1, \"strict\":true,\"exceptions\":[{{\"rule\":\"edge_projection\",\"group\":\"I\",\"fingerprint\":\"{}\",\"reason\":\"Private </script> marker\"}}]}}\r\n",
        "e".repeat(64)
    );
    write(&dir, "lint.json", text.as_bytes()).unwrap();
    let package = pack_with_lint(&dir).unwrap();
    assert_eq!(ordinary.html, pack(&dir).unwrap().html);
    assert_ne!(package.json, ordinary.json);
    assert_eq!(
        package.report["source_sha256"],
        ordinary.report["source_sha256"]
    );
    assert_eq!(package.report["sha256"], ordinary.report["sha256"]);
    assert_eq!(package.report["lint"]["sha256"], digest(text.as_bytes()));
    assert!(!package.report.to_string().contains("marker"));
    assert!(!package.html.contains("Private </script>"));
    for (i, data) in [&package.html, &package.json].iter().enumerate() {
        let plain = root.path().join(format!("received{i}"));
        let report = unpack(data.as_bytes(), &plain).unwrap();
        assert_eq!(report["lint"]["active"], false);
        assert_eq!(read(&plain, "lint.received.json").unwrap(), text.as_bytes());
        assert!(!plain.join("lint.json").exists());
        assert_eq!(pack(&plain).unwrap().json, ordinary.json);

        let trusted = root.path().join(format!("trusted{i}"));
        let report = unpack_with_lint(data.as_bytes(), &trusted).unwrap();
        assert_eq!(report["lint"]["active"], true);
        assert_eq!(read(&trusted, "lint.json").unwrap(), text.as_bytes());
        assert_eq!(pack_with_lint(&trusted).unwrap().html, package.html);
        assert_eq!(
            read(&plain, "TrainWindow.ttf").unwrap(),
            read(&trusted, "TrainWindow.ttf").unwrap()
        );
    }
}

#[test]
fn damaged_or_invalid_policy_is_never_installed() {
    let (root, dir) = source();
    write(&dir, "lint.json", br#"{"version":1}"#).unwrap();
    let package = pack_with_lint(&dir).unwrap();
    let new = root.path().join("new");
    let refuse = |body: &str| {
        assert!(unpack_with_lint(body.as_bytes(), &new).is_err());
        assert!(unpack(body.as_bytes(), &new).is_err());
        assert!(!new.exists());
    };
    refuse(&package.json.replace(WITH_LINT, FORMAT));
    refuse(&package.json.replace("version", "versIon"));
    let mut changed: Value = serde_json::from_str(&package.json).unwrap();
    changed["lint"]["text"] = json!("{}");
    changed["lint"]["sha256"] = json!(digest(b"{}"));
    refuse(&changed.to_string());
    changed["lint"] = Value::Null;
    refuse(&changed.to_string());
    write(&dir, "lint.json", br#"{"version":2}"#).unwrap();
    assert!(pack_with_lint(&dir).is_err());
    assert!(pack(&dir).is_ok());
}

#[test]
fn family_restore_is_all_or_nothing_and_activates_both_policies_only_on_request() {
    let (root, dir) = source();
    let bold = root.path().join("bold");
    unpack(pack(&dir).unwrap().json.as_bytes(), &bold).unwrap();
    let heavier = ART.replace("width=\"150\"", "width=\"170\"");
    let patch = sheet::propose(&bold, &heavier, Some(ART.as_bytes()), None, None, None).unwrap();
    apply(&bold, &serde_json::to_vec(&patch).unwrap()).unwrap();
    let config = br#"{"version":1,"strict":true}"#;
    write(&dir, "lint.json", config).unwrap();
    assert!(pack_family(&dir, &bold, Axis::Weight, false, true).is_err());
    write(&bold, "lint.json", config).unwrap();
    let package = pack_family(&dir, &bold, Axis::Weight, false, true).unwrap();
    let reject = |source: &str| {
        let copy = root.path().join("damaged");
        let err = unpack(source.as_bytes(), &copy).unwrap_err();
        assert!(!copy.exists());
        err
    };
    let mut damaged: Value = serde_json::from_str(&package.json).unwrap();
    damaged["masters"][1]["sha256"] = json!("wrong");
    assert!(reject(&damaged.to_string()).contains("Bold"));
    let mut damaged: Value = serde_json::from_str(&package.json).unwrap();
    damaged["sha256"]["Semibold.ttf"] = json!("wrong");
    assert!(reject(&damaged.to_string()).contains("rebuilt family"));
    assert!(
        reject(&package.html.replace("\"coverage\":\"", "\"coverage\":\"X"))
            .contains("embedded family")
    );
    let forged = package
        .html
        .replace(r#""forms":{}"#, r#""forms":{"Q":"A"}"#);
    assert!(reject(&forged).contains("embedded family spellings"));
    assert_eq!(fs::read_dir(root.path()).unwrap().count(), 2);
    for active in [false, true] {
        let copy = root.path().join(if active { "active" } else { "inactive" });
        let result = if active {
            unpack_with_lint(package.json.as_bytes(), &copy)
        } else {
            unpack(package.html.as_bytes(), &copy)
        }
        .unwrap();
        assert_eq!(result["sha256"], package.report["sha256"]);
        for (i, name) in ["Regular", "Bold"].iter().enumerate() {
            assert_eq!(result["masters"][i]["lint"]["active"], active);
            let master = copy.join(name);
            assert_eq!(master.join("lint.json").exists(), active);
            assert_eq!(master.join("lint.received.json").exists(), !active);
        }
        assert!(copy.join("Cuts/Sources/Family.designspace").is_file());
    }
}

#[test]
fn restore_an_isolated_accent_even_without_a_start_adjustment() {
    let root = tempfile::tempdir().unwrap();
    let regular = root.path().join("one");
    let bold = root.path().join("two");
    for (dir, x) in [(&regular, 10), (&bold, 35)] {
        outline::init_empty(dir, "Loom").unwrap();
        // Only the grave changes. Crossing the left sidebearing changes
        // the order of union contours, with no start-point adjustment.
        let art = format!(
            r#"<svg xmlns="http://www.w3.org/2000/svg">
        <g data-chars="ì" data-width="300">
        <path d="M{x} 10H105L185 136L142 147L{x} 31Z"/>
        <rect x="22" y="215" width="201" height="485"/>
        </g></svg>"#
        );
        let patch = sheet::propose(dir, &art, None, None, None, None).unwrap();
        apply(dir, &serde_json::to_vec(&patch).unwrap()).unwrap();
    }
    let package = pack_family(&regular, &bold, Axis::Weight, false, false).unwrap();
    let archive: Value = serde_json::from_str(&package.json).unwrap();
    assert_eq!(archive["match_positions"], true);
    let copy = root.path().join("returned");
    let result = unpack(package.html.as_bytes(), &copy).unwrap();
    assert_eq!(result["sha256"], package.report["sha256"]);
}
