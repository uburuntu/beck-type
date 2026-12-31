//! Convert single-ink SVG pages into editable compound paths for review.
//! Runs the locally installed Inkscape only for explicitly requested strokes.
mod shapes;
mod unite;
use super::{
    Page, contours,
    geometry::{self, PathMode},
    source, svg,
};
use crate::{digest, project, read, write};
use kurbo::{Affine, BezPath};
use roxmltree::Node;
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    fmt::Write as _,
    fs,
    io::Write as _,
    path::Path,
    process::{Command, Stdio},
};
use svgtypes::SimplePathSegment as Op;

const NS: &str = "http://www.w3.org/2000/svg";
const SODIPODI: &str = "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd";
type Check<T> = Result<T, String>;
const PROFILE: &str = "Use only closed solid paths or strokes with fill=none. Save one page per character as Plain SVG.";

#[derive(Clone, Default)]
struct Style(BTreeMap<String, String>);
impl Style {
    fn get<'a>(&'a self, name: &str, default: &'a str) -> &'a str {
        self.0.get(name).map(String::as_str).unwrap_or(default)
    }
    fn derive(&self, node: Node, primitives: bool) -> Check<Self> {
        let mut s = self.clone();
        let mut seen = BTreeSet::new();
        let mut set = |key: &str, value: &str| -> Check<()> {
            if !seen.insert(key.to_string()) {
                return Err(format!("repeated {key}"));
            }
            let value = match key {
                "fill" | "stroke" => color(value)?,
                "fill-rule" if matches!(value, "evenodd" | "nonzero") => value.to_string(),
                "stroke-linecap" if matches!(value, "butt" | "round" | "square") => {
                    value.to_string()
                }
                "stroke-linejoin" if matches!(value, "round" | "miter" | "bevel") => {
                    value.to_string()
                }
                "stroke-width" | "stroke-miterlimit" => {
                    let width = key == "stroke-width";
                    let n = if width {
                        value.strip_suffix("px").unwrap_or(value)
                    } else {
                        value
                    };
                    let x = n.parse::<f64>().map_err(|_| "invalid stroke measurement")?;
                    if !(if width { 0.01..=4000. } else { 1.0..=100. }).contains(&x) {
                        return Err("unsupported stroke measurement".into());
                    }
                    x.to_string()
                }
                "fill-opacity" | "stroke-opacity" | "opacity" if value == "1" => String::new(),
                "stroke-dasharray" if value == "none" => String::new(),
                _ => return Err(format!("unsupported {key}. {PROFILE}")),
            };
            s.0.insert(key.to_string(), value);
            Ok(())
        };
        for a in node.attributes() {
            if a.namespace().is_some() {
                return Err(PROFILE.into());
            }
            match a.name() {
                "d" if node.has_tag_name((NS, "path")) => (),
                k if primitives && shapes::attribute(node.tag_name().name(), k) => (),
                "id" | "style" | "transform" => (),
                k => set(k, a.value().trim())?,
            }
        }
        for pair in node
            .attribute("style")
            .unwrap_or("")
            .split(';')
            .map(str::trim)
            .filter(|s| !s.is_empty())
        {
            let (k, v) = pair.split_once(':').ok_or("invalid style")?;
            set(k.trim(), v.trim())?;
        }
        Ok(s)
    }
}
pub(super) fn color(v: &str) -> Check<String> {
    let c = v.to_ascii_lowercase();
    match c.as_str() {
        "none" => Ok(c),
        "black" => Ok("#000000".into()),
        "white" => Ok("#ffffff".into()),
        _ if c.starts_with('#') && c[1..].bytes().all(|x| x.is_ascii_hexdigit()) => match c.len() {
            7 => Ok(c),
            4 => Ok(format!(
                "#{}",
                c[1..].chars().flat_map(|x| [x, x]).collect::<String>()
            )),
            _ => Err("expected opaque #rgb or #rrggbb".into()),
        },
        _ => Err("use a single opaque #rgb or #rrggbb ink".into()),
    }
}

