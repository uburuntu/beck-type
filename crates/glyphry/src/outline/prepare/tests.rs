use super::{Page, Strokes, pages, stage};
use crate::outline::measure;
use std::collections::BTreeMap;
use std::fs;
fn batch(inputs: &[String], strokes: Strokes) -> Result<Vec<String>, String> {
    let sources = inputs
        .iter()
        .enumerate()
        .map(|(i, x)| (format!("{i}.svg"), x.clone()))
        .collect::<BTreeMap<_, _>>();
    Ok(pages(PAGE, &sources, strokes)?
        .into_values()
        .map(|x| x.svg)
        .collect())
}

const PAGE: Page = Page {
    top: -50,
    height: 800,
    baseline: 700,
};
fn scene(body: &str) -> String {
    format!(
        r#"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -50 500 800" width="500" height="800">{body}</svg>"#
    )
}
fn one(body: &str) -> Result<String, String> {
    Ok(batch(&[scene(body)], Strokes::Reject)?.remove(0))
}
#[test]
fn nested_and_reflected_paths() {
    let sample = r##"<g transform="translate(400,-40) scale(-1,1)" style="fill:#123;fill-rule:evenodd"><path transform="translate(20,40)" d="M0 0H300V600H0Z M60 60H240V540H60Z"/><path fill="#112233" d="M120 160H200V380H120Z"/></g>"##;
    let p = one(sample).unwrap();
    assert_eq!(measure(PAGE, &p).unwrap(), (500, 80, 3));
    assert!(p.contains("fill=\"#112233\""));
    assert_eq!(
        batch(std::slice::from_ref(&p), Strokes::Reject).unwrap()[0],
        p
    );
}
#[test]
fn unsupported_scenes_cannot_be_silently_reinterpreted() {
    let path = r#"<path d="M10 10H240V450H10Z"/>"#;
    let bad = [
        r##"<path fill="#123" d="M10 10H400V600H10Z"/><path fill="white" d="M20 20H300V500H20Z"/>"##,
        r#"<path d="M10 10H400V600H10Z"/><path d="M20 20H300V500H20Z"/>"#,
        r#"<path fill-rule="evenodd" d="M10 10H400V600H10Z M20 20H20.2V500H20Z"/>"#,
        r#"<path d="M10 10H400V600H10Z"/><path d="M400.2 10H450V600H400.2Z"/>"#,
        r#"<path d="M10 10H400V600H10Z"/><path d="M400 600H450V700H400Z"/>"#,
        r#"<path stroke="blue" fill="none" d="M10 10H400V600H10Z"/>"#,
        r#"<path d="M10 10H400V600H10"/>"#,
        r#"<path d="M10 10H400V600H10Z" fill="black" style="fill:white"/>"#,
        r##"<path d="M10 10H400V600H10Z" style="fill:url(#grad)"/>"##,
    ];
    for body in bad {
        assert!(one(body).is_err(), "{body}")
    }
    for key in [
        "opacity=\"0.7\"",
        "clip-path=\"url(#clip)\"",
        "transform=\"scale(0)\"",
        "transform=\"translate(-100)\"",
        "stroke-dasharray=\"4,2\"",
        "style=\"display:none\"",
        "visibility=\"hidden\"",
    ] {
        assert!(one(&format!(r#"<g {key}>{path}</g>"#)).is_err(), "{key}")
    }
    let bad = scene(path).replace("0 -50", "0 0");
    assert!(batch(&[bad], Strokes::Reject).is_err());
}
#[test]
fn only_use_inkscape_on_request_and_reject_unsupported_strokes_early() {
    let line = scene(r##"<path fill="none" stroke="#111" stroke-width="100" d="M80 50V600"/>"##);
    let absent = batch(std::slice::from_ref(&line), Strokes::Reject).unwrap_err();
    assert!(absent.contains("--inkscape"));
    for other in [
        "C100 200 200 20 300 600",
        "Q10 600 70 400",
        "V200ZM300 200V500",
    ] {
        let curve = line.replace("V600", other);
        assert!(
            batch(&[curve], Strokes::Inkscape)
                .unwrap_err()
                .contains("centerline")
        );
    }
}

#[test]
fn prepare_all_pages_or_nothing() {
    let tmp = tempfile::tempdir().unwrap();
    let p = tmp.path().join("draft");
    let dest = tmp.path().join("prepared");
    crate::outline::init(&p, "Starlight").unwrap();
    let raw = p.join("art/A.svg");
    let second = p.join("draft.svg");
    let inputs = [&raw, &second];
    let source = fs::read_to_string(&raw).unwrap();
    fs::write(&second, "<svg/>").unwrap();
    assert!(
        stage(&p, &dest, &inputs, Strokes::Reject)
            .unwrap_err()
            .contains("draft.svg")
    );
    assert!(!dest.exists());
    let other = source
        .replace("<path", r#"<g transform="translate(10 0)"><path"#)
        .replace("</svg>", "</g></svg>");
    fs::write(&second, &other).unwrap();
    assert!(stage(&p, &dest, &[&raw, &raw], Strokes::Reject).is_err());
    let report = stage(&p, &dest, &inputs, Strokes::Reject).unwrap();
    assert_eq!(fs::read_to_string(&second).unwrap(), other);
    assert_eq!(fs::read_to_string(dest.join("A.svg")).unwrap(), source);
    assert_eq!(
        report["files"]["A.svg"]["source_sha256"],
        report["files"]["A.svg"]["sha256"]
    );
    assert_ne!(
        report["files"]["draft.svg"]["source_sha256"],
        report["files"]["draft.svg"]["sha256"]
    );
    assert_eq!(report["files"]["draft.svg"]["left_side_bearing"], 34);
    assert!(
        !fs::read_to_string(dest.join("draft.svg"))
            .unwrap()
            .contains("transform")
    );
    assert!(stage(&p, &dest, &inputs, Strokes::Reject).is_err());
    assert!(!p.join("Starlight.ttf").exists());
}
#[test]
#[ignore = "requires Inkscape 1.4 on PATH"]
fn expand_in_local_coordinates_and_keep_identity() {
    let raw = [
        scene(
            r##"<g transform="translate(60 30) scale(2,0.5)"><path d="M80 50V600" style="fill:none;stroke:#111;stroke-width:100;stroke-linecap:square"/></g>"##,
        ),
        scene(
            r##"<path fill="none" stroke="#111" stroke-width="90" stroke-linejoin="round" d="M110 50V650L380 100V720"/>"##,
        ),
        scene(
            r##"<path fill="none" stroke="#222" stroke-width="80" stroke-linejoin="round" d="M100 50H410V650H100Z"/><path fill="#222" d="M220 200H300V500H220Z"/>"##,
        ),
    ];
    let p = batch(&raw, Strokes::Inkscape).unwrap();
    let measured: Vec<_> = p.iter().map(|s| measure(PAGE, s).unwrap()).collect();
    assert_eq!(measured, vec![(500, 120, 1), (500, 65, 1), (500, 60, 3)]);
}
