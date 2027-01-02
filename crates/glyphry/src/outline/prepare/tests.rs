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

fn paint(body: &str, cutter: Option<&str>) -> Result<super::Prepared, String> {
    let sources = BTreeMap::from([("art.svg".to_owned(), scene(body))]);
    Ok(super::unite(PAGE, &sources, cutter)?
        .remove("art.svg")
        .unwrap())
}

#[test]
fn opaque_ink_paints_each_object_under_its_own_fill_rule() {
    use kurbo::Shape;
    let source = r##"
        <g fill="#000">
            <rect x="20" y="30" width="270" height="490"/>
            <g transform="translate(480 0) scale(-1,1)">
                <path d="M0 30H270V520H0Z"/>
            </g>
        </g>
        <path fill-rule="evenodd" fill="white" d="M80 80H420V460H80Z M200 110H300V180H200Z"/>
        <rect fill="black" x="225" y="250" width="50" height="50"/>
    "##;
    assert!(paint(source, None).err().unwrap().contains("--cutout"));
    let p = paint(source, Some("#FFF")).unwrap();
    assert_eq!((p.advance, p.left, p.contours), (500, 20, 4));
    assert!(!p.expanded);
    let drawing = super::svg::parse(&PAGE, &p.svg).unwrap();
    let ink = |x, y| {
        drawing
            .paths
            .iter()
            .map(|path| path.winding((x, 700. - y).into()))
            .sum::<i32>()
            != 0
    };
    assert!(ink(250., 50.), "reflection must not cancel the overlap");
    assert!(ink(250., 140.), "hole in cutter leaves an island");
    assert!(ink(250., 265.), "later ink survives");
    assert!(!ink(110., 120.));
    assert!(!ink(250., 370.));
    assert_eq!(p.svg, paint(source, Some("white")).unwrap().svg);
    assert_eq!(
        batch(std::slice::from_ref(&p.svg), Strokes::Reject).unwrap()[0],
        p.svg
    );
}

#[test]
fn round_strokes_expand_before_scale_and_keep_curves() {
    let body = r#"<g stroke="black" stroke-linecap="round" fill="none" transform="scale(2 1)">
        <line stroke-width="40px" x1="50" y1="150" x2="190" y2="150"/>
        <path stroke-width="20" d="M120 100 Q160 95 100 400"/>
    </g>"#;
    let p = paint(body, None).unwrap();
    assert!(p.expanded && p.svg.contains('C'));
    assert_eq!((p.left, p.contours), (60, 1));
}

#[test]
fn report_page_coordinates_and_only_join_redundant_generated_points() {
    let can = r#"<path d="M424 349 C409 38 708 48 751 232 Q787 375 665 436" stroke="black" stroke-width="85" stroke-linecap="round" fill="none"/>"#;
    let pages = BTreeMap::from([("can.svg".to_owned(), scene(can).replace("500", "840"))]);
    let ready = super::unite(PAGE, &pages, None).unwrap();
    assert_eq!(ready["can.svg"].contours, 1);
    let near = r#"<path d="M100 100H200V200H100Z M200.1 160H400V300H200.1Z"/>"#;
    let message = paint(near, None).err().unwrap();
    assert!(
        message.contains("after rounding") && message.contains("SVG x=200.00"),
        "{message}"
    );
    let tiny = r#"<path d="M100 100L100.1 100 L400 100 V400 H100 Z"/>"#;
    assert!(one(tiny).is_err());
    let hole = r#"<path d="M20 20H430V590H20Z M50 40H50.3V300H50Z" fill-rule="evenodd"/>"#;
    assert!(
        paint(hole, None).is_err(),
        "must not erase a collapsed counter"
    );
}

