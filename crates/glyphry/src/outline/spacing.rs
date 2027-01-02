//! Make a conditional edit to spacing in a static outline face. The same
//! source fingerprint protects the artwork and the previous pair choices.
use super::{Item, Source, compile, edit, source::Design};
use crate::{Project, document::Unique, label, project};
use serde::{Deserialize, Deserializer, Serialize};
use std::{collections::BTreeMap, path::Path};

pub mod clearance;
pub mod optical;
pub use clearance::clearance;
mod distance;
pub use distance::Relation;
mod groups;
pub use groups::Recipe;
mod labels;
mod manifest;
mod page;
pub use page::{page, review};

// A missing letter has no previous outline or positions. For a proposal
// that adds coverage, compare against just the additions at their natural
// advances, retaining the old drawings and pair values everywhere else.
struct Baseline {
    bytes: Vec<u8>,
    layout: labels::Layout,
    added: String,
    tabular: String,
}

fn baseline(
    dir: &Path,
    p: &Project,
    source: &Source,
    items: &[Item],
    samples: labels::Input<'_>,
) -> Result<Baseline, String> {
    let additions: Vec<_> = items
        .iter()
        .filter_map(|item| match item {
            Item::Share(share) => Some(share.baseline(dir, p, source).map(Item::Addition)),
            Item::Addition(a) => Some(Ok(Item::Addition(a.clone()))),
            Item::Icon(icon)
                if crate::parse_codepoint(&icon.definition.code).is_ok_and(|c| {
                    items
                        .iter()
                        .any(|i| matches!(i,Item::Addition(page) if page.add==c.to_string()))
                }) =>
            {
                Some(Ok(Item::Icon(icon.clone())))
            }
            _ => None,
        })
        .collect::<Result<_, _>>()?;
    let base;
    let (project, art, added) = if additions.is_empty() {
        (p, source, String::new())
    } else {
        base = edit::Plan::new(dir, p, Source::load(dir, p)?, &additions)?;
        (&base.project, &base.source, base.edited.iter().collect())
    };
    let bytes = compile(project, art)?;
    let layout = labels::Layout::load(art, project, &bytes, samples)?;
    source.confirm(dir, p)?;
    Ok(Baseline {
        bytes,
        layout,
        added,
        tabular: project.tabular.clone(),
    })
}

/// An absolute pair value in font units, before and after the edit.
/// None means there is no entry. Both fields must be present in JSON.
#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Change {
    #[serde(deserialize_with = "required")]
    pub before: Option<i16>,
    #[serde(deserialize_with = "required")]
    pub after: Option<i16>,
}

fn required<'de, D: Deserializer<'de>>(d: D) -> Result<Option<i16>, D::Error> {
    Option::<i16>::deserialize(d)
}

/// A reviewable group of pair changes. Labels and browser history stay local.
#[derive(Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Proposal {
    pub source_sha256: String,
    #[serde(deserialize_with = "unique")]
    pub edits: BTreeMap<String, Change>,
    /// A resolved change to the editable rule and hand-set decisions.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub recipe: Option<Recipe>,
}

fn unique<'de, D: Deserializer<'de>>(d: D) -> Result<BTreeMap<String, Change>, D::Error> {
    Ok(Unique::deserialize(d)?.0)
}

fn current(source: &Source) -> BTreeMap<String, i16> {
    source
        .design
        .kern
        .as_ref()
        .map(|m| m.0.clone())
        .unwrap_or_default()
}

/// Capture the previous values for a JSON object such as
/// `{"TA": -125, "УД": -110, "AY": null}`. Use null to remove a value.
/// Serialize the result for [crate::revision::preview] or [crate::apply].
pub fn propose(dir: &Path, data: &[u8]) -> Result<Proposal, String> {
    let p = project(dir)?;
    let mut source = Source::load(dir, &p)?;
    let proposal = capture(&source, data)?;
    revise(&mut source, &p, &proposal, None)?;
    source.drawings()?;
    Ok(proposal)
}

/// Read the accepted tracked recipe, ready for a revision.
pub fn recipe(dir: &Path) -> Result<Recipe, String> {
    Source::load(dir, &project(dir)?)?.design.kern_recipe
        .ok_or("this kit has concrete adjustments only. Start a version 2 recipe and explicitly choose keep, pairs or adopt for existing values".into())
}

pub(super) fn capture(source: &Source, data: &[u8]) -> Result<Proposal, String> {
    let previous = current(source);
    let (input, recipe) = groups::capture(data, &previous, source.design.kern_recipe.as_ref())?;
    let edits = input
        .into_iter()
        .map(|(pair, after)| {
            let before = previous.get(&pair).copied();
            (pair, Change { before, after })
        })
        .collect();
    Ok(Proposal {
        source_sha256: source.fingerprint.clone(),
        edits,
        recipe,
    })
}

