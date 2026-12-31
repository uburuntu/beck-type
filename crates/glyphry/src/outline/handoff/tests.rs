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
