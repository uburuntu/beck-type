//! A machine-readable key and an optional private offline specimen. Both
//! describe the font built from this exact snapshot or candidate patch.
use super::{Check, Design, Source, edit, project};
use crate::{digest, outline::compile_drawings, read};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::{Value, json};
use std::{collections::BTreeMap, path::Path};

/// Compiles from source. A TTF left over from an earlier build is ignored.
pub struct Specimen {
    pub report: Value,
    pub html: String,
}

/// Review accepted icons or the result of a proposal without installing it.
pub fn review(dir: &Path, patch: Option<&[u8]>) -> Check<Specimen> {
    let project = project(dir)?;
    let source = Source::load(dir, &project)?;
    let previous = if patch.is_some() && !source.design.drawings.0.is_empty() {
        Some(source.drawings()?)
    } else {
        None
    };
    let candidate;
    let (settings, art, plan) = if let Some(data) = patch {
        candidate = edit::Plan::new(dir, &project, source, &edit::items(data)?)?;
        (&candidate.project, &candidate.source, Some(&candidate))
    } else {
        (&project, &source, None)
    };
    if art
        .design
        .icons
        .as_ref()
        .is_none_or(|names| names.0.is_empty())
    {
        return Err("no named icons. Start with glyphry propose DIR --icons LIST.json".into());
    }
    let glyphs = art.drawings()?;
    let font = compile_drawings(settings, &art.design, &glyphs)?;
    if let Some(plan) = plan {
        plan.verify(&font)?;
    }
    let mut icons = BTreeMap::new();
    let mut map = BTreeMap::new();
    let mut compare = false;
    for (name, info) in art.design.definitions() {
        let c = info.character()?;
        let file = &art.design.drawings.0[&c.to_string()];
        let tile = &glyphs[&c];
        let mut item = json!({
            "name": name, "code": info.code, "label": info.label, "file": file,
            "source_sha256": digest(art.files[file].as_bytes()), "cutout": info.cutout,
            "advance": tile.width, "left": tile.left,
        });
        if plan.is_some_and(|p| p.edited.contains(&c)) {
            if let Some(old) = previous.as_ref().and_then(|drawing| drawing.get(&c)) {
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
    let notice = String::from_utf8(read(dir, settings.notice_name())?)
        .map_err(|_| "expected a UTF-8 notice")?;
    if digest(notice.as_bytes()) != settings.notice_sha256 {
        return Err("conflict: the icon font notice changed".into());
    }
    // The captured manifest still describes the originals. Compile those
    // drawings too when a reviewer has an actual silhouette to compare.
    let original = if let Some(old) = previous.filter(|_| compare) {
        let design = Design::load(&art.manifest, &project)?;
        Some(compile_drawings(&project, &design, &old)?)
    } else {
        None
    };
    art.confirm(dir, &project)?;
    let report = json!({"family":settings.family,"sha256":digest(&font),"icons":icons.into_values().collect::<Vec<_>>(),"map":map});
    let data = json!({
        "family": settings.family, "font": STANDARD.encode(font),
        "original": original.as_ref().map(|bytes| STANDARD.encode(bytes)),
        "icons": report["icons"], "notice": notice.trim(),
    });
    Ok(Specimen {
        report,
        html: html(&data),
    })
}

fn html(data: &Value) -> String {
    let payload = data
        .to_string()
        .replace('<', "\\u003c")
        .replace('>', "\\u003e")
        .replace('&', "\\u0026");
    include_str!("page.html").replacen("@@DATA@@", &payload, 1)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn keep_labels_and_notices_in_json() {
        let source = json!({"notice":"</script><b>ink & paper</b>","label":"✓ @@DATA@@"});
        let result = html(&source);
        assert!(!result.contains("<b>ink"));
        let start = result
            .split_once("id=\"data\"")
            .unwrap()
            .1
            .split_once('>')
            .unwrap()
            .1;
        let raw = start.split_once("</script>").unwrap().0;
        assert_eq!(serde_json::from_str::<Value>(raw).unwrap(), source);
    }
}
