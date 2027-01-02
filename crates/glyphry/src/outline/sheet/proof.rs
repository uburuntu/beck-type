//! Review the actual font and identify master parts behind each drawing.
use super::{Check, FILE, prepare};
pub use crate::outline::proof::Specimen;
use crate::{
    digest, label,
    outline::{
        composition,
        proof::{Snapshot, html},
    },
};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::json;
use std::{collections::BTreeMap, path::Path};

pub(in crate::outline) fn browser(data: &serde_json::Value) -> String {
    html(include_str!("page.html"), data)
}

/// Make a private, offline type tester for an outline project. If a patch
/// is given, also show the previous font and the effect on each drawing.
/// Samples are embedded only in the HTML.
pub fn review(dir: &Path, patch: Option<&[u8]>, samples: Option<&[u8]>) -> Check<Specimen> {
    let supplied = samples.is_some();
    let samples = samples
        .map(label::sample_texts)
        .transpose()?
        .unwrap_or_default();
    let mut cache = prepare::PageCache::default();
    let proof = Snapshot::load(dir, patch, &mut cache)?;
    let groups = groups(&proof, &mut cache)?;
    let master = proof.source.design.sheet.as_ref();
    let original = proof.original()?;
    let forms = composition::proof_forms(
        &proof.font,
        proof.glyphs.keys().copied(),
        &proof.source.design.attachments,
    )?;
    let previous_forms = match (&proof.previous, &original) {
        (Some(drawings), Some(bytes)) => composition::proof_forms(
            bytes,
            drawings.keys().copied(),
            &proof.original_design()?.attachments,
        )?,
        _ => composition::Forms::new(),
    };
    let mut report = json!({
        "family":proof.family(), "sha256":digest(&proof.font),
        "original_sha256":original.as_deref().map(digest),
        "sheet_sha256":master.map(|s| &s.sha256), "groups":groups, "forms":forms
    });
    if supplied {
        report["samples"] =
            super::samples::check(&proof.font, proof.glyphs.keys().copied(), &forms, &samples)?;
        if let (Some(font), Some(art)) = (&original, &proof.previous) {
            report["previous_samples"] =
                super::samples::check(font, art.keys().copied(), &previous_forms, &samples)?;
        }
    }
    proof.confirm(dir)?;
    let data = json!({
        "family":proof.family(), "font": STANDARD.encode(&proof.font),
        "original":original.as_ref().map(|font| STANDARD.encode(font)),
        "forms":forms,"previousForms":previous_forms,
        "coverage":proof.glyphs.keys().collect::<String>(),
        "previousCoverage":proof.previous.as_ref().map(|o| o.keys().collect::<String>()),
        "groups":report["groups"], "notice":proof.notice.trim(), "samples":samples
    });
    Ok(Specimen {
        report,
        html: browser(&data),
    })
}

type Panels<'a> = BTreeMap<char, (&'a String, &'a prepare::Panel)>;

pub(super) fn prepare_master(
    art: &super::Source,
    cache: &mut prepare::PageCache,
) -> Check<BTreeMap<String, prepare::Panel>> {
    match &art.design.sheet {
        Some(spec) => cache.sheet(art.design.page, &art.files[FILE], spec.cutout.as_deref()),
        None => Ok(BTreeMap::new()),
    }
}

pub(super) fn panels(prepared: &BTreeMap<String, prepare::Panel>) -> Panels<'_> {
    let mut result = BTreeMap::new();
    for (group, panel) in prepared {
        for c in group.chars() {
            result.insert(c, (group, panel));
        }
    }
    result
}

pub(super) fn independent(
    art: &super::Source,
    group: &str,
    file: &str,
    panels: &Panels<'_>,
) -> bool {
    panels
        .get(&group.chars().next().unwrap())
        .is_some_and(|(key, p)| group != *key || art.files[file] != p.page.svg)
}

/// Identify independent artwork by exact source bytes, even when a hand
/// edit happens to produce the same contours or metrics as the master.
pub(crate) fn groups(
    proof: &Snapshot,
    cache: &mut prepare::PageCache,
) -> Check<Vec<serde_json::Value>> {
    let art = &proof.source;
    let prepared = prepare_master(art, cache)?;
    let panels = panels(&prepared);
    let mut groups = vec![];
    for (group, file) in &art.design.drawings.0 {
        let c = group.chars().next().unwrap();
        let panel = panels.get(&c);
        let separate = independent(art, group, file, &panels);
        let tile = &proof.glyphs[&c];
        let before = proof.previous.as_ref().and_then(|glyphs| glyphs.get(&c));
        let extra: String = group
            .chars()
            .filter(|ch| {
                proof
                    .previous
                    .as_ref()
                    .is_some_and(|old| !old.contains_key(ch))
            })
            .collect();
        let change = if proof.detached.contains(&c) {
            "detached"
        } else if proof.edited.contains(&c) && before.is_none() {
            "added"
        } else if before.is_some_and(|old| old.contours != tile.contours) {
            "redrawn"
        } else if !extra.is_empty() {
            "extended"
        } else if separate {
            "independent"
        } else {
            "kept"
        };
        let parts = panel.map_or(&[][..], |(_, p)| p.parts.as_slice());
        let icon = art.design.icon_names.get(&c);
        let origin = if separate {
            "independent"
        } else if panel.is_some() {
            "sheet"
        } else if icon.is_some() {
            "icon"
        } else {
            "drawing"
        };
        let mut row = json!({
            "origin":origin,
            "group":group, "file":file, "source_sha256":digest(art.files[file].as_bytes()),
            "change":change, "advance":tile.width, "left":tile.left, "parts":parts,
            "independent":separate
        });
        if let Some(name) = icon {
            row["name"] = json!(name);
            row["label"] = json!(art.design.icons.as_ref().unwrap().0[name].label);
        }
        if before.is_some() && !extra.is_empty() {
            row["extra"] = json!(extra);
        }
        if let Some(old) = before {
            row["before"] = json!({"advance":old.width, "left":old.left});
        }
        groups.push(row);
    }
    Ok(groups)
}
