//! Prepare an offline drawing surface. The browser proposes grouped edits,
//! while apply rechecks the original document and builds the font.
use crate::{document::Document, grid, project, read};
use serde_json::json;
use std::{collections::BTreeMap, path::Path};

pub fn page(dir: &Path) -> Result<String, String> {
    let project = project(dir)?;
    if project.kind != "grid" {
        return Err("studio requires a grid project".into());
    }
    let art = Document::load(&read(dir, "art.json")?)?.art;
    let mut tiles = BTreeMap::new();
    for (&c, drawing) in &art {
        let rows = grid::resolve(&art, c)?;
        grid::validate(c, rows)?;
        let linked = art
            .iter()
            .filter_map(|(other, d)| (*d == grid::Drawing::Link(c)).then_some(other))
            .collect::<String>();
        tiles.insert(c, json!({"before":drawing,"resolved":rows,"linked":linked}));
    }
    // No script end tag can occur inside the data block.
    let data = json!({"family":project.family,"tiles":tiles})
        .to_string()
        .replace('<', "\\u003c");
    Ok(include_str!("studio.html")
        .replacen("GLYPHRY_SCRIPT", include_str!("studio.js"), 1)
        .replacen("GLYPHRY_DATA", &data, 1))
}
