use super::*;
use std::{fs, path::Path};

#[test]
fn two_independent_illustration_studies() {
    let examples = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../outlines");
    for (name, expected) in [("foamline", 32), ("orbit", 36)] {
        let root = examples.join(name);
        let v: serde_json::Value =
            serde_json::from_slice(&fs::read(root.join("fonts/outline.json")).unwrap()).unwrap();
        let page = serde_json::from_value(v["page"].clone()).unwrap();
        let filenames = v["drawings"]
            .as_object()
            .unwrap()
            .values()
            .map(|f| root.join("fonts/art").join(f.as_str().unwrap()));
        let total: usize = filenames
            .map(|f| {
                let svg = fs::read_to_string(&f).unwrap();
                let (_, _, n) =
                    measure(page, &svg).unwrap_or_else(|e| panic!("{}: {e}", f.display()));
                n
            })
            .sum();
        assert_eq!(total, expected, "{name}");
        let revised = |file: &str| {
            measure(page, &fs::read_to_string(root.join(file)).unwrap())
                .unwrap()
                .2
        };
        if name == "orbit" {
            assert_eq!(revised("split.svg"), revised("fonts/art/u004F.svg"));
            assert_eq!(revised("fonts/art/u0030.svg"), 2);
            assert_eq!(revised("diamond.svg"), 3);
        } else {
            assert_eq!(revised("wave.svg"), 2);
        }
    }
}
fn source(s: &str) -> Result<geometry::Drawing, String> {
    svg::parse(
        &Page {
            top: -50,
            height: 800,
            baseline: 700,
        },
        s,
    )
}
const FILE: &str = r##"<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 -50 600 800"><title>O</title><path fill="#153E52" d="M10 10L590 10L590 690L10 690Z M300 150Q220 150 220 350Q220 550 300 550Q380 550 380 350Q380 150 300 150z"/></svg>"##;
#[test]
fn round_and_reject() {
    assert_eq!(source(FILE).unwrap().left, 10);
    for (name, pattern, replacement) in [
        ("transform", "<path", "<path transform=\"rotate(1)\""),
        ("fill", "<path", "<path opacity=\"0\""),
        ("stroke", "<path", "<path stroke=\"#000000\""),
        ("transparent", "#153E52", "none"),
        ("style", "<path", "<style>path{display:none}</style><path"),
        ("fill rule", "<path", "<path fill-rule=\"positive\""),
        ("clip", "<path", "<path clip-path=\"url(#hidden)\""),
        (
            "children",
            "/></svg>",
            "><animate attributeName=\"d\"/></path></svg>",
        ),
        ("shape", "<path", "<circle r=\"50\"/><path"),
        (
            "second path",
            "<path",
            "<path d=\"M10 10 L30 10 L30 30Z\"/><path",
        ),
        ("namespace", "<path", "<path xmlns=\"urn:other\""),
        ("DTD", "<svg", "<!DOCTYPE svg [<!ENTITY x '1'>]><svg"),
        (
            "stylesheet",
            "<svg",
            "<?xml-stylesheet href=\"x.css\"?><svg",
        ),
        ("clipped", "L590 10", "L610 10"),
        ("bad width", "width=\"600\"", "width=\"500\""),
        ("bad view", "-50 600", "-50 601"),
        ("bad origin", "-50 600", "-49 600"),
        ("bad inner close", "690Z", "690"),
        ("no close", "150z", "150"),
        ("empty move", "M300", "M100 100ZM300"),
        ("overflow arc", "L590 10", "A1e300 200 0 0 1 590 10"),
        ("unknown command", "L590 690", "X590 690"),
        ("trailing garbage", "150z", "150z!!"),
        ("bad comma", "690Z", "690,Z"),
        ("truncated cubic", "L590 10", "C20 30 10 590 10"),
        ("overflow", "L590 10", "L1e999 10"),
        ("line disappears", "L590 10", "L10.1 10 L590 10"),
        (
            "rounding erases hole",
            "M300 150Q220 150 220 350Q220 550 300 550Q380 550 380 350Q380 150 300 150z",
            "M100 100L100 200L100.1 200L100.1 100Z",
        ),
        (
            "inner reversed",
            "M300 150Q220 150 220 350Q220 550 300 550Q380 550 380 350Q380 150 300 150z",
            "M100 100L300 100L300 200L100 200Z",
        ),
    ] {
        let svg = FILE.replace(pattern, replacement);
        assert_ne!(svg, FILE);
        assert!(source(&svg).is_err(), "{name} accepted");
    }
}

