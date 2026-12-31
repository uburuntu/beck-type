//! Style-scoped conditional edits. A family proposal pins the entire source
//! because the coverage contract and advances can span several styles.
use super::{Preview, Rules, Style, source};
use crate::{
    Project, digest,
    document::{Document, Unique},
    grid::Art,
    project, read,
    revision::{self, Edit},
    write,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, value::RawValue};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

pub(super) type Adjustments = BTreeMap<char, Option<[i16; 2]>>;
type Targets = BTreeMap<Style, BTreeSet<char>>;

/// Project and drawing digests bind the proposal to the reviewed family.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Proposal {
    pub family: String,
    pub project_sha256: String,
    pub before_sha256: String,
    #[serde(deserialize_with = "unique")]
    pub styles: BTreeMap<Style, Vec<Edit>>,
    /// An `[advance, horizontal shift]` pair in cells. A null value removes
    /// an existing override. The source digest pins the original values.
    #[serde(
        default,
        skip_serializing_if = "BTreeMap::is_empty",
        deserialize_with = "unique_spacing"
    )]
    pub spacing: BTreeMap<Style, Adjustments>,
    /// Explicit drawing relationships to verify before and after the change.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub derivation: Option<Rules>,
}

fn unique<'de, D: serde::Deserializer<'de>>(d: D) -> Result<BTreeMap<Style, Vec<Edit>>, D::Error> {
    Ok(Unique::deserialize(d)?.0)
}

fn unique_spacing<'de, D: serde::Deserializer<'de>>(
    d: D,
) -> Result<BTreeMap<Style, Adjustments>, D::Error> {
    let Unique(raw): Unique<Style, Unique<char, Option<[i16; 2]>>> = Unique::deserialize(d)?;
    Ok(raw
        .into_iter()
        .map(|(style, entries)| (style, entries.0))
        .collect())
}

// "art" and "spacing" cannot be single-character keys. Keep the original
// bare map syntax and reject mixed forms to avoid dropping any drawings.
fn changes(raw: &RawValue) -> Result<(Art, Adjustments), String> {
    let Unique(mut fields): Unique<String, &RawValue> = serde_json::from_str(raw.get())
        .map_err(|_| "expected unique characters or art and spacing maps")?;
    let art = fields.remove("art");
    let spacing = fields.remove("spacing");
    if art.is_none() && spacing.is_none() {
        return Ok((
            Document::load(raw.get().as_bytes())?.art,
            Adjustments::new(),
        ));
    }
    if !fields.is_empty() {
        return Err("put drawings inside art alongside spacing".into());
    }
    let art = match art {
        Some(raw) => Document::load(raw.get().as_bytes())?.art,
        None => Art::new(),
    };
    let spacing = match spacing {
        Some(raw) => {
            serde_json::from_str::<Unique<_, _>>(raw.get())
                .map_err(|_| "expected unique spacing entries with [advance, shift] or null")?
                .0
        }
        None => Adjustments::new(),
    };
    Ok((art, spacing))
}

/// Capture a partial style map, including linked drawings affected by an edit.
/// A new character needs a drawing in every cut. A cut can supply its
/// character map directly or use separate `art` and `spacing` maps.
pub fn propose(dir: &Path, input: &[u8]) -> Result<Proposal, String> {
    prepare_edits(dir, input, None)
}

pub(super) fn prepare_edits(
    dir: &Path,
    input: &[u8],
    derivation: Option<Rules>,
) -> Result<Proposal, String> {
    let p = project(dir)?;
    if p.kind != "family" {
        return Err("expected a family project".into());
    }
    let data = read(dir, "family.json")?;
    let cuts = source::load(&data)?;
    let Unique(raw): Unique<Style, &RawValue> = serde_json::from_slice(input)
        .map_err(|_| "expected a map from unique styles to character maps")?;
    let mut drawings = BTreeMap::new();
    let mut spacing = BTreeMap::new();
    for (style, entries) in raw {
        if !cuts.contains_key(&style) {
            return Err(format!("{} is absent from this family", style.label()));
        }
        let (art, adjustments) = changes(entries).map_err(|e| format!("{}: {e}", style.label()))?;
        if art.is_empty() && adjustments.is_empty() {
            return Err(format!("{}: expected at least one edit", style.label()));
        }
        if !art.is_empty() {
            drawings.insert(style, art);
        }
        if !adjustments.is_empty() {
            spacing.insert(style, adjustments);
        }
    }
    if let Some(rules) = &derivation {
        rules.expand(&cuts, &mut drawings)?;
    }
    let mut styles = BTreeMap::new();
    for (style, art) in drawings {
        let plan = revision::propose_art(&cuts[&style].document.art, art)
            .map_err(|e| format!("{}: {e}", style.label()))?;
        styles.insert(style, plan);
    }
    let proposal = Proposal {
        derivation,
        family: p.family.clone(),
        project_sha256: digest(&read(dir, "project.json")?),
        before_sha256: digest(&data),
        styles,
        spacing,
    };
    replace(&data, &proposal)?;
    Ok(proposal)
}

