//! Extract letter groups in their own local coordinates. Moving a group
//! on the contact sheet does not move its glyph on the baseline.
use super::{
    Affine, BTreeMap, BTreeSet, Check, Method, NS, Node, Page, Prepared, Scene, Style, inert,
    parts, unite,
};
use crate::outline::measure;

fn number(s: &str) -> Check<f64> {
    s.parse::<f64>()
        .ok()
        .filter(|n| n.is_finite())
        .ok_or_else(|| format!("expected a number in SVG units, got {s:?}"))
}
fn field<'a>(node: Node<'a, '_>, key: &str, other: &str) -> Check<&'a str> {
    match (node.attribute(key), node.attribute(other)) {
        (Some(a), None) | (None, Some(a)) => Ok(a),
        _ => Err(format!("give each glyph group a single {key} attribute")),
    }
}

pub(super) fn layers<'a, 'i>(root: Node<'a, 'i>) -> Check<Vec<(Node<'a, 'i>, Style)>> {
    let mut groups = vec![];
    for node in root.children().filter(|n| !inert(*n)) {
        if node.has_tag_name((NS, "defs"))
            || (node.has_tag_name((NS, "title")) || node.has_tag_name((NS, "desc")))
                && node.children().all(|n| n.is_text())
        {
            continue;
        }
        if !node.has_tag_name((NS, "g")) {
            return Err(
                "put the artwork for each glyph in a group with data-chars and data-width".into(),
            );
        }
        match node.attribute("id") {
            Some("board")
                if !node.has_attribute("data-chars") && !node.has_attribute("data-char") =>
            {
                // Only the explicitly designated guide layer is excluded.
                // Do not let a misplaced letter disappear into that layer.
                for item in node.descendants().filter(|n| !inert(*n)) {
                    if !matches!(item.tag_name().name(), "g" | "rect" | "line" | "path")
                        || item.tag_name().namespace() != Some(NS)
                        || item.attributes().any(|a| {
                            !matches!(
                                a.name(),
                                "id" | "x"
                                    | "y"
                                    | "x1"
                                    | "x2"
                                    | "y1"
                                    | "y2"
                                    | "width"
                                    | "height"
                                    | "d"
                                    | "fill"
                                    | "stroke"
                                    | "stroke-width"
                                    | "opacity"
                                    | "transform"
                            ) || a.namespace().is_some()
                                || matches!(a.name(), "fill" | "stroke")
                                    && !a
                                        .value()
                                        .chars()
                                        .all(|c| c.is_ascii_alphanumeric() || c == '#')
                        })
                    {
                        return Err("keep only static guides in the board layer".into());
                    }
                }
            }
            Some("art")
                if !node.has_attribute("data-chars") && !node.has_attribute("data-char") =>
            {
                let parent = Style::default().derive(node, true)?;
                if node.has_attribute("transform") {
                    return Err(
                        "place a sheet translation on each glyph group and keep art untransformed"
                            .into(),
                    );
                }
                for child in node.children().filter(|n| !inert(*n)) {
                    if !child.has_tag_name((NS, "g")) {
                        return Err("expected only glyph groups inside art".into());
                    }
                    groups.push((child, parent.clone()));
                }
            }
            _ => groups.push((node, Style::default())),
        }
    }
    const MAX_GROUPS: usize = 512;
    if !(1..=MAX_GROUPS).contains(&groups.len()) {
        return Err(format!(
            "include 1 to {MAX_GROUPS} glyph groups on the sheet, found {}. For separate pages use prepare --unite and propose --add",
            groups.len()
        ));
    }
    Ok(groups)
}

/// One measured page and the shared definitions it used, including
/// references nested inside other definitions.
pub struct Panel {
    pub page: Prepared,
    pub parts: Vec<String>,
}

/// Convert a contact sheet of labeled groups to one measured SVG page
/// per group. A group like `data-chars="OО" data-width="650"` shares a
/// drawing. Its own translation arranges the sheet. Child transforms
/// change the artwork. Use `data-em` on the root to scale the whole set
/// from a different unit grid. The default is 1,000 units per em.
pub fn sheet(page: Page, source: &str, cutout: Option<&str>) -> Check<BTreeMap<String, Panel>> {
    convert(page, source, cutout, |_, scene| prepare(&scene))
}

fn prepare(scene: &Scene) -> Check<Prepared> {
    measured(scene, unite::finish(scene)?)
}

fn measured(scene: &Scene, svg: String) -> Check<Prepared> {
    let page = scene.page;
    let expanded = scene
        .layers
        .iter()
        .any(|l| l.style.get("stroke", "none") != "none");
    let (advance, left, contours) = measure(page, &svg)?;
    let prepared = Prepared {
        svg,
        expanded,
        advance,
        left,
        contours,
    };
    Ok(prepared)
}

// Within one operation, the same panel can appear in the old master,
// a proposed revision, its validation and a proof. Always resolve every
// use, transform and paint property again. Reuse expensive curve unions
// only when the complete inputs to finish and measure agree.
#[derive(Default)]
pub(in crate::outline) struct PageCache {
    pages: BTreeMap<String, Vec<(Scene, Prepared)>>,
    retained: usize,
}

