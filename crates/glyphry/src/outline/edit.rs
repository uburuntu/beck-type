//! Confirm one source snapshot for all edits before preparing the font.
mod detach;
use super::{Source, compile, manifest, measure, source::Design, spacing};
use crate::{
    Project, parse, project,
    revision::{Preview, Replacement},
};
pub use detach::{Detached, Page, redraw};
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
            let candidates: Vec<_> = groups
                .keys()
                .filter(|key| group.chars().any(|c| key.contains(c)))
                .map(|shared| {
                    let codes = shared
                        .chars()
                        .map(|c| format!("U+{:04X}", c as u32))
                        .collect::<Vec<_>>()
                        .join(", ");
                    format!("{shared} ({codes})")
                })
                .collect();
            return Err(match candidates.as_slice() {
                [] => "choose an existing drawing from outline.json".into(),
                [shared] if group.chars().count() == 1 => format!(
                    "name the whole group {shared} exactly as in outline.json, or use --detach CHAR NEW.svg to change one member"
                ),
                _ => format!(
                    "no exact match for that group. Use redraw to check each character. Current mappings: {}",
                    candidates.join(", ")
                ),
            });
        };
        self.check_width(name, svg, group)?;
        if self.files[name] == svg {
            return Err("the proposed SVG matches the existing drawing".into());
        }
        Ok(name.clone())
    }
    fn check_width(&self, name: &str, svg: &str, group: &str) -> Result<(), String> {
        if measure(self.design.page, &self.files[name])?.0 != measure(self.design.page, svg)?.0 {
            return Err(format!(
                "edit would change the advance of {group}. Keep the original page width"
            ));
        }
        Ok(())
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

/// Capture these edits together to keep one approved project snapshot.
pub enum Request<'a> {
    Redraw(&'a str, &'a [u8]),
    Detach(char, &'a [u8]),
}

/// A flat list also lets a caller combine independently saved proposals.
/// Every item must reference the same snapshot.
#[derive(Serialize, Deserialize)]
#[serde(untagged)]
pub enum Item {
    Drawing(Proposal),
    Detach(Detached),
    Spacing(spacing::Proposal),
}

/// Prepare a batch of whole drawings, independent members and optional
/// absolute kerning values. Serialize a single item or the complete array.
pub fn propose_set(
    dir: &Path,
    requests: &[Request<'_>],
    kerning: Option<&[u8]>,
) -> Result<Vec<Item>, String> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let mut items = Vec::new();
    for request in requests {
        let bytes = match request {
            Request::Redraw(_, b) | Request::Detach(_, b) => b,
        };
        let svg = std::str::from_utf8(bytes).map_err(|_| "expected UTF-8 SVG data")?;
        items.push(match request {
            Request::Redraw(group, _) => Item::Drawing(Proposal {
                family: p.family.clone(),
                source_sha256: source.fingerprint.clone(),
                group: group.to_string(),
                svg: svg.into(),
            }),
            Request::Detach(c, _) => Item::Detach(Detached::new(dir, &p, &source, *c, svg)?),
        });
    }
    if let Some(data) = kerning {
        items.push(Item::Spacing(spacing::capture(&source, data)?));
    }
    let plan = Plan::new(dir, &p, source, &items)?;
    plan.source.drawings()?;
    plan.source.confirm(dir, &p)?;
    Ok(items)
}

pub(super) fn items(data: &[u8]) -> Result<Vec<Item>, String> {
    #[derive(Deserialize)]
    #[serde(untagged)]
    enum Input {
        Single(Item),
        List(Vec<Item>),
    }
    Ok(match parse(data, "outline proposal")? {
        Input::Single(item) => vec![item],
        Input::List(items) => items,
    })
}

pub(super) struct Plan {
    pub source: Source,
    originals: BTreeMap<String, Option<String>>,
    manifest: Option<Vec<u8>>,
    pub edited: BTreeSet<char>,
    pub pairs: BTreeMap<String, spacing::Change>,
}

impl Plan {
    pub(super) fn new(
        dir: &Path,
        p: &Project,
        mut source: Source,
        edits: &[Item],
    ) -> Result<Self, String> {
        if edits.is_empty() {
            return Err("expected at least one outline edit".into());
        }
        let mut originals = BTreeMap::new();
        let mut edited = BTreeSet::new();
        let mut groups = BTreeMap::<String, Vec<(String, String)>>::new();
        let mut spacing = None;
        for item in edits {
            match item {
                Item::Spacing(patch) => {
                    if spacing.replace(patch).is_some() {
                        return Err("combine all pair adjustments in one spacing proposal".into());
                    }
                }
                Item::Drawing(patch) => {
                    if patch.family != p.family || patch.source_sha256 != source.fingerprint {
                        return Err("conflict: outline inputs changed since proposal. Check your SVGs against the current project, then propose and preview again".into());
                    }
                    if !patch.group.chars().all(|c| edited.insert(c)) {
                        return Err("duplicate SVG edit".into());
                    }
                    let name = source.target(&patch.group, &patch.svg)?;
                    let old = source.files.insert(name.clone(), patch.svg.clone());
                    originals.insert(name, old);
                }
                Item::Detach(change) => {
                    if !edited.insert(change.detach) {
                        return Err("duplicate SVG edit".into());
                    }
                    change.check(dir, p, &source)?;
                    groups
                        .entry(change.from.clone())
                        .or_default()
                        .push((change.detach.to_string(), change.file.clone()));
                    source.files.insert(change.file.clone(), change.svg.clone());
                    originals.insert(change.file.clone(), None);
                }
            }
        }
        let mut manifest = spacing
            .map(|patch| spacing::revise(&mut source, p, patch))
            .transpose()?;
        if !groups.is_empty() {
            for (group, parts) in &mut groups {
                let remaining: String = group.chars().filter(|c| !edited.contains(c)).collect();
                if remaining.is_empty() {
                    return Err("leave at least one member on the original drawing".into());
                }
                let donor = source.design.drawings.0[group].clone();
                parts.sort_by_key(|(c, _)| group.find(c.as_str()));
                parts.insert(0, (remaining, donor));
            }
            let revised = manifest::split(manifest.as_ref().unwrap_or(&source.manifest), &groups)?;
            source.design = Design::load(&revised, p)?;
            manifest = Some(revised);
        }
        let pairs = spacing.map(|s| s.edits.clone()).unwrap_or_default();
        Ok(Self {
            source,
            originals,
            manifest,
            edited,
            pairs,
        })
    }

    fn artwork(&self) -> Vec<u8> {
        if let Some(manifest) = &self.manifest {
            if self.originals.is_empty() {
                return manifest.clone();
            }
            let mut entries: BTreeMap<_, _> = self
                .originals
                .keys()
                .map(|name| (format!("art/{name}"), self.source.files[name].as_str()))
                .collect();
            entries.insert(
                "outline.json".into(),
                std::str::from_utf8(manifest).unwrap(),
            );
            serde_json::to_vec(&entries).unwrap()
        } else if self.originals.len() == 1 {
            self.source.files[self.originals.keys().next().unwrap()]
                .as_bytes()
                .to_vec()
        } else {
            let files: BTreeMap<_, _> = self
                .originals
                .keys()
                .map(|name| (name, &self.source.files[name]))
                .collect();
            serde_json::to_vec(&files).unwrap()
        }
    }

    fn preview(&self, dir: &Path, p: &Project) -> Result<Preview, String> {
        let font = compile(p, &self.source)?;
        if !self.pairs.is_empty() {
            spacing::verify(&font, &self.pairs)?;
        }
        self.source.confirm(dir, p)?;
        Ok(Preview {
            font,
            source: self.artwork(),
            file: format!("{}.ttf", p.family.replace(' ', "")),
            protected: self.source.count() - self.edited.len(),
            edited: self.edited.clone(),
            pairs: self.pairs.clone(),
        })
    }
}

pub(crate) fn preview(dir: &Path, p: &Project, data: &[u8]) -> Result<Preview, String> {
    Plan::new(dir, p, Source::load(dir, p)?, &items(data)?)?.preview(dir, p)
}

pub(crate) fn apply_locked(
    dir: &Path,
    p: &Project,
    data: &[u8],
) -> Result<serde_json::Value, String> {
    let plan = Plan::new(dir, p, Source::load(dir, p)?, &items(data)?)?;
    let preview = plan.preview(dir, p)?;
    let names: Vec<_> = plan
        .originals
        .keys()
        .map(|name| format!("art/{name}"))
        .collect();
    let mut changes: Vec<_> = plan
        .originals
        .iter()
        .zip(&names)
        .map(|((file, original), name)| Replacement {
            name,
            before: original.as_deref().map(str::as_bytes),
            after: plan.source.files[file].as_bytes(),
        })
        .collect();
    if let Some(manifest) = &plan.manifest {
        changes.push(Replacement {
            name: "outline.json",
            before: Some(&plan.source.manifest),
            after: manifest,
        });
    }
    crate::revision::install(dir, &changes, &preview, || plan.source.confirm(dir, p))
}
