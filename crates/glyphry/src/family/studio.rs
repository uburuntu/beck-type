//! Give the offline editor a checked candidate and the source it replaces.
//! Opening an edit must not require Python or write any font or project files.
use super::{Proposal, edit, source};
use crate::{Project, digest, parse, read, studio::tiles};
use serde_json::{Value, json};
use std::path::Path;

pub(crate) fn snapshot(
    dir: &Path,
    project: &Project,
    patch: Option<&[u8]>,
    recipe: Option<&[u8]>,
) -> Result<Value, String> {
    let (before, next, proposal) = if let Some(data) = patch {
        let proposal: Proposal = parse(data, "family proposal")?;
        let before = edit::unchanged(dir, project, &proposal)?;
        let (next, _) = edit::replace(&before, &proposal)?;
        (before, next, Some(proposal))
    } else {
        let before = read(dir, "family.json")?;
        (before.clone(), before, None)
    };
    let original = source::load(&before)?;
    let mut cuts = Vec::new();
    for (style, current) in source::load(&next)? {
        let cut = &original[&style];
        let edits = proposal.as_ref().and_then(|p| p.styles.get(&style));
        cuts.push(json!({
            "key": style,
            "label": style.label(),
            "tiles": tiles(&cut.document.art, &current.document.art)?,
            "proposed": edits.map(Vec::as_slice).unwrap_or_default(),
            "explicit": cut.explicit,
            "spacing": current.explicit,
            "match": cut.match_advances
        }));
    }
    let project_bytes = read(dir, "project.json")?;
    if parse::<Project>(&project_bytes, "project.json")? != *project
        || read(dir, "family.json")? != before
        || proposal
            .as_ref()
            .is_some_and(|p| digest(&project_bytes) != p.project_sha256)
    {
        return Err("conflict: family changed while preparing Studio".into());
    }
    let mut state = json!({
        "family":project.family,
        "cuts": cuts,
        "patch": {
            "family":project.family,
            "project_sha256": digest(&project_bytes),
            "before_sha256": digest(&before)
        },
        "tabular":project.tabular,
        "reviewing":proposal.is_some()
    });
    let rules = if let Some(recipe) = recipe {
        let rules = super::derive::read_rules(recipe)?;
        rules.check(&original, true)?;
        Some(rules)
    } else {
        proposal.and_then(|proposal| proposal.derivation)
    };
    if let Some(rules) = rules {
        state["patch"]["derivation"] = json!(rules);
    }
    Ok(state)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        family::{self, Style},
        init, studio,
    };
    use std::fs;

    fn inspect(html: &str) -> Value {
        let raw = html
            .split_once("id=\"project\" type=\"application/json\">")
            .unwrap()
            .1
            .split_once("</script>")
            .unwrap()
            .0;
        assert!(!raw.contains('<'));
        serde_json::from_str(raw).unwrap()
    }

    #[test]
    fn review_checked_drawings_and_spacing_in_each_style_without_exporting() {
        let temp = tempfile::tempdir().unwrap();
        let dir = temp.path().join("gallery");
        family::init(&dir, "Gallery", &[Style::Regular, Style::Italic]).unwrap();
        let original = read(&dir, "family.json").unwrap();
        let clean = inspect(&studio::page(&dir).unwrap());
        assert_eq!(clean["reviewing"], false);
        assert_eq!(clean["patch"]["before_sha256"], digest(&original));
        let changes = json!({
            "Regular":{"art":{"<":vec![".#.";16],"‹":"<"},"spacing":{"<":[4,-1]}},
            "Italic":{"<":vec!["..#";16],"‹":"<"}
        });
        let patch =
            serde_json::to_vec(&family::propose(&dir, changes.to_string().as_bytes()).unwrap())
                .unwrap();
        let page = inspect(&studio::review(&dir, &patch).unwrap());
        assert_eq!(page["patch"], clean["patch"]);
        assert_eq!(page["reviewing"], true);
        for (i, label) in ["Regular", "Italic"].into_iter().enumerate() {
            let cut = &page["cuts"][i];
            assert_eq!(cut["key"], label);
            assert_eq!(cut["tiles"]["<"]["linked"], "‹");
            assert_eq!(cut["proposed"].as_array().unwrap().len(), 2);
            assert_eq!(cut["explicit"], json!({}));
        }
        assert_eq!(page["cuts"][0]["spacing"]["<"], json!([4, -1]));
        assert_eq!(read(&dir, "family.json").unwrap(), original);
        assert!(!dir.join("dist").exists());
        fs::write(dir.join("family.json"), [original, b" ".to_vec()].concat()).unwrap();
        assert!(
            studio::review(&dir, &patch)
                .unwrap_err()
                .contains("conflict")
        );
    }

    #[test]
    fn a_grid_page_cannot_open_a_family_proposal() {
        let temp = tempfile::tempdir().unwrap();
        let dir = temp.path().join("grid");
        init(&dir, "Grid").unwrap();
        let other = temp.path().join("family");
        family::init(&other, "Grid", &[Style::Regular, Style::Bold]).unwrap();
        let changes = read(&other, "changes.json").unwrap();
        let original = family::propose(&other, &changes).unwrap();
        assert!(studio::review(&dir, &serde_json::to_vec(&original).unwrap()).is_err());
    }
}
