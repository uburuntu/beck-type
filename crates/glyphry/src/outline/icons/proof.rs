//! A machine-readable key and an optional private offline specimen. Both
//! describe the font built from this exact snapshot or candidate patch.
use super::Check;
pub use crate::outline::proof::Specimen;
use crate::{
    digest,
    outline::proof::{Snapshot, html},
};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::json;
use std::{collections::BTreeMap, path::Path};

/// Review accepted icons or the result of a proposal without installing it.
pub fn review(dir: &Path, patch: Option<&[u8]>) -> Check<Specimen> {
    let proof = Snapshot::load(dir, patch, &mut Default::default())?;
    let art = &proof.source;
    if art
        .design
        .icons
        .as_ref()
        .is_none_or(|names| names.0.is_empty())
    {
        return Err("no named icons. Start with glyphry propose DIR --icons LIST.json".into());
    }
    let mut icons = BTreeMap::new();
    let mut map = BTreeMap::new();
    let mut compare = false;
    for (name, info) in art.design.definitions() {
        let c = info.character()?;
        let file = &art.design.drawings.0[&c.to_string()];
        let tile = &proof.glyphs[&c];
        let mut item = json!({
            "name": name, "code": info.code, "label": info.label, "file": file,
            "source_sha256": digest(art.files[file].as_bytes()), "cutout": info.cutout,
            "advance": tile.width, "left": tile.left,
        });
        if proof.edited.contains(&c) {
            if let Some(old) = proof.previous.as_ref().and_then(|drawing| drawing.get(&c)) {
                item["before"] = json!({"advance":old.width,"left":old.left});
                item["change"] = json!(if old.contours == tile.contours {
                    "source"
                } else {
                    compare = true;
                    "redrawn"
                });
            } else {
                item["change"] = json!("added");
            }
        }
        icons.insert(c, item);
        map.insert(name, c);
    }
    let original = if compare { proof.original()? } else { None };
    proof.confirm(dir)?;
    let report = json!({"family":proof.family(),"sha256":digest(&proof.font),"icons":icons.into_values().collect::<Vec<_>>(),"map":map});
    let data = json!({
        "family": proof.family(), "font": STANDARD.encode(&proof.font),
        "original": original.as_ref().map(|bytes| STANDARD.encode(bytes)),
        "icons": report["icons"], "notice": proof.notice.trim(),
    });
    Ok(Specimen {
        report,
        html: html(include_str!("page.html"), &data),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn keep_labels_and_notices_in_json() {
        let source = json!({"notice":"</script><b>ink & paper</b>","label":"✓ @@DATA@@"});
        let result = html(include_str!("page.html"), &source);
        assert!(!result.contains("<b>ink"));
        let start = result
            .split_once("id=\"data\"")
            .unwrap()
            .1
            .split_once('>')
            .unwrap()
            .1;
        let raw = start.split_once("</script>").unwrap().0;
        assert_eq!(
            serde_json::from_str::<serde_json::Value>(raw).unwrap(),
            source
        );
    }
}