struct Layer {
    style: Style,
    matrix: Affine,
    path: BezPath,
    id: Option<String>,
    cutter: bool,
}
struct Scene {
    page: Page,
    width: u16,
    layers: Vec<Layer>,
    ink: String,
}
fn inert(n: Node) -> bool {
    n.is_comment() || n.is_text() && n.text().unwrap_or_default().trim().is_empty()
}
fn read_path(d: &str, mode: PathMode) -> Check<BezPath> {
    geometry::check_commands(d, mode)?;
    let mut p = BezPath::new();
    for (i, cmd) in svgtypes::SimplifyingPathParser::from(d).enumerate() {
        if i >= 2048 {
            return Err("simplify this path".into());
        }
        match cmd.map_err(|_| "invalid path commands")? {
            Op::MoveTo { x, y } => p.move_to((x, y)),
            Op::LineTo { x, y } => p.line_to((x, y)),
            Op::Quadratic { x1, y1, x, y } => p.quad_to((x1, y1), (x, y)),
            Op::CurveTo {
                x1,
                y1,
                x2,
                y2,
                x,
                y,
            } => p.curve_to((x1, y1), (x2, y2), (x, y)),
            Op::ClosePath => p.close_path(),
        }
    }
    if p.elements().len() < 2
        || !p.is_finite()
        || !kurbo::Rect::new(-16000., -16000., 16000., 16000.).contains_rect(p.control_box())
    {
        return Err("empty or out-of-range path".into());
    }
    Ok(p)
}
impl Scene {
    fn read(page: Page, source: &str, mode: &Method) -> Check<Self> {
        if source.len() > 256 * 1024 {
            return Err("SVG exceeds 256 KiB".into());
        }
        let doc = roxmltree::Document::parse(source).map_err(|_| "invalid SVG")?;
        let root = doc.root_element();
        if !root.has_tag_name((NS, "svg")) || doc.descendants().any(|n| n.is_pi()) {
            return Err(PROFILE.into());
        }
        for a in root.attributes() {
            match (a.namespace(), a.name()) {
                (None, "width" | "height" | "id" | "viewBox" | "version")
                | (Some(SODIPODI), "docname") => (),
                _ => return Err(PROFILE.into()),
            }
        }
        let width = svg::page_width(&page, root)?;
        let mut result = Scene {
            page,
            width,
            layers: vec![],
            ink: String::new(),
        };
        result.visit(root, Style::default(), Affine::IDENTITY, 0, mode)?;
        if result.layers.is_empty() {
            return Err("empty artwork".into());
        }
        Ok(result)
    }
    fn visit(
        &mut self,
        node: Node,
        parent: Style,
        outer: Affine,
        depth: usize,
        mode: &Method,
    ) -> Check<()> {
        let unite = matches!(mode, Method::Unite(_));
        if depth > 8 {
            return Err("too many nested groups".into());
        }
        for child in node.children().filter(|n| !inert(*n)) {
            if depth == 0
                && ((child.has_tag_name((NS, "title")) && child.children().all(|n| n.is_text()))
                    || ((child.has_tag_name((NS, "defs"))
                        || child.has_tag_name((SODIPODI, "namedview")))
                        && child.children().all(inert)))
            {
                continue;
            }
            if !unite && shapes::supported(child.tag_name().name()) {
                return Err(
                    "use --unite for basic SVG shapes or convert them to paths first".into(),
                );
            }
            let style = parent.derive(child, unite)?;
            let mut matrix = outer;
            if let Some(t) = child.attribute("transform") {
                let m = t
                    .parse::<svgtypes::Transform>()
                    .map_err(|_| "invalid transform")?;
                matrix = outer * Affine::new([m.a, m.b, m.c, m.d, m.e, m.f]);
                if !matrix.is_finite()
                    || matrix.determinant().abs() < 1e-7
                    || matrix.as_coeffs().iter().any(|x| x.abs() > 16000.)
                {
                    return Err("invalid or collapsed transform".into());
                }
            }
            if child.has_tag_name((NS, "g")) {
                self.visit(child, style, matrix, depth + 1, mode)?;
                continue;
            }
            let tag = child.tag_name();
            if tag.namespace() != Some(NS)
                || !(tag.name() == "path" || unite && shapes::supported(tag.name()))
                || !child.children().all(inert)
                || self.layers.len() >= 32
            {
                return Err(PROFILE.into());
            }
            let fill = style.get("fill", "#000000");
            let stroke = style.get("stroke", "none");
            if (fill == "none") == (stroke == "none") {
                return Err(PROFILE.into());
            }
            let c = if stroke != "none" { stroke } else { fill };
            let cutter = matches!(mode, Method::Unite(Some(color)) if color == c);
            if !cutter {
                if !self.ink.is_empty() && self.ink != c {
                    return Err(if unite {
                        format!(
                            "found both {} and {c}. Use one ink and choose an explicit --cutout COLOR for holes",
                            self.ink
                        )
                    } else {
                        "multiple inks. Cut holes into a compound path or use --unite --cutout COLOR".into()
                    });
                }
                self.ink = c.to_owned();
            }
            let path = if tag.name() == "path" {
                let policy = if stroke == "none" {
                    PathMode::Filled
                } else if unite {
                    PathMode::Stroke
                } else {
                    PathMode::StraightStroke
                };
                read_path(child.attribute("d").ok_or("missing d")?, policy)?
            } else {
                shapes::path(child, stroke != "none", unite::tolerance(matrix)?)?
            };
            self.layers.push(Layer {
                style,
                matrix,
                path,
                id: None,
                cutter,
            });
        }
        Ok(())
    }
    fn finish(self, expanded: &BTreeMap<String, BezPath>) -> Check<String> {
        let mut all = Vec::new();
        let mut joined = String::new();
        for layer in self.layers {
            let p = if let Some(id) = &layer.id {
                expanded.get(id).ok_or("missing stroke")?
            } else {
                &layer.path
            };
            let d = (layer.matrix * p.clone()).to_svg();
            let even_odd =
                layer.id.is_none() && layer.style.get("fill-rule", "nonzero") == "evenodd";
            let drawing = geometry::parse(&self.page, self.width, &d, even_odd)?;
            all.extend(drawing.paths);
            joined.push_str(&d);
            joined.push(' ');
        }
        // Independent ink objects cannot overlap, touch, or fill another
        // object's ink. A separate island inside a counter is fine.
        contours::validate(&all, false).map_err(|e| {
            format!(
                "check separate shapes: {}. To paint overlaps, try --unite",
                e.svg(self.page.baseline)
            )
        })?;
        let (w, y, h, c) = (self.width, self.page.top, self.page.height, self.ink);
        let svg = format!(
            r#"<svg xmlns="{NS}" width="{w}" height="{h}" viewBox="0 {y} {w} {h}"><path fill="{c}" fill-rule="evenodd" d="{joined}"/></svg>"#
        );
        // Check exact geometry as well as rounded, including nesting across layers.
        svg::parse(&self.page, &svg)?;
        Ok(svg)
    }
}
fn expand(scenes: &mut [Option<Scene>], strokes: Strokes) -> Check<BTreeMap<String, BezPath>> {
    let mut body = String::new();
    let mut expected = BTreeSet::new();
    for scene in scenes.iter_mut().flatten() {
        for layer in &mut scene.layers {
            let s = &layer.style;
            if s.get("stroke", "none") == "none" {
                continue;
            }
            let id = format!("s{}", expected.len());
            let d = layer.path.to_svg();
            let (w, cap, join, miter) = (
                s.get("stroke-width", "1"),
                s.get("stroke-linecap", "butt"),
                s.get("stroke-linejoin", "miter"),
                s.get("stroke-miterlimit", "4"),
            );
            // Recreate only numeric, parsed paths and the approved stroke properties.
            // No source XML, file paths, IDs, actions or references are forwarded.
            write!(body,r##"<path id="{id}" fill="none" stroke="#112233" stroke-width="{w}" stroke-linecap="{cap}" stroke-linejoin="{join}" stroke-miterlimit="{miter}" d="{d}"/>"##).unwrap();
            layer.id = Some(id.clone());
            expected.insert(id);
        }
    }
    if expected.is_empty() {
        return Ok(BTreeMap::new());
    }
    if strokes == Strokes::Reject {
        return Err(
            "try --unite for overlapping ink and curved strokes or --inkscape for separate straight strokes"
                .into(),
        );
    }
    if body.len() > 1024 * 1024 || expected.len() > 256 {
        return Err("prepare fewer drawings together".into());
    }
    let input = format!(
        r#"<svg xmlns="{NS}" width="1000" height="1000" viewBox="0 0 1000 1000">{body}</svg>"#
    );
    let mut child = Command::new("inkscape")
        .args([
            "--pipe",
            "--actions=select-all:no-groups;object-stroke-to-path",
            "--export-plain-svg",
            "--export-type=svg",
            "--export-filename=-",
        ])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|_| "install Inkscape 1.4 to expand strokes")?;
    let written = child.stdin.take().unwrap().write_all(input.as_bytes());
    let output = child
        .wait_with_output()
        .map_err(|_| "Inkscape interrupted")?;
    if !output.status.success() || written.is_err() || output.stdout.len() > 16 * 1024 * 1024 {
        return Err("stroke expansion failed".into());
    }
    let text = std::str::from_utf8(&output.stdout).map_err(|_| "invalid expansion text")?;
    let doc = roxmltree::Document::parse(text).map_err(|_| "invalid SVG from Inkscape")?;
    let mut map = BTreeMap::new();
    let root = doc.root_element();
    if !root.has_tag_name((NS, "svg"))
        || root.attribute("viewBox") != Some("0 0 1000 1000")
        || root.attribute("transform").is_some()
    {
        return Err("unexpected Inkscape page".into());
    }
    for child in root.children().filter(|n| !inert(*n)) {
        if child.has_tag_name((NS, "defs")) && child.children().all(inert) {
            continue;
        }
        if !child.has_tag_name((NS, "path"))
            || child.attribute("transform").is_some()
            || !child.children().all(inert)
        {
            return Err("unexpected Inkscape output".into());
        }
        let style = Style::default().derive(child, false)?;
        let id = child.attribute("id").ok_or("missing stroke identity")?;
        if !expected.remove(id)
            || style.get("stroke", "none") != "none"
            || style.get("fill", "#000000") != "#112233"
            || style.get("fill-rule", "nonzero") != "nonzero"
        {
            return Err("unexpected stroke or fill".into());
        }
        map.insert(
            id.to_owned(),
            read_path(
                child.attribute("d").ok_or("missing stroke d")?,
                PathMode::Filled,
            )?,
        );
    }
    if !expected.is_empty() {
        return Err("missing expanded strokes".into());
    }
    Ok(map)
}