#[test]
fn two_arcs_close_despite_floating_point_error() {
    let page = Page {
        top: 0,
        height: 1000,
        baseline: 840,
    };
    for radius in 10..=300 {
        let diameter = 2 * radius;
        let xml = format!(
            r#"<svg xmlns="http://www.w3.org/2000/svg" width="700" height="1000" viewBox="0 0 700 1000"><path d="M10 500 a{radius} {radius} 0 1 1 {diameter} 0 a{radius} {radius} 0 1 1 -{diameter} 0 Z"/></svg>"#
        );
        assert_eq!(
            measure(page, &xml).unwrap_or_else(|e| panic!("r={radius}: {e}")),
            (700, 10, 1)
        );
    }
}

fn draft() -> (tempfile::TempDir, std::path::PathBuf) {
    let parent = tempfile::tempdir().unwrap();
    let dir = parent.path().join("test");
    init(&dir, "Flare").unwrap();
    (parent, dir)
}

fn patch(dir: &Path) -> Vec<u8> {
    let alternate = crate::read(dir, "diamond.svg").unwrap();
    serde_json::to_vec(&propose(dir, "0", &alternate).unwrap()).unwrap()
}

#[test]
fn preview_is_the_export_and_undoing_an_old_proposal_is_never_implicit() {
    let (_owner, dir) = draft();
    let read = |s| crate::read(&dir, s).unwrap();
    let first = crate::build(&dir).unwrap();
    let changes = patch(&dir);
    let old = read("art/zero.svg");
    let protected = read("art/A.svg");
    let checked = crate::revision::preview(&dir, &changes).unwrap();
    assert_eq!(checked.protected, 2);
    assert_eq!(read("art/zero.svg"), old);
    assert_eq!(digest(&read("Flare.ttf")), first["sha256"]);
    assert_ne!(checked.report()["sha256"], first["sha256"]);
    assert_eq!(crate::apply(&dir, &changes).unwrap(), checked.report());
    assert_eq!(checked.font, read("Flare.ttf"));
    assert_eq!(read("art/zero.svg"), read("diamond.svg"));
    assert_eq!(read("art/A.svg"), protected);
    assert!(
        crate::apply(&dir, &changes)
            .unwrap_err()
            .contains("conflict")
    );
    assert_eq!(
        crate::build(&dir).unwrap()["sha256"],
        checked.report()["sha256"]
    );
}

#[test]
fn a_conflict_in_any_input_protects_the_drawing_and_font() {
    let (_owner, dir) = draft();
    let changes = patch(&dir);
    for name in ["project.json", "outline.json", "art/A.svg", "art/zero.svg"] {
        let original = crate::read(&dir, name).unwrap();
        let mut changed = original.clone();
        changed.push(b' ');
        fs::write(dir.join(name), &changed).unwrap();
        let zero = crate::read(&dir, "art/zero.svg").unwrap();
        assert!(
            crate::apply(&dir, &changes)
                .unwrap_err()
                .contains("conflict"),
            "{name}"
        );
        assert_eq!(crate::read(&dir, name).unwrap(), changed);
        assert_eq!(crate::read(&dir, "art/zero.svg").unwrap(), zero);
        assert!(!dir.join("Flare.ttf").exists());
        fs::write(dir.join(name), &original).unwrap();
    }
    let original = crate::read(&dir, "art/zero.svg").unwrap();
    fs::create_dir(dir.join("Flare.ttf")).unwrap();
    assert!(
        crate::apply(&dir, &changes)
            .unwrap_err()
            .contains("cannot replace")
    );
    assert_eq!(crate::read(&dir, "art/zero.svg").unwrap(), original);
}

