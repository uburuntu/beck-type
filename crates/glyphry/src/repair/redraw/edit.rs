//! Bind the whole proposal to the accepted artwork, base font and notice.
use super::Edit;
use crate::repair::{self, Recipe, rows};
use crate::{Project, compare, parse, project, read, revision::Preview};
use serde::{Deserialize, Serialize};
use std::path::Path;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Proposal {
    pub family: String,
    pub before_sha256: String,
    pub redraws: Vec<Edit>,
}

/// Verify one or more replacements against the current accepted cuts.
/// Serialize the returned proposal for [crate::revision::preview] or [crate::apply].
pub fn propose(dir: &Path, changes: &[(char, impl AsRef<[u8]>)]) -> Result<Proposal, String> {
    let p = project(dir)?;
    let snapshot = read(dir, "additions.json")?;
    let proposal = Proposal {
        before_sha256: repair::fingerprint(dir, &p, &snapshot)?,
        family: p.family.clone(),
        redraws: changes
            .iter()
            .map(|(character, svg)| {
                Ok(Edit {
                    character: *character,
                    svg: std::str::from_utf8(svg.as_ref())
                        .map_err(|_| "expected UTF-8 SVG data")?
                        .to_owned(),
                })
            })
            .collect::<Result<_, String>>()?,
    };
    prepare(dir, &p, &snapshot, &proposal)?;
    Ok(proposal)
}

pub(in crate::repair) fn prepare(
    dir: &Path,
    p: &Project,
    snapshot: &[u8],
    proposal: &Proposal,
) -> Result<Preview, String> {
    if proposal.redraws.is_empty() {
        return Err("expected at least one redraw".into());
    }
    if proposal.family != p.family
        || proposal.before_sha256 != repair::fingerprint(dir, p, snapshot)?
    {
        return Err("conflict: repair project changed since redraw proposal".into());
    }
    let recipe: Recipe = parse(snapshot, "additions.json")?;
    let source = rows::replace(
        snapshot,
        "redraws",
        &recipe.redraws,
        &proposal.redraws,
        |e| e.character,
        |e| format!("duplicate redraw of U+{:04X}", e.character as u32),
    )?;
    let input = read(dir, "base.ttf")?;
    super::source_face(&input)?;
    let revised: Recipe = parse(&source, "additions.json")?;
    if recipe.source_sha256 != revised.source_sha256
        || recipe.additions != revised.additions
        || recipe.anchors != revised.anchors
    {
        return Err("redraw would modify a prior repair".into());
    }
    let positioned = repair::positioned(&input, &p.family, &recipe)?;
    let before = repair::finalize(&input, positioned.clone(), &recipe)?;
    let font = repair::finalize(&input, positioned, &revised)?;
    p.check(&font)?;
    let delta = compare::fonts(&before, &font)?;
    let expected = compare::Changes {
        redrawn: proposal.redraws.iter().map(|e| e.character).collect(),
        ..Default::default()
    };
    if delta.changes != expected || delta.line_metrics.is_some() {
        return Err("expected exactly the proposed drawings to change. Remove unchanged targets or check the original metrics".into());
    }
    repair::confirm(dir, p, snapshot)?;
    Ok(Preview {
        font,
        source,
        file: format!("{}.ttf", p.family.replace(' ', "")),
        edited: expected.redrawn,
        protected: delta.unchanged,
        pairs: Default::default(),
    })
}