/// Options for preparing disjoint paths. For overlapping artwork and
/// native curve expansion use [unite] instead.
#[derive(Clone, Copy, PartialEq, Eq, Default)]
pub enum Strokes {
    #[default]
    Reject,
    /// Pass only reconstructed numeric paths to Inkscape on PATH.
    Inkscape,
}

enum Method {
    Separate(Strokes),
    Unite(Option<String>),
}
impl Method {
    fn unite(cutout: Option<&str>) -> Check<Self> {
        let cutter = cutout.map(color).transpose()?;
        if cutter.as_deref() == Some("none") {
            return Err("choose an opaque cutout color or omit --cutout".into());
        }
        Ok(Self::Unite(cutter))
    }
}

/// One page for side-by-side review against the original source.
pub struct Prepared {
    pub svg: String,
    pub expanded: bool,
    pub advance: u16,
    pub left: i16,
    pub contours: usize,
}

/// Prepare named pages in one pass. Existing simple outlines retain their
/// exact source bytes. Either all pages pass geometry checks or none return.
pub fn pages(
    page: Page,
    sources: &BTreeMap<String, String>,
    strokes: Strokes,
) -> Check<BTreeMap<String, Prepared>> {
    convert(page, sources, &Method::Separate(strokes))
}

/// Paint overlapping shapes in SVG order. All ink must have one opaque
/// color. Objects painted in the optional cutout color remove earlier
/// ink. Stroke expansion and curve operations run locally in Rust.
pub fn unite(
    page: Page,
    sources: &BTreeMap<String, String>,
    cutout: Option<&str>,
) -> Check<BTreeMap<String, Prepared>> {
    convert(page, sources, &Method::unite(cutout)?)
}

