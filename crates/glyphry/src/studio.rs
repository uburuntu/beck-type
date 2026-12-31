//! Prepare an offline drawing surface. The browser proposes grouped edits,
//! while apply rechecks the original document and builds the font.
use crate::{digest, document::Document, grid, project, read, revision};
use serde_json::{Value, json};
use std::{collections::BTreeMap, path::Path};

/// Draw against a snapshot of the current project.
pub fn page(dir: &Path) -> Result<String, String> {
    snapshot(dir, None, None)
}

/// Open an existing proposal for review and further drawing, without
/// applying it. Recheck the original targets, advances and affected links.
pub fn review(dir: &Path, patch: &[u8]) -> Result<String, String> {
    snapshot(dir, Some(patch), None)
}

/// Draw in an accepted family with explicit relationships between styles.
/// Each tracked tile must already agree with its donor and rule.
pub fn with_rules(dir: &Path, recipe: &[u8]) -> Result<String, String> {
    snapshot(dir, None, Some(recipe))
}

fn snapshot(dir: &Path, patch: Option<&[u8]>, recipe: Option<&[u8]>) -> Result<String, String> {
    let project = project(dir)?;
    if project.kind == "family" {
        return crate::family::studio_snapshot(dir, &project, patch, recipe).map(page_html);
    }
    if recipe.is_some() {
        return Err("style rules need a family project".into());
    }
    if project.kind != "grid" {
        return Err("studio requires a grid or family project".into());
    }
    let source = read(dir, "art.json")?;
    let original = Document::load(&source)?.art;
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
    Ok(page_html(json!({
        "family": project.family,
        "tiles": tiles(&original, &active)?,
        "proposed": proposed,
        "composition": composition,
        "source_sha256": digest(&source),
        "project_sha256": digest(&read(dir, "project.json")?),
    })))
}

pub(crate) fn tiles(original: &grid::Art, active: &grid::Art) -> Result<Value, String> {
    let mut links = BTreeMap::<char, String>::new();
    for (&c, entry) in active {
        if let grid::Drawing::Link(parent) = entry {
            links.entry(*parent).or_default().push(c);
        }
    }
    let mut tiles = BTreeMap::new();
    for &c in active.keys() {
        let before = original.get(&c);
        let resolved = if before.is_some() {
            let rows = grid::resolve(original, c)?;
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
    Ok(json!(tiles))
}

fn page_html(mut project: Value) -> String {
    // Tie a resumable draft to the checked editor input, including any
    // initial proposal. Browser samples and history are never part of a patch.
    project["snapshot"] = json!(digest(&serde_json::to_vec(&project).unwrap()));
    // Keep user data out of executable script, including script end tags.
    let data = project.to_string().replace('<', "\\u003c");
    let script = concat!(
        include_str!("studio/cut.js"),
        "\n",
        include_str!("studio.js"),
        "\n",
        include_str!("studio/family.js"),
        "\n",
        include_str!("studio/draft.js"),
        "\n",
        include_str!("studio/review.js")
    );
    include_str!("studio.html")
        .replacen("GLYPHRY_SCRIPT", script, 1)
        .replacen("GLYPHRY_DATA", &data, 1)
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