impl PageCache {
    pub(in crate::outline) fn sheet(
        &mut self,
        page: Page,
        source: &str,
        cutout: Option<&str>,
    ) -> Check<BTreeMap<String, Panel>> {
        convert(page, source, cutout, |group, scene| {
            self.cached(group, scene, prepare)
        })
    }

    fn cached(
        &mut self,
        group: &str,
        scene: Scene,
        make: impl FnOnce(&Scene) -> Check<Prepared>,
    ) -> Check<Prepared> {
        let entries = self.pages.entry(group.to_owned()).or_default();
        if let Some((_, prepared)) = entries.iter().find(|(input, _)| *input == scene) {
            return Ok(prepared.clone());
        }
        let prepared = make(&scene)?;
        // Bound retained geometry even on sheets full of repeated instances.
        let cost = scene
            .layers
            .iter()
            .map(|l| l.path.elements().len() + 32)
            .sum::<usize>();
        if self.retained + cost <= 100_000 {
            self.retained += cost;
            entries.push((scene, prepared.clone()));
        }
        Ok(prepared)
    }
}

fn convert(
    page: Page,
    source: &str,
    cutout: Option<&str>,
    mut make: impl FnMut(&str, Scene) -> Check<Prepared>,
) -> Check<BTreeMap<String, Panel>> {
    let mut result = BTreeMap::new();
    each(page, source, cutout, |chars, scene, parts| {
        let prepared = make(chars, scene)?;
        result.insert(
            chars.to_owned(),
            Panel {
                page: prepared,
                parts,
            },
        );
        Ok(())
    })?;
    Ok(result)
}

// The source board and the font must agree on placement, part usage,
// paint order and inheritance. Only the latter needs a contour union.
pub(super) fn each(
    page: Page,
    source: &str,
    cutout: Option<&str>,
    mut visit: impl FnMut(&str, Scene, Vec<String>) -> Check<()>,
) -> Check<()> {
    scan(page, source, cutout, |chars, _, resolved| {
        let (scene, parts) = resolved?;
        visit(chars, scene, parts)
    })
}

// Structural errors make group ownership ambiguous. Once ownership is known,
// a draft can recover from a local failure without weakening strict import.
fn document(source: &str) -> Check<roxmltree::Document<'_>> {
    if source.len() > 256 * 1024 {
        return Err(format!(
            "SVG sheet exceeds 256 KiB (262144 bytes), found {} bytes. Simplify the sheet or use separate pages with prepare --unite and propose --add",
            source.len()
        ));
    }
    let doc =
        roxmltree::Document::parse(source).map_err(|e| format!("invalid SVG near {}", e.pos()))?;
    let root = doc.root_element();
    if !root.has_tag_name((NS, "svg")) || doc.descendants().any(|n| n.is_pi()) {
        return Err("expected a plain SVG contact sheet".into());
    }
    Ok(doc)
}

/// Read the same group labels as the renderer without resolving a single path.
/// Split groups and local exceptions require a comparison of the actual pages later.
pub(in crate::outline) fn membership(source: &str) -> Check<Vec<String>> {
    let doc = document(source)?;
    layers(doc.root_element())?
        .into_iter()
        .map(|(node, _)| field(node, "data-chars", "data-char").map(str::to_owned))
        .collect()
}