#[test]
fn unsupported_ink_and_partial_batches_leave_no_result() {
    let square = r#"<rect x="50" y="50" width="300" height="300"/>"#;
    let white = square.replace("<rect", r#"<rect fill="white""#);
    assert!(paint(&white, None).unwrap().svg.contains("#ffffff"));
    assert!(paint(&white, Some("none")).is_err());
    assert!(paint(&format!("{square}{white}"), Some("white")).is_err());
    assert!(paint(&format!("{white}{square}"), Some("white")).is_ok());
    for invalid in [
        r#"<path d="M10 10H20V30"/>"#,
        r#"<rect x="0" width="120" height="300" opacity="0.6"/>"#,
        r#"<rect x="-1" width="240" height="300"/>"#,
        r#"<circle r="25" cx="180" cy="200" stroke="white"/>"#,
        r#"<circle r="80" cx="220" cy="300" style="mix-blend-mode:darken"/>"#,
        r#"<g transform="scale(10000)"><circle r="0.03" cx="0.03" cy="0.03"/></g>"#,
        r#"<path fill="none" stroke="black" stroke-width="NaN" d="M50 10V600"/>"#,
    ] {
        assert!(
            paint(&format!("{square}{invalid}"), Some("white")).is_err(),
            "{invalid}"
        );
    }
    let temp = tempfile::tempdir().unwrap();
    let dir = temp.path().join("draft");
    let dest = temp.path().join("candidate");
    crate::outline::init_empty(&dir, "Bonbon").unwrap();
    let a = temp.path().join("a.svg");
    let b = temp.path().join("b.svg");
    let source = scene(square);
    fs::write(&a, &source).unwrap();
    fs::write(&b, scene(&white)).unwrap();
    let result = super::stage_united(&dir, &dest, &[&a, &b], Some("#fff")).unwrap_err();
    assert!(result.contains("b.svg") && !dest.exists());
    let report = super::stage_united(&dir, &dest, &[&a, &b], None).unwrap();
    assert!(report["unite"]["cutout"].is_null());
    assert_eq!(fs::read_to_string(a).unwrap(), source);
    assert!(!dir.join("art/a.svg").exists());
    assert_eq!(report["files"]["b.svg"]["contours"], 1);
}

#[test]
fn a_wide_brush_fills_a_small_loop_without_filling_a_larger_one() {
    use kurbo::Shape;
    for join in ["round", "bevel", "miter"] {
        for d in ["M150 200h50v52h-50Z", "M150 200v52h50v-52Z"] {
            let body = format!(
                r#"<path fill="none" stroke="black" stroke-linejoin="{join}" stroke-width="150" d="{d} M130 450h240v205h-240Z"/>"#
            );
            let page = paint(&body, None).unwrap();
            let drawing = super::svg::parse(&PAGE, &page.svg).unwrap();
            let ink = |x, y| {
                drawing
                    .paths
                    .iter()
                    .map(|p| p.winding((x, 700. - y).into()))
                    .sum::<i32>()
                    != 0
            };
            assert_eq!(page.contours, 3, "{join} {d}");
            assert!(ink(175., 226.), "{join} {d}");
            assert!(!ink(250., 550.), "{join} {d}");
            assert_eq!(ink(90., 140.), join == "miter");
            assert_eq!(ink(102., 152.), join != "bevel");
        }
    }
}

#[test]
fn close_round_joins_at_any_origin() {
    for x in [127, 128, 129, 256] {
        let path = format!(
            r#"<path fill="none" stroke="black" stroke-width="150" stroke-linejoin="round" d="M{x} 179h50v52h-50Z"/>"#
        );
        let page = paint(&path, None).unwrap();
        assert_eq!((page.left, page.contours), (x - 75, 1));
    }
}

#[test]
fn local_instances_use_call_site_style_and_target_transform() {
    use kurbo::Shape;
    let source = r##"
    <g transform="translate(20 30)" fill="white">
      <use href="#fleck" x="25px" y="10" transform="translate(300 0) scale(-2 3)" style="fill:#246"/>
    </g>
    <defs>
      <g fill="white" transform="translate(90 150)">
        <path id="fleck" transform="translate(5 7)" d="M0 0H45V20H0Z"/>
      </g>
    </defs>"##;
    let p = paint(source, Some("white")).unwrap();
    let drawing = super::svg::parse(&PAGE, &p.svg).unwrap();
    assert_eq!(
        drawing.paths[0].bounding_box(),
        kurbo::Rect::new(170., 559., 260., 619.)
    );
    assert!(p.svg.contains("#224466"));
    assert!(one(source).is_err());
}

#[test]
fn instances_expand_each_stroke_before_placing_it() {
    use kurbo::Shape;
    let p = paint(
        r##"
      <defs><line id="bar" x1="20" y1="20" x2="120" y2="20" stroke-linecap="square"/></defs>
      <g xmlns:xlink="http://www.w3.org/1999/xlink" fill="none" stroke="#246" stroke-width="40">
        <use xlink:href="#bar" x="20" y="30" stroke-width="20" transform="scale(2 3)"/>
        <use href="#bar" x="200" y="300"/>
      </g>"##,
        None,
    )
    .unwrap();
    let drawing = super::svg::parse(&PAGE, &p.svg).unwrap();
    let boxes: Vec<_> = drawing.paths.iter().map(|p| p.bounding_box()).collect();
    assert_eq!(boxes.len(), 2);
    assert!(boxes.contains(&kurbo::Rect::new(60., 520., 300., 580.)));
    assert!(boxes.contains(&kurbo::Rect::new(200., 360., 340., 400.)));
}

#[test]
fn nested_cutters_share_a_path_and_keep_independent_fill_rules() {
    use kurbo::Shape;
    let p = paint(
        r##"
    <defs>
      <g id="inlay">
        <use href="#port"/>
        <rect x="60" y="70" width="40" height="60" fill="black"/>
      </g>
      <path id="port" d="M0 0H160V200H0Z M40 40H120V160H40Z"/>
    </defs>
    <rect x="20" y="50" width="460" height="600"/>
    <g style="fill:white">
      <use href="#inlay" x="60" y="150" fill-rule="evenodd"/>
      <use href="#inlay" x="280" y="150"/>
    </g>"##,
        Some("white"),
    )
    .unwrap();
    let art = super::svg::parse(&PAGE, &p.svg).unwrap();
    let ink = |x, y| {
        art.paths
            .iter()
            .map(|p| p.winding((x, 700. - y).into()))
            .sum::<i32>()
            != 0
    };
    assert_eq!(p.contours, 5);
    assert!(!ink(70., 210.) && !ink(290., 210.));
    assert!(ink(105., 205.) && !ink(325., 205.));
    assert!(ink(140., 250.) && ink(360., 250.));
}

#[test]
fn require_a_unique_local_target_and_bound_the_painted_page() {
    let common = r#"<rect x="10" y="10" width="20" height="20"/>"#;
    for body in [
        r##"<use href="#missing"/>"##,
        r##"<defs><g id="a"><use href="#a"/></g></defs><use href="#a"/>"##,
        r##"<defs><g id="a"><use href="#b"/></g><g id="b"><use href="#a"/></g></defs><use href="#a"/>"##,
        r##"<defs><g id="a"/></defs><use href="other.svg#a"/>"##,
        r##"<defs><g id="a"/></defs><use href="#a" x="20%"/>"##,
        r##"<defs><g id="a"/></defs><use href="#a" transform="scale(0)"/>"##,
        r##"<defs><g id="a"/></defs><use href="#a" style="fill:black" fill="white"/>"##,
        r##"<defs><g id="a"/></defs><use href="#a"><g/></use>"##,
        r##"<defs><g id="a" opacity=".5"/></defs>"##,
        r##"<defs><g id="a"/></defs><g id="a"/>"##,
        r##"<defs><g id="a"/></defs><use xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="#a" href="#a"/>"##,
    ] {
        assert!(paint(&format!("{common}{body}"), None).is_err(), "{body}");
    }
    let mut body = r#"<defs><rect id="square" width="10" height="10"/></defs>"#.to_string();
    for i in 0..32 {
        body += &format!(r##"<use href="#square" y="{}"/>"##, i * 20);
    }
    assert_eq!(paint(&body, None).unwrap().contours, 32);
    body += common;
    assert!(paint(&body, None).is_err());
}

#[test]
fn two_strokes_sharing_an_edge_with_a_third_cutting_object() {
    use kurbo::Shape;
    let strokes = r#"<g fill="none" stroke="black" stroke-width="100">
      <path d="M100 60V600"/><path d="M200 60V600"/></g>"#;
    let cut =
        |x| format!(r#"{strokes}<rect fill="white" x="{x}" y="200" width="60" height="80"/>"#);
    let ink = |body: &str| {
        let page = paint(body, Some("white")).unwrap();
        super::svg::parse(&PAGE, &page.svg).unwrap().paths
    };
    let original = ink(strokes);
    assert_eq!(original.len(), 1);
    assert_eq!(ink(&cut(320)), original);
    let punched = ink(&cut(120));
    assert_eq!(punched.len(), 2);
    assert_eq!(
        punched
            .iter()
            .map(|p| p.winding((150., 460.).into()))
            .sum::<i32>(),
        0
    );
    let collapsed = format!(r#"{strokes}<path fill="white" d="M120 200H120.000000001V201H120Z"/>"#);
    let error = paint(&collapsed, Some("white")).err().unwrap();
    assert!(
        error.contains("object 3")
            && error.contains("cutout")
            && error.contains("new object")
            && error.contains("collapsed")
            && error.contains("contour 1, segment 1 near local SVG (120.0000, 200.0000)"),
        "{error}"
    );
}

#[test]
fn a_new_layer_can_change_the_grid_under_the_preceding_union() {
    // A scaled serif meets a straight upright. Adding its foot changes
    // the conversion bounds. The short edge belongs to the old join.
    let body = r#"<g transform="translate(0 180) scale(.912 0.7428571428571429)">
      <path transform="translate(84)" d="M0 23Q170 -17 170 15V157H0V129Q0 99 -33 85Q-69 68 -64 23Z"/>
      <rect x="84" y="60" width="170" height="580"/>
      <rect x="84" y="624" width="170" height="76"/>
    </g>"#;
    let error = paint(body, None).err().unwrap();
    assert!(
        error.contains("object 3")
            && error.contains("accumulated ink")
            && error.contains("near local SVG (231.6480, 224.5714)"),
        "{error}"
    );
}

#[test]
fn a_multilingual_sheet_keeps_late_groups_and_their_source_lines() {
    let sheet = |count| {
        let mut svg = String::from(
            r#"<svg xmlns="http://www.w3.org/2000/svg">
<defs><path id="stem" d="M50 100H100V600H50Z"/></defs>
<g id="art">
"#,
        );
        for i in 0..count {
            let c = char::from_u32(0x4e00 + i).unwrap();
            svg.push_str(&format!(
                "<g data-chars=\"{c}\" data-width=\"500\"><use href=\"#stem\"/></g>\r\n"
            ));
        }
        svg.push_str("</g></svg>");
        svg
    };
    let panels = super::PageCache::default()
        .trial(PAGE, &sheet(512), None)
        .unwrap();
    assert_eq!(panels.len(), 512);
    for (i, panel) in panels.iter().enumerate() {
        assert_eq!(panel.line, 4 + i as u32);
        assert_eq!(panel.parts, ["stem"]);
        assert_eq!(panel.page.as_ref().unwrap().advance, 500);
    }
    let error = super::sheet(PAGE, &sheet(513), None).err().unwrap();
    assert!(error.contains("512") && error.contains("513"));
}
