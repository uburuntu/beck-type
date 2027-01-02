//! Confirm one source snapshot for all edits before preparing the font.
mod add;
mod detach;
use super::{Source, compile, icons, manifest, sheet, source::Design, spacing};
use crate::{
    Project, parse, project,
    revision::{Preview, Replacement},
};
pub use add::{Addition, Share};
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
    fn drawing_name(&self, group: &str) -> Result<&str, String> {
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
                [] => "choose an existing drawing from outline.json or use --add GROUP NEW.svg for new characters".into(),
                [shared] if group.chars().count() == 1 => format!(
                    "name the whole group {shared} exactly as in outline.json, or use --detach CHAR NEW.svg to change one member"
                ),
                _ => format!(
                    "no exact match for that group. Use redraw to check each character. Current mappings: {}",
                    candidates.join(", ")
                ),
            });
        };
        Ok(name)
    }

    fn target(&self, group: &str, svg: &str) -> Result<String, String> {
        let name = self.drawing_name(group)?;
        self.check_width(name, svg, group)?;
        if self.files[name] == svg {
            return Err("the proposed SVG matches the existing drawing".into());
        }
        Ok(name.to_owned())
    }
    fn check_width(&self, name: &str, svg: &str, group: &str) -> Result<(), String> {
        if self.design.drawing(group, &self.files[name])?.width
            != self.design.drawing(group, svg)?.width
        {
            return Err(format!(
                "edit would change the advance of {group}. Keep the original page width"
            ));
        }
        Ok(())
    }
}

/// An advance-only change to a complete drawing group.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Advance {
    pub source_sha256: String,
    pub group: String,
    pub before_advance: u16,
    pub after_advance: u16,
    pub svg: String,
}

fn advance_widths(
    source: &Source,
    project: &Project,
    group: &str,
    name: &str,
    svg: &str,
) -> Result<(u16, u16), String> {
    if group
        .chars()
        .any(|c| project.tabular.contains(c) || source.design.attached(c))
    {
        return Err("keep fixed-width figures and attached marks at their current advances".into());
    }
    let before = source.design.drawing(group, &source.files[name])?;
    let after = source.design.drawing(group, svg)?;
    if before.contours != after.contours {
        return Err("an advance-only proposal must keep the outline and its origin".into());
    }
    if before.width == after.width {
        return Err("the proposed advance matches the current drawing".into());
    }
    Ok((before.width, after.width))
}

