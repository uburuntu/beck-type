//! Prepare an offline drawing surface. The browser proposes grouped edits,
//! while apply rechecks the original document and builds the font.
use crate::{document::Document, grid, project, read, revision};
use serde_json::json;
use std::{collections::BTreeMap, path::Path};

/// Draw against a snapshot of the current project.
pub fn page(dir: &Path) -> Result<String, String> {
    snapshot(dir, None)
}

/// Open an existing proposal for review and further drawing, without
/// applying it. Recheck the original targets, advances and affected links.
pub fn review(dir: &Path, patch: &[u8]) -> Result<String, String> {
    snapshot(dir, Some(patch))
}

fn snapshot(dir: &Path, patch: Option<&[u8]>) -> Result<String, String> {
    let project = project(dir)?;
    if project.kind != "grid" {
        return Err("studio requires a grid project".into());
    }
    let original = Document::load(&read(dir, "art.json")?)?.art;
    let revision::Checked {
        art: active,
        edits: proposed,
        composition,
    } = match patch {
        Some(bytes) => revision::checked(&original, bytes)?,
        None => revision::Checked {
            art: original.clone(),
            edits: vec![],
            composition: None,
        },
    };
    let mut links = BTreeMap::<char, String>::new();
    for (&c, entry) in &active {
        if let grid::Drawing::Link(parent) = entry {
            links.entry(*parent).or_default().push(c);
        }
    }
    let mut tiles = BTreeMap::new();
    for &c in active.keys() {
        let before = original.get(&c);
        let resolved = if before.is_some() {
            let rows = grid::resolve(&original, c)?;
            grid::validate(c, rows)?;
            Some(rows)
        } else {
            None
        };
        tiles.insert(
            c,
            json!({"before":before,"resolved":resolved,"linked":links.get(&c)}),
        );
    }
    // Keep user data out of executable script, including script end tags.
    let data = json!({"family":project.family,"tiles":tiles,"proposed":proposed, "composition":composition})
        .to_string()
        .replace('<', "\\u003c");
    Ok(include_str!("studio.html")
        .replacen("GLYPHRY_SCRIPT", include_str!("studio.js"), 1)
        .replacen("GLYPHRY_DATA", &data, 1))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::init;
    use std::fs;

    #[test]
    fn preloaded_changes_are_checked_without_a_compiler() {
        let root = tempfile::tempdir().unwrap();
        let dir = root.path().join("work");
        init(&dir, "Review").unwrap();
        let source = dir.join("art.json");
        let saved = fs::read(&source).unwrap();
        let changes = json!({"<": vec![".#."; 16], "🪙":"<"});
        let set = revision::propose(&dir, changes.to_string().as_bytes()).unwrap();
        let patch = serde_json::to_vec(&set).unwrap();
        let markup = review(&dir, &patch).unwrap();
        let data = markup
            .split("application/json\">")
            .nth(1)
            .unwrap()
            .split("</script>")
            .next()
            .unwrap();
        assert!(!data.contains('<'));
        let doc: serde_json::Value = serde_json::from_str(data).unwrap();
        assert_eq!(doc["proposed"].as_array().unwrap().len(), 2);
        assert_eq!(doc["tiles"]["<"]["linked"], "🪙");
        assert_eq!(fs::read(&source).unwrap(), saved);
        fs::write(&source, changes.to_string()).unwrap();
        assert!(review(&dir, &patch).unwrap_err().contains("conflict"));
    }
}