fn scan(
    page: Page,
    source: &str,
    cutout: Option<&str>,
    mut visit: impl FnMut(&str, u32, Check<(Scene, Vec<String>)>) -> Check<()>,
) -> Check<()> {
    let doc = document(source)?;
    let root = doc.root_element();
    for a in root.attributes() {
        if a.namespace().is_some()
            || !matches!(
                a.name(),
                "id" | "width"
                    | "height"
                    | "version"
                    | "viewBox"
                    | "data-em"
                    | "data-cap"
                    | "data-baseline"
            )
        {
            return Err(format!("unsupported sheet attribute {}", a.name()));
        }
    }
    for node in root.descendants().filter(Node::is_element) {
        if (node.has_tag_name((NS, "title")) || node.has_tag_name((NS, "desc")))
            && node
                .attributes()
                .any(|a| a.name() != "id" || a.namespace().is_some())
        {
            return Err("keep only plain text in title and desc".into());
        }
        if node.has_tag_name((NS, "defs")) && node.parent() != Some(root) {
            return Err("keep shared definitions in defs at the root of the sheet".into());
        }
        if node.tag_name().namespace() != Some(NS) {
            return Err("use only plain SVG elements in the sheet".into());
        }
    }
    let em = number(root.attribute("data-em").unwrap_or("1000"))?;
    if !(10.0..=16000.0).contains(&em) {
        return Err("use a data-em between 10 and 16000".into());
    }
    let scale = 1000.0 / em;
    let baseline = f64::from(page.baseline);
    if let Some(y) = root.attribute("data-baseline")
        && (number(y)? * scale - baseline).abs() > 1e-7
    {
        return Err(format!(
            "check data-em. The sheet baseline must scale to {baseline}"
        ));
    }
    if let Some(cap) = root.attribute("data-cap")
        && number(cap)? <= 0.
    {
        return Err("expected a positive cap height".into());
    }
    let groups = layers(root)?;
    let mode = Method::unite(cutout)?;
    let mut painter = parts::Painter::new(root, &mode)?;
    let mut seen = BTreeSet::new();
    // Groups are visited in document order. Count source lines once,
    // even for a dense, single-line sheet with hundreds of panels.
    let (mut offset, mut line) = (0, 1);
    for (group, parent) in groups {
        let start = group.range().start;
        line += source.as_bytes()[offset..start]
            .iter()
            .filter(|&&b| b == b'\n')
            .count() as u32;
        offset = start;
        let chars = field(group, "data-chars", "data-char")?;
        if let Some(c) = chars.chars().find(|c| c.is_whitespace() && !c.is_control()) {
            return Err(format!(
                "U+{:04X} has no drawing. Set space for U+0020 or add a space separator with its advance to spaces in outline.json",
                c as u32
            ));
        }
        if chars.is_empty()
            || !chars
                .chars()
                .all(|c| !c.is_control() && crate::label::visible(c) && seen.insert(c))
        {
            return Err(format!(
                "choose distinct visible characters for each group, check {chars:?}"
            ));
        }
        let page_art = || -> Check<Scene> {
            let width = number(field(group, "data-width", "data-advance")?)? * scale;
            if (width - width.round()).abs() > 1e-7 || !(1.0..=4000.0).contains(&width.round()) {
                return Err(
                    "choose an advance that scales to a whole number between 1 and 4000".into(),
                );
            }
            // The board can be many rows tall. Its translation never
            // enters glyph space, so only the artwork has a size bound.
            let [a, b, c, d, ..] = parts::local_transform(group)?.as_coeffs();
            if [a, b, c, d] != [1., 0., 0., 1.] {
                return Err("only a layout translation belongs on the page. Move other transforms inside its group".into());
            }
            Ok(Scene {
                page,
                width: width.round() as u16,
                layers: vec![],
                ink: String::new(),
            })
        };
        let mut render = || -> Check<(Scene, Vec<String>)> {
            let mut scene = page_art()?;
            let style = parent.read(group, true, true)?;
            painter.page(&mut scene, group, style, Affine::scale(scale))?;
            if scene.layers.is_empty() {
                return Err("empty drawing".into());
            }
            let parts = std::mem::take(&mut painter.used).into_iter().collect();
            Ok((scene, parts))
        };
        visit(chars, line, render()).map_err(|e| format!("glyph {chars:?}: {e}"))?;
    }
    Ok(())
}

/// Independent panels for a private proof. Never install this collection.
pub(in crate::outline) struct TrialPanel {
    pub group: String,
    pub line: u32,
    pub parts: Vec<String>,
    pub stage: &'static str,
    pub bounds: Option<kurbo::Rect>,
    pub width: Option<u16>,
    pub page: Check<Prepared>,
    // Resolved positive paint, before the union hides any detail.
    pub shared: Vec<(String, usize, kurbo::BezPath)>,
    pub ends: Vec<super::terminals::End>,
    pub truncated: bool,
}

impl PageCache {
    pub(in crate::outline) fn trial(
        &mut self,
        page: Page,
        source: &str,
        cutout: Option<&str>,
    ) -> Check<Vec<TrialPanel>> {
        use kurbo::Shape;
        let mut panels = Vec::new();
        let mut remaining = 100_000usize;
        scan(page, source, cutout, |group, line, resolved| {
            let mut stage = "resolve";
            let mut bounds = None;
            let mut width = None;
            let mut parts = Vec::new();
            let mut shared = Vec::new();
            let mut ends = Vec::new();
            let mut truncated = false;
            let page = resolved.and_then(|(scene, used)| {
                width = Some(scene.width);
                parts = used;
                ends = super::terminals::ends(&scene);
                for layer in &scene.layers {
                    if let Some((id, offset)) = &layer.shared
                        && !layer.cutter
                        && let Ok((path, _)) = unite::painted(layer)
                    {
                        if id.is_empty() || path.elements().len() > remaining {
                            truncated = true;
                            break;
                        }
                        remaining -= path.elements().len();
                        shared.push((id.clone(), *offset, path));
                    }
                }
                self.cached(group, scene, |scene| {
                    stage = "paint";
                    let path = unite::silhouette(scene)?;
                    let b = path.bounding_box();
                    bounds = Some(b);
                    stage = if super::geometry::excess(scene.page, scene.width, b).is_empty() {
                        "geometry"
                    } else {
                        "bounds"
                    };
                    measured(scene, unite::emit(scene, &path))
                })
            });
            panels.push(TrialPanel {
                group: group.to_owned(),
                line,
                parts,
                shared,
                ends,
                truncated,
                stage,
                bounds,
                width,
                page,
            });
            Ok(())
        })?;
        Ok(panels)
    }
}
