//! Confirm one source snapshot for all edits before preparing the font.
use super::{Source, compile, measure, spacing};
use crate::{
    Project, parse, project,
    revision::{Preview, Replacement},
};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

/// Replace one source file, naming every character that uses it. A proposal
/// pins the project settings, manifest and all mapped originals.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Proposal {
    pub family: String,
    pub source_sha256: String,
    pub group: String,
    pub svg: String,
}

impl Source {
    fn target(&self, group: &str, svg: &str) -> Result<String, String> {
        let groups = &self.design.drawings.0;
        let Some(name) = groups.get(group) else {
            if let Some(shared) = groups.keys().find(|k| group.chars().any(|c| k.contains(c))) {
                let codes = shared
                    .chars()
                    .map(|c| format!("U+{:04X}", c as u32))
                    .collect::<Vec<_>>()
                    .join(", ");
                return Err(format!(
                    "name the whole group {shared} ({codes}) exactly as in outline.json"
                ));
            }
            return Err("choose an existing drawing from outline.json".into());
        };
        let before = &self.files[name];
        if measure(self.design.page, before)?.0 != measure(self.design.page, svg)?.0 {
            return Err(format!(
                "edit would change the advance of {group}. Keep the original page width"
            ));
        }
        if before == svg {
            return Err("the proposed SVG matches the existing drawing".into());
        }
        Ok(name.clone())
    }
}

/// Check the replacement and capture the source state without writing a file.
pub fn propose(dir: &Path, group: &str, bytes: &[u8]) -> Result<Proposal, String> {
    Ok(propose_many(dir, &[(group, bytes)])?.remove(0))
}

/// Capture several named SVG changes against the same project snapshot.
/// Serialize the returned array for [crate::revision::preview] or [crate::apply].
pub fn propose_many(
    dir: &Path,
    changes: &[(&str, impl AsRef<[u8]>)],
) -> Result<Vec<Proposal>, String> {
    if changes.is_empty() {
        return Err("expected at least one SVG edit".into());
    }
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let mut seen = BTreeSet::new();
    changes
        .iter()
        .map(|(group, bytes)| {
            if !seen.insert(group) {
                return Err("duplicate SVG edit".into());
            }
            let svg = std::str::from_utf8(bytes.as_ref()).map_err(|_| "expected UTF-8 SVG data")?;
            source.target(group, svg)?;
            Ok(Proposal {
                family: p.family.clone(),
                source_sha256: source.fingerprint.clone(),
                group: group.to_string(),
                svg: svg.into(),
            })
        })
        .collect()
}

struct Pending {
    source: Source,
    originals: BTreeMap<String, String>,
    preview: Preview,
}

fn prepare(dir: &Path, p: &Project, data: &[u8]) -> Result<Pending, String> {
    #[derive(Deserialize)]
    #[serde(untagged)]
    enum Input {
        Single(Proposal),
        List(Vec<Proposal>),
        Spacing(spacing::Proposal),
    }
    let mut source = Source::load(dir, p)?;
    let edits = match parse(data, "outline proposal")? {
        Input::Spacing(patch) => {
            let preview = spacing::prepare(&mut source, p, patch)?;
            source.confirm(dir, p)?;
            return Ok(Pending {
                source,
                originals: Default::default(),
                preview,
            });
        }
        Input::Single(edit) => vec![edit],
        Input::List(edits) => edits,
    };
    if edits.is_empty() {
        return Err("expected at least one SVG edit".into());
    }
    let mut originals = BTreeMap::new();
    let mut edited = BTreeSet::new();
    for patch in edits {
        if patch.family != p.family || patch.source_sha256 != source.fingerprint {
            return Err("conflict: outline inputs changed since proposal. Check your SVGs against the current project, then propose and preview again".into());
        }
        if !patch.group.chars().all(|c| edited.insert(c)) {
            return Err("duplicate SVG edit".into());
        }
        let name = source.target(&patch.group, &patch.svg)?;
        let old = std::mem::replace(source.files.get_mut(&name).unwrap(), patch.svg);
        originals.insert(name, old);
    }
    let font = compile(p, &source)?;
    source.confirm(dir, p)?;
    let artwork = if originals.len() == 1 {
        source.files[originals.keys().next().unwrap()]
            .as_bytes()
            .to_vec()
    } else {
        let files: BTreeMap<_, _> = originals
            .keys()
            .map(|name| (name, &source.files[name]))
            .collect();
        serde_json::to_vec(&files).unwrap()
    };
    let preview = Preview {
        font,
        source: artwork,
        file: format!("{}.ttf", p.family.replace(' ', "")),
        protected: source.count() - edited.len(),
        pairs: Default::default(),
        edited,
    };
    Ok(Pending {
        source,
        originals,
        preview,
    })
}

pub(crate) fn preview(dir: &Path, p: &Project, data: &[u8]) -> Result<Preview, String> {
    Ok(prepare(dir, p, data)?.preview)
}

pub(crate) fn apply_locked(
    dir: &Path,
    p: &Project,
    data: &[u8],
) -> Result<serde_json::Value, String> {
    let Pending {
        source,
        originals,
        preview,
    } = prepare(dir, p, data)?;
    if !preview.pairs.is_empty() {
        let manifest = Replacement {
            name: "outline.json",
            before: &source.manifest,
            after: &preview.source,
        };
        return crate::revision::install(dir, dir, &[manifest], &preview, || {
            source.confirm(dir, p)
        });
    }
    let changes: Vec<_> = originals
        .iter()
        .map(|(name, original)| Replacement {
            name,
            before: original.as_bytes(),
            after: source.files[name].as_bytes(),
        })
        .collect();
    crate::revision::install(dir, &dir.join("art"), &changes, &preview, || {
        source.confirm(dir, p)
    })
}