/// Approve a right-sidebearing change without redrawing or splitting a group.
pub fn propose_advance(
    dir: &Path,
    group: &str,
    bytes: &[u8],
    kerning: Option<&[u8]>,
) -> Result<Vec<Item>, String> {
    let project = project(dir)?;
    let source = Source::load(dir, &project)?;
    let svg = std::str::from_utf8(bytes).map_err(|_| "expected UTF-8 SVG data")?;
    let name = source.drawing_name(group)?;
    let (before_advance, after_advance) = advance_widths(&source, &project, group, name, svg)?;
    let mut items = vec![Item::Advance(Advance {
        source_sha256: source.fingerprint.clone(),
        group: group.into(),
        before_advance,
        after_advance,
        svg: svg.into(),
    })];
    if let Some(data) = kerning {
        items.push(Item::Spacing(spacing::capture(&source, data)?));
    }
    Plan::new(dir, &project, source, &items)?.preview(dir, &project)?;
    Ok(items)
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
    /// Add a new group to the required repertoire.
    Add(&'a str, &'a [u8]),
    /// Map new characters to an existing drawing. For a sheet group
    /// append them to data-chars on the master instead.
    Share(&'a str, &'a str),
    /// Pick a fixed-width subset of the new characters in this batch.
    Tabular(&'a str),
}

/// A flat list also lets a caller combine independently saved proposals.
/// Every item must reference the same snapshot.
#[derive(Serialize, Deserialize)]
#[serde(untagged)]
pub enum Item {
    Drawing(Proposal),
    Advance(Advance),
    Detach(Detached),
    Addition(Addition),
    Share(Share),
    Icon(icons::Registration),
    Sheet(sheet::Change),
    Spacing(spacing::Proposal),
    Attachment(super::attachment::Change),
    Repeat(super::repeat::Change),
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
    capture(
        dir,
        p,
        source,
        requests,
        kerning,
        Vec::new(),
        &mut Default::default(),
    )
}

pub(super) fn capture(
    dir: &Path,
    p: Project,
    source: Source,
    requests: &[Request<'_>],
    kerning: Option<&[u8]>,
    items: Vec<Item>,
    cache: &mut super::prepare::PageCache,
) -> Result<Vec<Item>, String> {
    capture_plan(dir, p, source, requests, kerning, items, cache).map(|(items, _)| items)
}

pub(super) fn capture_plan(
    dir: &Path,
    p: Project,
    source: Source,
    requests: &[Request<'_>],
    kerning: Option<&[u8]>,
    mut items: Vec<Item>,
    cache: &mut super::prepare::PageCache,
) -> Result<(Vec<Item>, Plan), String> {
    let mut tabular = BTreeSet::new();
    for request in requests {
        if let Request::Tabular(chars) = request
            && (chars.is_empty() || !chars.chars().all(|c| tabular.insert(c)))
        {
            return Err("list each new tabular character once".into());
        }
    }
    let fixed = tabular.iter().collect::<String>();
    for request in requests {
        let bytes = match request {
            Request::Redraw(_, b) | Request::Detach(_, b) | Request::Add(_, b) => b,
            Request::Share(group, extra) => {
                for c in extra.chars() {
                    tabular.remove(&c);
                }
                items.push(Item::Share(Share {
                    family: p.family.clone(),
                    source_sha256: source.fingerprint.clone(),
                    share: group.to_string(),
                    extra: extra.to_string(),
                    tabular: extra.chars().filter(|&c| fixed.contains(c)).collect(),
                }));
                continue;
            }
            Request::Tabular(_) => continue,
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
            Request::Add(group, _) => {
                for c in group.chars() {
                    tabular.remove(&c);
                }
                Item::Addition(Addition::new(dir, &p, &source, group, svg, &fixed)?)
            }
            Request::Tabular(_) | Request::Share(_, _) => unreachable!(),
        });
    }
    if let Some(&c) = tabular.first() {
        return Err(format!(
            "--tabular requires a new drawing for U+{:04X} in the same proposal",
            c as u32
        ));
    }
    if let Some(data) = kerning {
        items.push(Item::Spacing(spacing::capture(&source, data)?));
    }
    let plan = Plan::assemble(dir, &p, source, &items, cache)?;
    let drawings = plan.source.drawings()?;
    if !fixed.is_empty() {
        let mut width = None;
        for c in plan.project.tabular.chars() {
            let next = drawings
                .get(&c)
                .ok_or_else(|| format!("missing tabular U+{:04X}", c as u32))?
                .width;
            let common = *width.get_or_insert(next);
            if common != next {
                return Err(format!(
                    "unequal tabular advances. U+{:04X} has {next}, expected {common}",
                    c as u32
                ));
            }
        }
    }
    plan.source.confirm(dir, &p)?;
    Ok((items, plan))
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
    pub project: Project,
    settings: Option<Vec<u8>>,
    originals: BTreeMap<String, Option<String>>,
    manifest: Option<Vec<u8>>,
    pub edited: BTreeSet<char>,
    pub pairs: BTreeMap<String, spacing::Change>,
}

impl Plan {
    pub(super) fn new(
        dir: &Path,
        p: &Project,
        source: Source,
        edits: &[Item],
    ) -> Result<Self, String> {
        Self::assemble(dir, p, source, edits, &mut Default::default())
    }

    pub(super) fn assemble(
        dir: &Path,
        p: &Project,
        mut source: Source,
        edits: &[Item],
        cache: &mut super::prepare::PageCache,
    ) -> Result<Self, String> {
        if edits.is_empty() {
            return Err("expected at least one outline edit".into());
        }
        let mut originals = BTreeMap::new();
        let mut edited = BTreeSet::new();
        let mut groups = BTreeMap::<String, Vec<(String, String)>>::new();
        let mut spacing = None;
        let mut attachment = None;
        let mut repeats = None;
        let master = sheet::checked(dir, &source, edits, cache)?;
        let registrations = icons::registrations(&source.design, edits)?;
        let mut additions = BTreeMap::new();
        let mut coverage = BTreeMap::new();
        let mut extensions = BTreeMap::new();
        let mut sheet_letters = BTreeSet::new();
        if master.is_none()
            && edits.iter().any(|i| matches!(i, Item::Share(_)))
            && let Some(m) = &source.design.sheet
        {
            let pages = cache.sheet(
                source.design.page,
                &source.files[sheet::FILE],
                m.cutout.as_deref(),
            )?;
            sheet_letters.extend(pages.keys().flat_map(|g| g.chars()));
        }
        for item in edits {
            match item {
                Item::Icon(_) | Item::Sheet(_) => (),
                Item::Share(share) => {
                    share.check(p, &source)?;
                    if share.share.chars().any(|c| sheet_letters.contains(&c)) {
                        return Err(format!(
                            "edit the sheet for {:?}. Append the new characters to data-chars and propose --sheet with --from",
                            share.share
                        ));
                    }
                    if !share.extra.chars().all(|c| edited.insert(c))
                        || extensions.insert(&share.share, &share.extra).is_some()
                    {
                        return Err("extend each group once and add each new character once".into());
                    }
                    coverage.insert(share.extra.as_str(), share.tabular.as_str());
                }
                Item::Addition(page) => {
                    page.check(dir, p, &source)?;
                    if !page.add.chars().all(|c| edited.insert(c)) {
                        return Err("duplicate SVG edit. Add each new character once".into());
                    }
                    additions.insert(page.add.as_str(), page);
                    coverage.insert(page.add.as_str(), page.tabular.as_str());
                    source.files.insert(page.file.clone(), page.svg.clone());
                    originals.insert(page.file.clone(), None);
                }
                Item::Repeat(change) => {
                    if repeats.replace(change).is_some() {
                        return Err("combine repeat edits in one proposal".into());
                    }
                }
                Item::Attachment(change) => {
                    if attachment.replace(change).is_some() {
                        return Err("combine mark positions in one attachment proposal".into());
                    }
                }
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
                    let name = if let Some(record) = registrations.get(&patch.group) {
                        icons::adopt(&source, record, &patch.group, &patch.svg)?
                    } else {
                        source.target(&patch.group, &patch.svg)?
                    };
                    let old = source.files.insert(name.clone(), patch.svg.clone());
                    originals.insert(name, old);
                }
                Item::Advance(change) => {
                    if change.source_sha256 != source.fingerprint {
                        return Err(
                            "conflict: outline inputs changed since the advance proposal".into(),
                        );
                    }
                    if !change.group.chars().all(|c| edited.insert(c)) {
                        return Err("duplicate SVG edit".into());
                    }
                    let name = source.drawing_name(&change.group)?.to_owned();
                    let widths = advance_widths(&source, p, &change.group, &name, &change.svg)?;
                    if widths != (change.before_advance, change.after_advance) {
                        return Err(
                            "advance proposal does not match the original and revised page widths"
                                .into(),
                        );
                    }
                    let old = source.files.insert(name.clone(), change.svg.clone());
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
        let mut project = p.clone();
        let mut manifest = None;
        let mut settings = None;
        if !groups.is_empty() || !extensions.is_empty() {
            for (group, parts) in &mut groups {
                let remaining: String = group.chars().filter(|c| !edited.contains(c)).collect();
                if remaining.is_empty() {
                    return Err("leave at least one member on the original drawing".into());
                }
                let donor = source.design.drawings.0[group].clone();
                parts.sort_by_key(|(c, _)| group.find(c.as_str()));
                parts.insert(0, (remaining, donor));
            }
            for (key, extra) in extensions {
                if groups.contains_key(key) {
                    return Err("extend and detach on the same group in separate revisions".into());
                }
                groups.insert(
                    key.clone(),
                    vec![(
                        format!("{key}{extra}"),
                        source.design.drawings.0[key].clone(),
                    )],
                );
            }
            manifest = Some(manifest::split(&source.manifest, &groups)?);
        }
        if !coverage.is_empty() {
            let data = add::extend(&source.settings, &mut project, &coverage)?;
            if data != source.settings {
                settings = Some(data);
            }
        }
        if !additions.is_empty() {
            manifest = Some(manifest::append(
                manifest.as_ref().unwrap_or(&source.manifest),
                additions.iter().map(|(&group, a)| (group, a.file.as_str())),
            )?);
        }
        if !registrations.is_empty() {
            for c in registrations.keys() {
                if !edits.iter().any(|item| match item {
                    Item::Addition(a) => &a.add == c,
                    Item::Drawing(d) => &d.group == c,
                    _ => false,
                }) {
                    return Err("each icon registration requires a matching drawing".into());
                }
            }
            manifest = Some(icons::append(
                manifest.as_deref().unwrap_or(&source.manifest),
                &registrations,
            )?);
        }
        if let Some(master) = master {
            manifest = Some(master.manifest(manifest.as_deref().unwrap_or(&source.manifest))?);
            let old = source
                .files
                .insert(sheet::FILE.into(), master.sheet.clone());
            originals.insert(sheet::FILE.into(), old);
        }
        if let Some(change) = repeats {
            manifest = Some(change.revise(
                &source,
                manifest.as_deref().unwrap_or(&source.manifest),
                &mut edited,
            )?);
        }
        if let Some(change) = attachment {
            if let Some(pairs) = &change.compositions {
                edited.extend(
                    source
                        .design
                        .compositions
                        .iter()
                        .chain(pairs)
                        .filter_map(|s| s.chars().nth(1)),
                );
            }
            manifest =
                Some(change.revise(&source, manifest.as_deref().unwrap_or(&source.manifest))?);
            edited.extend(
                source
                    .design
                    .attachments
                    .iter()
                    .chain(&change.attachments)
                    .map(|rule| rule.mark),
            );
        }
        if let Some(patch) = spacing {
            manifest = Some(spacing::revise(
                &mut source,
                &project,
                patch,
                manifest.as_deref(),
            )?);
        } else if let Some(data) = &manifest {
            source.design = Design::load(data, &project)?;
        }
        let pairs = spacing.map(|s| s.edits.clone()).unwrap_or_default();
        Ok(Self {
            source,
            originals,
            project,
            settings,
            manifest,
            edited,
            pairs,
        })
    }

    fn artwork(&self) -> Vec<u8> {
        if let Some(manifest) = &self.manifest {
            if self.originals.is_empty() && self.settings.is_none() {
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
            if let Some(data) = &self.settings {
                entries.insert("project.json".into(), std::str::from_utf8(data).unwrap());
            }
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

    pub(super) fn verify(&self, font: &[u8]) -> Result<(), String> {
        if !self.pairs.is_empty() {
            spacing::verify(font, &self.pairs)?;
        }
        Ok(())
    }

    fn preview(&self, dir: &Path, p: &Project) -> Result<Preview, String> {
        let font = compile(&self.project, &self.source)?;
        self.verify(&font)?;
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
    if let Some(settings) = &plan.settings {
        changes.push(Replacement {
            name: "project.json",
            before: Some(&plan.source.settings),
            after: settings,
        });
    }
    crate::revision::install(dir, &changes, &preview, || plan.source.confirm(dir, p))
}