#[test]
fn no_ambiguous_mappings_or_implicit_width_changes() {
    let (_owner, dir) = draft();
    let alternate = fs::read_to_string(dir.join("diamond.svg")).unwrap();
    let wide = alternate.replace("600", "650");
    assert!(matches!(propose(&dir,"0",wide.as_bytes()), Err(e) if e.contains("advance")));
    let mut proposed: Proposal = serde_json::from_slice(&patch(&dir)).unwrap();
    proposed.svg = wide;
    assert!(
        crate::apply(&dir, &serde_json::to_vec(&proposed).unwrap())
            .unwrap_err()
            .contains("advance")
    );
    let file = dir.join("outline.json");
    let original = fs::read_to_string(&file).unwrap();
    for (old, new) in [
        ("A.svg", "../A.svg"),
        ("A.svg", "ZERO.svg"),
        (r#""A":"#, r#""A0":"#),
        (r#""A":"#, r#""A":"X.svg","A":"#),
        (r#""0":"#, r#"" ":"#),
        ("700,", "9999,"),
        (r#""space": 220"#, r#""space": 0"#),
        (r#""space": 220"#, r#""space": 220, "kern":{"AX":20}"#),
    ] {
        let bad = original.replace(old, new);
        assert_ne!(original, bad);
        fs::write(&file, bad).unwrap();
        assert!(propose(&dir, "0", alternate.as_bytes()).is_err(), "{new}");
    }
    fs::write(&file, original.replace(r#""A":"#, r#""AА":"#)).unwrap();
    let revision = fs::read_to_string(dir.join("art/A.svg"))
        .unwrap()
        .replace("419", "420");
    assert!(matches!(propose(&dir,"A",revision.as_bytes()),Err(e) if e.contains("U+0410")));
    let shared = propose(&dir, "AА", revision.as_bytes()).unwrap();
    let report = crate::apply(&dir, &serde_json::to_vec(&shared).unwrap()).unwrap();
    assert_eq!(report["targets"], json!(["A", "А"]));
    assert_eq!(report["protected"], 2);
}

#[test]
#[cfg(unix)]
fn do_not_follow_an_art_link() {
    use std::os::unix::fs::symlink;
    let (_owner, dir) = draft();
    let changes = patch(&dir);
    for name in ["art/zero.svg", "art"] {
        let path = dir.join(name);
        let other = path.with_extension("original");
        fs::rename(&path, &other).unwrap();
        symlink(&other, &path).unwrap();
        assert!(crate::apply(&dir, &changes).is_err());
        assert!(crate::build(&dir).is_err());
        fs::remove_file(&path).unwrap();
        fs::rename(other, path).unwrap();
    }
}

#[test]
fn edit_two_pages_together_and_reject_a_conflict_on_either_one() {
    let (_owner, dir) = draft();
    let read = |s| crate::read(&dir, s).unwrap();
    let a = read("art/A.svg");
    let zero = read("art/zero.svg");
    let first = String::from_utf8(a.clone()).unwrap().replace("419", "420");
    let second = read("diamond.svg");
    let inputs = [("A", first.as_bytes()), ("0", &second)];
    let mut list = propose_many(&dir, &inputs).unwrap();
    let data = serde_json::to_vec(&list).unwrap();
    let preview = crate::revision::preview(&dir, &data).unwrap();
    assert_eq!(preview.report()["targets"], json!(["0", "A"]));
    assert_eq!(preview.protected, 1);
    assert_eq!(
        serde_json::from_slice::<Value>(&preview.source).unwrap(),
        json!({"A.svg":first,"zero.svg":String::from_utf8(second.clone()).unwrap()})
    );
    list.reverse();
    let reversed = serde_json::to_vec(&list).unwrap();
    assert_eq!(
        preview.report(),
        crate::revision::preview(&dir, &reversed).unwrap().report()
    );
    assert!(propose_many(&dir, &[inputs[0], inputs[0]]).is_err());
    assert!(crate::apply(&dir, b"[]").is_err());
    assert!(
        crate::apply(&dir, &serde_json::to_vec(&[&list[0], &list[0]]).unwrap())
            .unwrap_err()
            .contains("duplicate")
    );
    list[1].source_sha256.push('0');
    assert!(
        crate::apply(&dir, &serde_json::to_vec(&list).unwrap())
            .unwrap_err()
            .contains("conflict")
    );
    assert_eq!(a, read("art/A.svg"));
    assert_eq!(zero, read("art/zero.svg"));
    let output = dir.join("Flare.ttf");
    fs::create_dir(&output).unwrap();
    assert!(
        crate::apply(&dir, &data)
            .unwrap_err()
            .contains("cannot replace")
    );
    assert_eq!(a, read("art/A.svg"));
    assert_eq!(zero, read("art/zero.svg"));
    fs::remove_dir(&output).unwrap();
    fs::write(
        dir.join("art/zero.svg"),
        [zero.clone(), b" ".to_vec()].concat(),
    )
    .unwrap();
    assert!(crate::apply(&dir, &data).unwrap_err().contains("conflict"));
    assert_eq!(a, read("art/A.svg"));
    assert!(!output.exists());
    fs::write(dir.join("art/zero.svg"), zero).unwrap();
    assert_eq!(crate::apply(&dir, &data).unwrap(), preview.report());
    assert_eq!(first.as_bytes(), read("art/A.svg"));
    assert_eq!(second, read("art/zero.svg"));
    assert_eq!(preview.font, read("Flare.ttf"));
}

#[test]
fn fixed_line_metrics_reserve_descenders_and_cover_off_curve_controls() {
    let (_temp, dir) = draft();
    let path = dir.join("outline.json");
    let mut config: Value = serde_json::from_slice(&fs::read(&path).unwrap()).unwrap();
    config["ascent"] = json!(940);
    config["page"] = json!({"top":-260,"height":1120,"baseline":700});
    config["drawings"] = json!({"Д":"A.svg"});
    let drawing = r#"<svg xmlns="http://www.w3.org/2000/svg" width="600" height="1120" viewBox="0 -260 600 1120"><path d="M100 500 Q300 1208 500 500 L500 100 L100 100Z"/></svg>"#;
    fs::write(dir.join("art/A.svg"), drawing).unwrap();
    let test = |config: &Value| -> Result<(i16, i16, i16), String> {
        fs::write(&path, serde_json::to_vec(config).unwrap()).unwrap();
        crate::build(&dir)?;
        let font = crate::read(&dir, "Flare.ttf").unwrap();
        let face = ttf_parser::Face::parse(&font, 0).unwrap();
        Ok((
            face.ascender(),
            face.descender(),
            face.tables().os2.unwrap().windows_descender(),
        ))
    };
    // Page extends 160 units below the baseline. Actual ink reaches -154.
    // The quadratic control reaches -508 and must fit in the Windows bounds.
    assert_eq!(test(&config).unwrap(), (940, -160, -508));
    config["descent"] = json!(-180);
    assert_eq!(test(&config).unwrap(), (940, -180, -508));
    let accepted = crate::read(&dir, "Flare.ttf").unwrap();
    config["descent"] = json!(-60);
    assert!(test(&config).unwrap_err().contains("-154"));
    config["descent"] = json!(60);
    assert!(test(&config).unwrap_err().contains("descent"));
    assert_eq!(accepted, crate::read(&dir, "Flare.ttf").unwrap());
}

#[test]
fn try_the_exact_candidate_font_in_an_app() {
    use crate::revision::preview_fonts;
    let (parent, dir) = draft();
    let proposal = patch(&dir);
    let output = parent.path().join("candidate");
    let original = crate::read(&dir, "art/zero.svg").unwrap();
    let report = preview_fonts(&dir, &proposal, &output).unwrap();
    let data = crate::read(&output, "Flare.ttf").unwrap();
    assert_eq!(digest(&data), report["sha256"]);
    assert_eq!(crate::read(&dir, "art/zero.svg").unwrap(), original);
    assert!(!dir.join("Flare.ttf").exists());
    assert_eq!(
        crate::read(&output, "RIGHTS.txt"),
        crate::read(&dir, "RIGHTS.txt")
    );
    assert_eq!(std::fs::read_dir(&output).unwrap().count(), 2);
    assert!(preview_fonts(&dir, &proposal, &output).is_err());
    assert_eq!(crate::read(&output, "Flare.ttf").unwrap(), data);

    let accepted = crate::apply(&dir, &proposal).unwrap();
    assert_eq!(report["sha256"], accepted["sha256"]);
    assert_eq!(data, crate::read(&dir, "Flare.ttf").unwrap());
    let stale = parent.path().join("stale");
    assert!(
        preview_fonts(&dir, &proposal, &stale)
            .unwrap_err()
            .contains("conflict")
    );
    assert!(!stale.exists());
}

#[test]
fn preserve_half_unit_joins_in_a_run_of_quadratics() {
    use kurbo::{PathEl, Point};
    let path = "M20 300Q20 121 110.5 91Q201 61 301 60.5Q401 60 500 300L500 610L20 610Z";
    let page = Page {
        top: 0,
        height: 700,
        baseline: 700,
    };
    let drawing = geometry::parse(&page, 600, path, true).unwrap();
    let points = drawing.paths[0].elements();
    assert!(points.contains(&PathEl::QuadTo(
        Point::new(20., 579.),
        Point::new(110.5, 609.)
    )));
    assert!(points.contains(&PathEl::QuadTo(
        Point::new(201., 639.),
        Point::new(301., 639.5)
    )));
    let shifted = geometry::parse(&page, 600, &path.replace("110.5", "111.5"), true).unwrap();
    // A deliberate non-midpoint still rounds to an explicit integer.
    assert!(shifted.paths[0].elements().contains(&PathEl::QuadTo(
        Point::new(20., 579.),
        Point::new(112., 609.)
    )));
}

mod add;
mod detach;