pub(super) fn revise(
    source: &mut Source,
    p: &Project,
    patch: &Proposal,
    manifest: Option<&[u8]>,
) -> Result<Vec<u8>, String> {
    if patch.source_sha256 != source.fingerprint {
        return Err("conflict: outline inputs changed. Reopen the spacing review or recreate the proposal and preview it again".into());
    }
    let old_recipe = source.design.kern_recipe.as_ref();
    let next_recipe = match (&patch.recipe, old_recipe) {
        (Some(recipe), _) => Some(recipe.clone()),
        (None, Some(saved)) => Some(groups::manual(
            saved,
            &patch
                .edits
                .iter()
                .map(|(key, change)| (key.clone(), change.after))
                .collect(),
        )?),
        (None, None) => None,
    };
    let recipe_changed = next_recipe.as_ref() != old_recipe;
    if patch.edits.is_empty() && !recipe_changed {
        return Err("expected at least one pair edit or a changed tracked recipe".into());
    }
    let mut expected = current(source);
    for (pair, &Change { before, after }) in &patch.edits {
        if expected.get(pair).copied() != before {
            return Err(format!(
                "conflict: previous adjustment for {pair:?} does not match outline.json"
            ));
        }
        if before == after {
            return Err(format!("no change for {pair:?}. Omit unchanged pairs"));
        }
        if let Some(delta) = after {
            expected.insert(pair.clone(), delta);
        } else {
            expected.remove(pair);
        }
    }
    let input = manifest.unwrap_or(&source.manifest);
    let mut data = if patch.edits.is_empty() {
        input.to_vec()
    } else {
        manifest::replace(input, &patch.edits)?
    };
    if recipe_changed {
        data = super::manifest::put(&data, "kern_recipe", &next_recipe)?;
    }
    source.design = Design::load(&data, p)?;
    if current(source) != expected {
        return Err("pair update did not preserve earlier spacing".into());
    }
    Ok(data)
}

// A raw HarfBuzz buffer can kern across a script boundary that splits
// an actual label into two runs. Verify both absolute glyph origins using
// the same segmentation as inspect, including for a deleted pair.
pub(super) fn verify(bytes: &[u8], edits: &BTreeMap<String, Change>) -> Result<(), String> {
    let failures = pair_failures(bytes, edits)?;
    if failures.is_empty() {
        return Ok(());
    }
    Err(failures
        .into_iter()
        .map(|issue| issue.message())
        .collect::<Vec<_>>()
        .join(". "))
}

pub(super) struct PairFailure {
    pub pair: String,
    pub runs: Vec<label::Run>,
    pub glyphs: Vec<label::Glyph>,
}

impl PairFailure {
    pub fn message(&self) -> String {
        let scripts = self
            .runs
            .iter()
            .map(|run| run.script)
            .collect::<Vec<_>>()
            .join(" / ");
        format!(
            "pair {:?} does not produce the requested positions in a label ({scripts}). Check script boundaries and character order",
            self.pair
        )
    }
}

pub(super) fn pair_failures(
    bytes: &[u8],
    edits: &BTreeMap<String, Change>,
) -> Result<Vec<PairFailure>, String> {
    let mut failures = Vec::new();
    let mut face = rustybuzz::Face::from_slice(bytes, 0).ok_or("invalid spacing candidate")?;
    let base = ttf_parser::Face::parse(bytes, 0).map_err(|_| "invalid spacing candidate")?;
    // This check requires direct glyph IDs. repeat::verify separately
    // checks contextual glyphs and position parity with calt on and off.
    let mut options = label::Options::default();
    if label::settings::feature_tags(&base).contains("calt") {
        options.features.push(("calt", 0));
    }
    let instance = label::Instance::new(&mut face, bytes, options)?;
    for (pair, change) in edits {
        let report = instance.shape(pair)?;
        let mut pen = 0;
        let mut matches = report.glyphs.len() == 2;
        for (i, (c, g)) in pair.chars().zip(report.glyphs.iter()).enumerate() {
            let id = base
                .glyph_index(c)
                .ok_or("missing letter in spacing candidate")?;
            let advance = i32::from(base.glyph_hor_advance(id).ok_or("missing advance")?)
                + if i == 0 {
                    i32::from(change.after.unwrap_or_default())
                } else {
                    0
                };
            matches &= g.id == id.0
                && g.advance == advance
                && g.x == pen
                && g.x_offset == 0
                && g.y_offset == 0;
            pen += i64::from(advance);
        }
        if !matches {
            failures.push(PairFailure {
                pair: pair.clone(),
                runs: report.runs,
                glyphs: report.glyphs,
            });
        }
    }
    Ok(failures)
}

#[cfg(test)]
mod tests;

pub(super) fn detached(left: &super::Drawing, right: &super::Drawing, offset: kurbo::Vec2) -> bool {
    distance::measure(&left.paths, &right.paths, offset)
        .is_some_and(|(r, _)| r == Relation::Separate)
}

/// Reuse pair clearance on two disjoint contour boundaries in one glyph.
pub(super) fn contour_gap(
    left: &kurbo::BezPath,
    right: &kurbo::BezPath,
) -> Option<(f64, kurbo::Point, kurbo::Point)> {
    let (_, gap) = distance::measure(
        std::slice::from_ref(left),
        std::slice::from_ref(right),
        kurbo::Vec2::ZERO,
    )?;
    Some((gap.distance, gap.left, gap.right))
}