pub(super) fn layered(page: Page, raw: &str, cutout: Option<&str>) -> Check<String> {
    let scene = Scene::read(page, raw, &Method::unite(cutout)?)?;
    unite::finish(&scene)
}

fn convert(
    page: Page,
    sources: &BTreeMap<String, String>,
    mode: &Method,
) -> Check<BTreeMap<String, Prepared>> {
    if !(1..=256).contains(&sources.len()) {
        return Err("prepare 1 to 256 SVG pages at a time".into());
    }
    let mut scenes = Vec::new();
    for (name, svg) in sources {
        if matches!(mode, Method::Separate(_)) && svg::parse(&page, svg).is_ok() {
            scenes.push(None);
        } else {
            scenes.push(Some(
                Scene::read(page, svg, mode).map_err(|e| format!("{name}: {e}"))?,
            ));
        }
    }
    let expanded = match mode {
        Method::Separate(strokes) => expand(&mut scenes, *strokes)?,
        Method::Unite(_) => BTreeMap::new(),
    };
    let mut ready = BTreeMap::new();
    for ((name, original), scene) in sources.iter().zip(scenes) {
        let (drawing, used) = if let Some(scene) = scene {
            let used = scene
                .layers
                .iter()
                .any(|l| l.style.get("stroke", "none") != "none");
            let result = match mode {
                Method::Separate(_) => scene.finish(&expanded),
                Method::Unite(_) => unite::finish(&scene),
            };
            (result.map_err(|e| format!("{name}: {e}"))?, used)
        } else {
            (original.clone(), false)
        };
        let (advance, left, contours) =
            super::measure(page, &drawing).map_err(|e| format!("{name}: {e}"))?;
        ready.insert(
            name.clone(),
            Prepared {
                svg: drawing,
                expanded: used,
                advance,
                left,
                contours,
            },
        );
    }
    Ok(ready)
}

