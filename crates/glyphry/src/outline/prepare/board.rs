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
    sheet::each(page, svg, cutout.or(inherited), |chars, scene, parts| {
        let mut layers = Vec::new();
        let mut bounds: Option<Rect> = None;
        for layer in scene.layers {
            let (path, even_odd) = unite::painted(&layer)?;
            elements += path.elements().len();
            if elements > 250000 {
                return Err("use fewer than 250,000 segments per contact sheet".into());
            }
            if !layer.cutter {
                let ink = path.bounding_box();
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
    let report = json!({"family":project.family,"top":top,"bottom":bottom,"baseline":page.baseline,"cap":design.cap_height,"space":design.space,"suggested_page":recommended,"panels":report,"sheet_sha256":digest(svg.as_bytes())});
    let mut data = report.clone();
    data["notice"] = json!(notice.trim());
    data["panels"] = Value::Array(panels);
    Ok(Board {
        report,
        html: proof::html(include_str!("board.html"), &data),
    })
}
