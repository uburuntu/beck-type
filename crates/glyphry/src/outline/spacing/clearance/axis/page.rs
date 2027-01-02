use super::{Check, Cut, Report};
use std::collections::BTreeMap;
use ttf_parser::name_id;

pub(super) fn render(report: &Report, cuts: &[Cut<'_>]) -> Check<String> {
    let family = cuts[0]
        .face
        .names()
        .into_iter()
        .filter(|name| name.name_id == name_id::FAMILY)
        .find_map(|name| name.to_string())
        .unwrap_or_else(|| "Untitled".into());
    let mut paths = Vec::new();
    let mut bytes = 0;
    for (i, cut) in cuts.iter().enumerate() {
        let mut drawings = BTreeMap::new();
        for row in report.concerns.iter().chain(&report.controls) {
            for id in row.readings[i].glyphs {
                if let std::collections::btree_map::Entry::Vacant(slot) = drawings.entry(id) {
                    let path = cut.ink[&id]
                        .paths
                        .iter()
                        .map(|p| p.to_svg())
                        .collect::<String>();
                    bytes += path.len();
                    if bytes > 16 * 1024 * 1024 {
                        return Err("reduce the minimum gap or omit the axis proof above 16 MiB of contours".into());
                    }
                    slot.insert(path);
                }
            }
        }
        paths.push(drawings);
    }
    let data =
        serde_json::to_string(&(family, report, paths)).map_err(|_| "cannot encode axis proof")?;
    if data.len() > 32 * 1024 * 1024 {
        return Err("reduce the minimum gap or omit the axis proof above 32 MiB".into());
    }
    Ok(include_str!("page.html")
        .replacen("/* GLYPHRY_SCRIPT */", include_str!("page.js"), 1)
        .replacen("{{DATA}}", &data.replace('<', "\\u003c"), 1))
}