/// Write reviewed candidates into a new directory, leaving the originals,
/// editable art, settings and any existing font untouched.
pub fn stage(
    dir: &Path,
    dest: &Path,
    inputs: &[impl AsRef<Path>],
    strokes: Strokes,
) -> Check<Value> {
    save(dir, dest, inputs, &Method::Separate(strokes))
}

/// Stage [unite] output in a new directory. The accepted source and
/// original SVG pages remain untouched during review.
pub fn stage_united(
    dir: &Path,
    dest: &Path,
    inputs: &[impl AsRef<Path>],
    cutout: Option<&str>,
) -> Check<Value> {
    save(dir, dest, inputs, &Method::unite(cutout)?)
}

fn save(dir: &Path, dest: &Path, inputs: &[impl AsRef<Path>], mode: &Method) -> Check<Value> {
    if !(1..=256).contains(&inputs.len()) {
        return Err("prepare 1 to 256 SVG pages at a time".into());
    }
    if dest.symlink_metadata().is_ok() {
        return Err("choose a new directory for the prepared pages".into());
    }
    let p = project(dir)?;
    if p.kind != "outline" {
        return Err("start an outline project with init --outline".into());
    }
    let manifest = read(dir, "outline.json")?;
    let design = source::Design::load(&manifest, &p)?;
    let mut names = BTreeSet::new();
    let mut sources = BTreeMap::new();
    for input in inputs {
        let path = input.as_ref();
        let Some(name) = path
            .file_name()
            .and_then(|s| s.to_str())
            .filter(|s| source::filename(s))
        else {
            return Err(
                "use simple .svg filenames with ASCII letters, numbers, dashes or underscores"
                    .into(),
            );
        };
        if !names.insert(name.to_ascii_lowercase()) {
            return Err(format!("repeated filename {name}"));
        }
        if !path
            .symlink_metadata()
            .is_ok_and(|m| m.is_file() && m.len() <= 256 * 1024)
        {
            return Err(format!(
                "expected a regular SVG file up to 256 KiB for {name}"
            ));
        }
        sources.insert(
            name.to_owned(),
            fs::read_to_string(path).map_err(|_| format!("cannot read UTF-8 {name}"))?,
        );
    }
    let drawings = convert(design.page, &sources, mode)?;
    let parent = dest
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let stage = tempfile::tempdir_in(parent)
        .map_err(|_| "cannot stage prepared pages. Choose a new directory inside an existing writable folder")?;
    let mut files = BTreeMap::new();
    for (name, drawing) in &drawings {
        write(stage.path(), name, drawing.svg.as_bytes())?;
        files.insert(
            name,
            json!({
                "source_sha256":digest(sources[name].as_bytes()),
                "sha256":digest(drawing.svg.as_bytes()),
                "expanded_strokes":drawing.expanded,
                "advance":drawing.advance,
                "left_side_bearing":drawing.left,
                "contours":drawing.contours
            }),
        );
    }
    if read(dir, "outline.json")? != manifest || project(dir)? != p {
        return Err("conflict: project changed during preparation".into());
    }
    for input in inputs {
        let path = input.as_ref();
        let name = path.file_name().and_then(|s| s.to_str()).unwrap();
        if !fs::read(path).is_ok_and(|bytes| bytes == sources[name].as_bytes()) {
            return Err(format!("conflict: {name} changed during preparation"));
        }
    }
    if dest.symlink_metadata().is_ok() || fs::rename(stage.path(), dest).is_err() {
        return Err("choose a new directory for the prepared pages".into());
    }
    let mut result = json!({"outline_sha256":digest(&manifest),"files":files});
    if let Method::Unite(cutout) = mode {
        result["unite"] = json!({"cutout":cutout,"order":"document"});
    }
    Ok(result)
}

#[cfg(test)]
mod tests;
