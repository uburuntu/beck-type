//! A small profile of Plain SVG. Reject any rendering behavior we do not
//! implement. Never discard transforms, live strokes, masks or extra artwork.
use super::{
    Page,
    geometry::{self, Drawing},
};
use roxmltree::Node;
use std::collections::BTreeMap;

const SVG: &str = "http://www.w3.org/2000/svg";

fn allowed(node: Node<'_, '_>, names: &[&str]) -> Result<(), String> {
    for attr in node.attributes() {
        if attr.namespace().is_some() || !names.contains(&attr.name()) {
            return Err(format!(
                "unsupported {} attribute on <{}>. Use a solid path without transforms",
                attr.name(),
                node.tag_name().name()
            ));
        }
    }
    Ok(())
}

fn inert(n: Node<'_, '_>) -> bool {
    n.is_comment() || (n.is_text() && n.text().unwrap_or("").trim().is_empty())
}

// Inkscape writes presentation properties to style after a path operation.
// A single literal value for each supported property needs no CSS cascade.
fn fill_rule(node: Node<'_, '_>) -> Result<bool, String> {
    const NAMES: [&str; 4] = ["fill", "fill-rule", "stroke", "stroke-linejoin"];
    allowed(
        node,
        &[
            "id",
            "d",
            "style",
            "fill",
            "fill-rule",
            "stroke",
            "stroke-linejoin",
        ],
    )?;
    let mut entries = BTreeMap::new();
    for key in NAMES {
        if let Some(value) = node.attribute(key) {
            entries.insert(key, value);
        }
    }
    for item in node
        .attribute("style")
        .unwrap_or("")
        .split(';')
        .map(str::trim)
        .filter(|s| !s.is_empty())
    {
        let (key, value) = item
            .split_once(':')
            .ok_or("expected name:value in path style")?;
        let key = key.trim();
        if !NAMES.contains(&key) || entries.insert(key, value.trim()).is_some() {
            return Err(
                "unsupported or repeated style. Use a solid fill and convert strokes to paths"
                    .into(),
            );
        }
    }
    if entries.get("stroke").is_some_and(|s| *s != "none") {
        return Err("convert strokes to paths before importing".into());
    }
    let color = entries.get("fill").copied().unwrap_or("black");
    let opaque_hex = color
        .strip_prefix('#')
        .is_some_and(|s| matches!(s.len(), 3 | 6) && s.bytes().all(|b| b.is_ascii_hexdigit()));
    if !opaque_hex && !matches!(color, "black" | "white") {
        return Err("use an opaque #RGB or #RRGGBB fill for the outline".into());
    }
    match entries.get("fill-rule").copied().unwrap_or("nonzero") {
        "evenodd" => Ok(true),
        "nonzero" => Ok(false),
        _ => Err("expected nonzero or evenodd fill-rule".into()),
    }
}

fn length(root: Node<'_, '_>, key: &str) -> Result<u16, String> {
    let s = root
        .attribute(key)
        .ok_or_else(|| format!("missing SVG {key}"))?;
    let n = s
        .strip_suffix("px")
        .unwrap_or(s)
        .parse::<f64>()
        .map_err(|_| format!("expected {key} in pixels"))?;
    if !(1.0..=4000.0).contains(&n) || n.fract() != 0.0 {
        return Err(format!("expected whole {key} from 1 to 4000"));
    }
    Ok(n as u16)
}

pub(super) fn page_width(page: &Page, root: Node<'_, '_>) -> Result<u16, String> {
    let width = length(root, "width")?;
    let view = root
        .attribute("viewBox")
        .ok_or("missing SVG viewBox")?
        .replace(',', " ")
        .split_ascii_whitespace()
        .map(str::parse::<f64>)
        .collect::<Result<Vec<_>, _>>()
        .map_err(|_| "invalid SVG viewBox")?;
    if length(root, "height")? != page.height
        || view
            != [
                0.,
                f64::from(page.top),
                f64::from(width),
                f64::from(page.height),
            ]
    {
        return Err(format!(
            "use page height {} with viewBox=\"0 {} {} {}\". The width sets the advance",
            page.height, page.top, width, page.height
        ));
    }
    Ok(width)
}

pub(super) fn resize(page: &Page, svg: &str, width: u16) -> Result<String, String> {
    let doc = roxmltree::Document::parse(svg).map_err(|_| "invalid SVG page")?;
    let root = doc.root_element();
    let old = page_width(page, root)?;
    if old == width {
        return Ok(svg.to_owned());
    }
    let mut fields = [
        ("width", width.to_string()),
        ("viewBox", format!("0 {} {width} {}", page.top, page.height)),
    ]
    .map(|(key, value)| (root.attribute_node(key).unwrap().range_value(), value));
    fields.sort_unstable_by_key(|(range, _)| std::cmp::Reverse(range.start));
    let mut adjusted = svg.to_owned();
    for (range, value) in fields {
        adjusted.replace_range(range, &value);
    }
    parse(page, &adjusted)?;
    Ok(adjusted)
}

pub(crate) fn parse(page: &Page, svg: &str) -> Result<Drawing, String> {
    if svg.len() > 256 * 1024 {
        return Err("SVG exceeds 256 KiB per glyph".into());
    }
    let doc =
        roxmltree::Document::parse(svg).map_err(|e| format!("invalid SVG near {}", e.pos()))?;
    let root = doc.root_element();
    if !root.has_tag_name((SVG, "svg")) || doc.descendants().any(|n| n.is_pi()) {
        return Err("expected a Plain SVG document without processing instructions".into());
    }
    allowed(root, &["width", "height", "viewBox", "version", "id"])?;
    let width = page_width(page, root)?;
    let mut path = None;
    for child in root.children().filter(|n| !inert(*n)) {
        if (child.has_tag_name((SVG, "title")) && child.children().all(|n| n.is_text()))
            || (child.has_tag_name((SVG, "defs")) && child.children().all(inert))
        {
            allowed(child, &["id"])?;
        } else if child.has_tag_name((SVG, "path")) && child.children().all(inert) && path.is_none()
        {
            path = Some(child);
        } else {
            return Err("use one compound path. Ungroup, convert strokes, combine the paths and save a Plain SVG copy".into());
        }
    }
    let path = path.ok_or("missing path")?;
    geometry::parse(
        page,
        width,
        path.attribute("d").ok_or("missing SVG path data")?,
        fill_rule(path)?,
    )
}
