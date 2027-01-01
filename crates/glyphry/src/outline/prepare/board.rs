//! Quick contact sheet for work in progress. Measure the painted artwork
//! before combining it, so an outlier is visible even on a short page.
use super::{Check, sheet, unite};
use crate::{
    digest,
    outline::{Source, proof},
    project, read,
};
use kurbo::{Rect, Shape};
use serde_json::{Value, json};
use std::path::Path;

/// Raw artwork with shared parts resolved, before joining paths or
/// building any font. `report` omits the paths, notice and raw artwork.
pub struct Board {
    pub report: Value,
    pub html: String,
    source: String,
    cell: Rect,
}

/// Inspect a new master, or the accepted master if `svg` is absent.
/// The accepted cutout color is inherited. Bounds include all positive
/// ink, so cuts near the edge can produce conservative warnings.
pub fn board(dir: &Path, svg: Option<&str>, cutout: Option<&str>) -> Check<Board> {
    let project = project(dir)?;
    let source = Source::load(dir, &project)?;
    let design = &source.design;
    let page = design.page;
    let original = design.sheet.as_ref();
    let exceptions = crate::outline::sheet::exceptions(&source)?;
    let svg = svg
        .or_else(|| original.map(|_| source.files[crate::outline::sheet::FILE].as_str()))
        .ok_or("supply a new sheet or apply one first")?;
    let inherited = original.and_then(|s| s.cutout.as_deref());
    let top = i32::from(page.top);
    let bottom = top + i32::from(page.height);
    let mut panels = Vec::new();
    let mut report = Vec::new();
    let mut limits: Option<Rect> = None;
    let mut elements = 0;
    let mut cell = Rect::new(0., f64::from(top), 0., f64::from(bottom));
    sheet::each(page, svg, cutout.or(inherited), |chars, scene, parts| {
        cell.x1 = cell.x1.max(f64::from(scene.width));
        let mut layers = Vec::new();
        let mut bounds: Option<Rect> = None;
        for layer in scene.layers {
            let (path, even_odd) = unite::painted(&layer)?;
            elements += path.elements().len();
            if elements > 250000 {
                return Err("use fewer than 250,000 segments per contact sheet".into());
            }
            let ink = path.bounding_box();
            cell = cell.union(ink);
            if !layer.cutter {
                bounds = Some(bounds.map_or(ink, |b| b.union(ink)));
            }
            layers.push(json!({"d":path.to_svg(),"ink":!layer.cutter,"evenOdd":even_odd}));
        }
        let excess = bounds
            .map(|ink| super::geometry::excess(page, scene.width, ink))
            .unwrap_or_default();
        let outside: Vec<_> = excess.iter().map(|(side, _)| *side).collect();
        let overflow: std::collections::BTreeMap<_, _> = excess.into_iter().collect();
        let rect = bounds.map(|b| {
            limits = Some(limits.map_or(b, |r| r.union(b)));
            [b.x0, b.y0, b.x1, b.y1]
        });
        let mut panel = json!({"group":chars,"advance":scene.width,"parts":parts,"bounds":rect,"outside":outside,"excess":overflow});
        report.push(panel.clone());
        panel["layers"] = Value::Array(layers);
        panels.push(panel);
        Ok(())
    })?;
    let notice = String::from_utf8(read(dir, project.notice_name())?)
        .map_err(|_| "expected UTF-8 rights notice")?;
    if digest(notice.as_bytes()) != project.notice_sha256 {
        return Err("conflict: the font notice changed".into());
    }
    source.confirm(dir, &project)?;
    let recommended = limits.map(|b| {
        [
            top.min((b.y0 + 1e-6).floor() as i32),
            bottom.max((b.y1 - 1e-6).ceil() as i32),
        ]
    });
    let report = json!({"independent":exceptions.independent,"outside_sheet":exceptions.outside_sheet,"family":project.family,"top":top,"bottom":bottom,"baseline":page.baseline,"cap":design.cap_height,"space":design.space,"suggested_page":recommended,"panels":report,"sheet_sha256":digest(svg.as_bytes())});
    let mut data = report.clone();
    data["notice"] = json!(notice.trim());
    data["panels"] = Value::Array(panels);
    Ok(Board {
        source: svg.to_owned(),
        cell: cell.expand(),
        report,
        html: proof::html(include_str!("board.html"), &data),
    })
}

impl Board {
    /// Lay out the original master for opening in a vector editor. Only the
    /// viewport and glyph group translations change. Retain comments, defs,
    /// source units, stroke attributes, shared mappings and local transforms.
    /// Existing guide layers cannot safely be moved with their panels.
    pub fn arrange(&self, columns: usize) -> Check<String> {
        if !(1..=32).contains(&columns) {
            return Err("choose between 1 and 32 columns".into());
        }
        let source = &self.source;
        let doc = roxmltree::Document::parse(source).map_err(|_| "invalid master")?;
        let root = doc.root_element();
        if root.children().any(|n| {
            n.has_tag_name((super::NS, "g"))
                && n.attribute("id") == Some("board")
                && !n.has_attribute("data-chars")
                && !n.has_attribute("data-char")
        }) {
            return Err(
                "remove the board guides in a copy first, or keep the existing layout".into(),
            );
        }
        let unit = root
            .attribute("data-em")
            .unwrap_or("1000")
            .parse::<f64>()
            .map_err(|_| "invalid data-em")?
            / 1000.;
        let groups = sheet::layers(root)?;
        let columns = columns.min(groups.len());
        let cell = self.cell.inflate(60., 60.);
        let width = cell.width() * columns as f64;
        let height = cell.height() * groups.len().div_ceil(columns) as f64;
        let mut edits = Vec::new();
        let mut set = |node: roxmltree::Node, name: &str, value: String| -> Check<()> {
            if let Some(attribute) = node.attribute_node(name) {
                edits.push((attribute.range_value(), value));
            } else {
                // Insert before the closing angle bracket. Attributes may
                // themselves contain '>', and tags may have an XML prefix.
                let at = node.first_child().ok_or("empty group")?.range().start - 1;
                if source.as_bytes().get(at) != Some(&b'>') {
                    return Err("cannot locate the end of the opening tag".into());
                }
                edits.push((at..at, format!(r#" {name}="{value}""#)));
            }
            Ok(())
        };
        // A one-pixel move in the drawing program is exactly eight
        // font units in either direction, even on fractional viewports.
        set(root, "width", (width / 8.).to_string())?;
        set(root, "height", (height / 8.).to_string())?;
        set(
            root,
            "viewBox",
            format!("0 0 {} {}", width * unit, height * unit),
        )?;
        for (index, (group, _)) in groups.iter().enumerate() {
            let x = ((index % columns) as f64 * cell.width() - cell.x0) * unit;
            let y = ((index / columns) as f64 * cell.height() - cell.y0) * unit;
            set(*group, "transform", format!("translate({x} {y})"))?;
        }
        edits.sort_by_key(|(span, _)| span.start);
        let mut output = String::with_capacity(source.len());
        let mut cursor = 0;
        for (span, value) in edits {
            output.push_str(&source[cursor..span.start]);
            output.push_str(&value);
            cursor = span.end;
        }
        output.push_str(&source[cursor..]);
        if output.len() > 256 * 1024 {
            return Err("arranged sheet exceeds 256 KiB, simplify the master first".into());
        }
        Ok(output)
    }
}