pub(super) fn replace(data: &[u8], proposal: &Proposal) -> Result<(Vec<u8>, Targets), String> {
    if proposal.styles.is_empty() && proposal.spacing.is_empty() {
        return Err("expected at least one style to change".into());
    }
    let cuts = source::load(data)?;
    let mut changes = BTreeMap::new();
    let mut targets = Targets::new();
    for (&style, edits) in &proposal.styles {
        let cut = cuts.get(&style).ok_or("unknown style in proposal")?;
        revision::plan(&cut.document.art, edits).map_err(|e| format!("{}: {e}", style.label()))?;
        changes.insert(
            style,
            edits.iter().map(|e| (e.target, e.after.clone())).collect(),
        );
        targets.insert(style, edits.iter().map(|e| e.target).collect());
    }
    for (&style, edits) in &proposal.spacing {
        if edits.is_empty() {
            return Err("expected at least one spacing edit".into());
        }
        targets.entry(style).or_default().extend(edits.keys());
    }
    let next = source::replace(data, &cuts, changes, &proposal.spacing)?;
    // A donor's width can change other cuts even when their source is
    // untouched. Report only actual inherited changes, never a shift.
    let candidate = source::load(&next)?;
    if let Some(rules) = &proposal.derivation {
        rules.check(&cuts, false)?;
        rules.check(&candidate, true)?;
    }
    for (style, cut) in candidate {
        if cut.match_advances.is_some() {
            for (c, metric) in cut.spacing {
                if cuts[&style]
                    .spacing
                    .get(&c)
                    .is_some_and(|old| old.advance != metric.advance)
                {
                    targets.entry(style).or_default().insert(c);
                }
            }
        }
    }
    Ok((next, targets))
}

pub(super) fn unchanged(dir: &Path, p: &Project, proposal: &Proposal) -> Result<Vec<u8>, String> {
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
    let (next, targets) = replace(&previous, proposal)?;
    let mut preview = Preview::compile(p, next, &targets)?;
    if let Some(rules) = &proposal.derivation {
        preview.report["derivation"] =
            rules.review(&source::load(&previous)?, &source::load(&preview.source)?)?;
    }
    Ok(preview)
}

/// Validate and compile every cut without writing a file.
pub fn preview(dir: &Path, data: &[u8]) -> Result<Preview, String> {
    preview_for(dir, &project(dir)?, data)
}

pub(crate) fn preview_for(dir: &Path, p: &Project, data: &[u8]) -> Result<Preview, String> {
    prepare(dir, p, &crate::parse(data, "family proposal")?)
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

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    use std::fs;

    #[test]
    fn spacing_only_changes_track_inherited_advances_and_protect_links() {
        let root = tempfile::tempdir().unwrap();
        let dir = root.path().join("draft");
        super::super::init(&dir, "Cafe", &[Style::Regular, Style::Bold]).unwrap();
        let art = json!({" ":vec!["..";16],"A":vec!["##.";16],"B":"A"});
        let raw = json!({
            "Regular":{"art":art,"spacing":{"A":[4,0],"B":[5,0]}},
            "Bold":{"art":art,"match_advances":"Regular"}
        })
        .to_string();
        let path = dir.join("family.json");
        fs::write(&path, &raw).unwrap();

        let change = br#"{"Regular":{"spacing":{"A":[4,-1],"B":null}}}"#;
        let patch = propose(&dir, change).unwrap();
        assert!(patch.styles.is_empty());
        let bytes = serde_json::to_vec(&patch).unwrap();
        let checked: Proposal = serde_json::from_slice(&bytes).unwrap();
        let (next, targets) = replace(raw.as_bytes(), &checked).unwrap();
        assert_eq!(targets[&Style::Regular], BTreeSet::from(['A', 'B']));
        assert_eq!(targets[&Style::Bold], BTreeSet::from(['B']));
        let cuts = source::load(&next).unwrap();
        assert_eq!(
            cuts[&Style::Regular].explicit,
            BTreeMap::from([('A', [4, -1])])
        );
        assert_eq!(cuts[&Style::Bold].spacing[&'A'].shift, 0);
        assert_eq!(cuts[&Style::Bold].spacing[&'B'].advance, 4);

        for bad in [
            r#"{"Regular":{"spacing":{"A":[4,0],"\u0041":[4,1]}}}"#,
            r#"{"Regular":{"spacing":{"A":null},"B":"A"}}"#,
            r#"{"Regular":{"spacing":{" ":null}}}"#,
            r#"{"Regular":{"spacing":{"C":[3,0]}}}"#,
            r#"{"Regular":{"spacing":{"A":[1,0]}}}"#,
            r#"{"Regular":{"spacing":{"A":[4,65]}}}"#,
            r#"{"Bold":{"spacing":{"A":[4,0]}}}"#,
        ] {
            assert!(propose(&dir, bad.as_bytes()).is_err(), "{bad}");
        }
        let linked = json!({"Regular":{"art":{"A":vec![".#.";16]},"spacing":{"B":[4,0]}}});
        assert!(
            propose(&dir, linked.to_string().as_bytes())
                .err()
                .unwrap()
                .contains("linked")
        );
        let duplicated = std::str::from_utf8(&bytes)
            .unwrap()
            .replace(r#""B":null"#, r#""B":null,"\u0042":[5,0]"#);
        assert!(serde_json::from_str::<Proposal>(&duplicated).is_err());
        assert_eq!(fs::read_to_string(&path).unwrap(), raw);
        fs::write(&path, &next).unwrap();
        assert!(crate::apply(&dir, &bytes).unwrap_err().contains("conflict"));
        assert_eq!(fs::read(&path).unwrap(), next);
        assert!(!dir.join("dist").exists());
    }
}
