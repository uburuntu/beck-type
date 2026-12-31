//! Style-scoped conditional edits. A family proposal pins the entire source
//! because the coverage contract and advances can span several styles.
use super::{Preview, Style, source};
use crate::{
    Project, digest,
    document::{Document, Unique},
    project, read,
    revision::{self, Edit},
    write,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, value::RawValue};
use std::{collections::BTreeMap, path::Path};

/// Project and drawing digests bind the proposal to the reviewed family.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Proposal {
    pub family: String,
    pub project_sha256: String,
    pub before_sha256: String,
    #[serde(deserialize_with = "unique")]
    pub styles: BTreeMap<Style, Vec<Edit>>,
}

fn unique<'de, D: serde::Deserializer<'de>>(d: D) -> Result<BTreeMap<Style, Vec<Edit>>, D::Error> {
    Ok(Unique::deserialize(d)?.0)
}

/// Capture a partial style map, including linked drawings affected by an edit.
/// A new character needs a drawing in every cut.
pub fn propose(dir: &Path, changes: &[u8]) -> Result<Proposal, String> {
    let p = project(dir)?;
    if p.kind != "family" {
        return Err("expected a family project".into());
    }
    let data = read(dir, "family.json")?;
    let cuts = source::load(&data)?;
    let Unique(raw): Unique<Style, &RawValue> = serde_json::from_slice(changes)
        .map_err(|_| "expected a map from unique styles to character maps")?;
    let mut styles = BTreeMap::new();
    for (style, entries) in raw {
        let cut = cuts
            .get(&style)
            .ok_or_else(|| format!("{} is absent from this family", style.label()))?;
        let changes = Document::load(entries.get().as_bytes())?.art;
        let plan = revision::propose_art(&cut.document.art, changes)
            .map_err(|e| format!("{}: {e}", style.label()))?;
        styles.insert(style, plan);
    }
    let proposal = Proposal {
        family: p.family.clone(),
        project_sha256: digest(&read(dir, "project.json")?),
        before_sha256: digest(&data),
        styles,
    };
    let next = replace(&data, &proposal)?;
    source::load(&next)?;
    Ok(proposal)
}

fn replace(data: &[u8], proposal: &Proposal) -> Result<Vec<u8>, String> {
    if proposal.styles.is_empty() {
        return Err("expected at least one style to change".into());
    }
    let cuts = source::load(data)?;
    let mut changes = BTreeMap::new();
    for (&style, edits) in &proposal.styles {
        let cut = cuts.get(&style).ok_or("unknown style in proposal")?;
        revision::plan(&cut.document.art, edits).map_err(|e| format!("{}: {e}", style.label()))?;
        changes.insert(
            style,
            edits.iter().map(|e| (e.target, e.after.clone())).collect(),
        );
    }
    Ok(source::replace(data, &cuts, changes))
}

fn unchanged(dir: &Path, p: &Project, proposal: &Proposal) -> Result<Vec<u8>, String> {
    let source = read(dir, "family.json")?;
    if p.kind != "family"
        || proposal.family != p.family
        || digest(&source) != proposal.before_sha256
        || digest(&read(dir, "project.json")?) != proposal.project_sha256
    {
        return Err(
            "conflict: family or project changed. Propose again against the current styles".into(),
        );
    }
    Ok(source)
}

fn prepare(dir: &Path, p: &Project, proposal: &Proposal) -> Result<Preview, String> {
    let previous = unchanged(dir, p, proposal)?;
    let next = replace(&previous, proposal)?;
    let targets = proposal
        .styles
        .iter()
        .map(|(&style, edits)| (style, edits.iter().map(|e| e.target).collect()))
        .collect();
    Preview::compile(p, next, &targets)
}

/// Validate and compile every cut without writing a file.
pub fn preview(dir: &Path, data: &[u8]) -> Result<Preview, String> {
    prepare(dir, &project(dir)?, &crate::parse(data, "family proposal")?)
}

pub(crate) fn apply_locked(dir: &Path, p: &Project, data: &[u8]) -> Result<Value, String> {
    let proposal = crate::parse(data, "family proposal")?;
    let kit = prepare(dir, p, &proposal)?;
    unchanged(dir, p, &proposal)?;
    kit.publish(dir)?;
    // Any interruption before this last atomic rename leaves the previous
    // source and its complete export available. The kit is reproducible.
    if unchanged(dir, p, &proposal)? != kit.source {
        write(dir, "family.json", &kit.source)?;
    }
    Ok(kit.report())
}
