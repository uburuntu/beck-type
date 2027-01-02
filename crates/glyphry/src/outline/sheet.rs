//! Keep the master sheet with its editable output pages. Compare old and
//! new masters first. An unchanged panel preserves a later local drawing.
use super::{Item, Request, Source, edit, manifest, prepare};
use crate::{digest, project};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
};
mod proof;
pub(super) mod samples;
pub use proof::{Specimen, review};
pub(super) use proof::{browser, groups};

type Check<T> = Result<T, String>;

pub(super) const FILE: &str = "sheet.svg";

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Master {
    pub sha256: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub cutout: Option<String>,
}

/// One accepted master in addition to the ordinary drawing records.
/// Review and apply recheck the mapping and all affected pages.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Change {
    pub source_sha256: String,
    pub sheet: String,
    pub before: Option<String>,
    pub cutout: Option<String>,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum Kind {
    Add,
    Redraw,
    Detach,
}
type Drawings = BTreeMap<String, (Kind, String)>;

#[derive(Default)]
struct Edits {
    drawings: Drawings,
    shares: BTreeMap<String, String>,
}

/// Compare the old sheet, not all mappings in the font. Separate pages
/// need not appear here. A split or extension may still cover every member.
pub(super) fn preflight(source: &Source, svg: &str, previous: Option<&[u8]>) -> Check<()> {
    let Some(accepted) = &source.design.sheet else {
        return Ok(());
    };
    if previous.is_some_and(|data| digest(data) != accepted.sha256) {
        return Err("conflict: stale --from, expected the previous accepted sheet. Use redraw DIR --sheet BEFORE.svg and reapply the change to a copy".into());
    }
    let new = prepare::membership(svg)?;
    let present: BTreeSet<_> = new.iter().flat_map(|group| group.chars()).collect();
    let old = prepare::membership(&source.files[FILE])?;
    let mut missing = 0;
    let mut examples = vec![];
    let mut affected = 0;
    for group in &old {
        let mut absent = group.chars().filter(|c| !present.contains(c));
        if let Some(c) = absent.next() {
            missing += 1 + absent.count();
            affected += 1;
            if examples.len() < 4 {
                let label: String = group.chars().take(12).collect();
                let suffix = if group.chars().count() > 12 {
                    "…"
                } else {
                    ""
                };
                examples.push(format!("{label:?}{suffix} (missing U+{:04X})", c as u32));
            }
        }
    }
    if missing == 0 {
        return Ok(());
    }
    let what = if missing == 1 {
        "character"
    } else {
        "characters"
    };
    Err(format!(
        "replacement would drop {missing} {what}. Affected groups ({affected} of {}) include {}. \
         Use redraw DIR --sheet BEFORE.svg, edit a copy of the whole sheet and pass --from BEFORE.svg. \
         For separate SVG pages use prepare DIR READY PAGE.svg --unite then propose DIR --add CHAR READY/PAGE.svg",
        old.len(),
        examples.join(", ")
    ))
}

impl Change {
    pub(super) fn manifest(&self, data: &[u8]) -> Check<Vec<u8>> {
        manifest::put(
            data,
            "sheet",
            &Master {
                sha256: digest(self.sheet.as_bytes()),
                cutout: self.cutout.clone(),
            },
        )
    }

    fn pages(&self, dir: &Path, source: &Source, cache: &mut prepare::PageCache) -> Check<Edits> {
        let design = &source.design;
        let prev = design.sheet.as_ref();
        if self.source_sha256 != source.fingerprint
            || prev.map(|s| &s.sha256) != self.before.as_ref()
        {
            return Err("conflict: expected the previous accepted sheet. Use redraw DIR --sheet BEFORE.svg and keep that file for --from".into());
        }
        if prev.is_some_and(|s| s.cutout != self.cutout) {
            return Err("keep the accepted cutout color for this sheet".into());
        }
        if prev.is_none() {
            for entry in fs::read_dir(dir.join("art")).map_err(|_| "cannot list artwork")? {
                if entry
                    .map_err(|_| "cannot check the artwork folder")?
                    .file_name()
                    .eq_ignore_ascii_case(FILE)
                {
                    return Err("conflict: art/sheet.svg is already occupied".into());
                }
            }
        }
        let mut make = |s: &str| cache.sheet(design.page, s, self.cutout.as_deref());
        let old = if prev.is_some() {
            make(&source.files[FILE])?
        } else {
            BTreeMap::new()
        };
        let mut new = make(&self.sheet)?;
        let mut changes = Edits::default();
        let files = &design.drawings.0;
        // Validate group membership even for untouched drawings. Silently
        // regrouping here could transfer an exception to another character.
        for (chars, before) in old {
            let Some(file) = files.get(&chars) else {
                // --detach can give one member its own page outside a sheet.
                // Preserve the split on unrelated revisions. Never mass-edit
                // those independent originals under the former group name.
                let mut members = chars.chars();
                if members.all(|c| {
                    files
                        .keys()
                        .any(|g| g.contains(c) && g.chars().all(|m| chars.contains(m)))
                }) && new
                    .get(&chars)
                    .is_some_and(|p| p.page.svg == before.page.svg)
                {
                    new.remove(&chars);
                    continue;
                }
                return Err(format!(
                    "conflict: {chars:?} no longer shares its accepted sheet page. Check the group in outline.json"
                ));
            };
            let intact = source.files[file] == before.page.svg;
            // An extension preserves the complete existing group as a
            // prefix. No previous drawing may be folded into it. Compare
            // the page separately in case the shared ink changed too.
            let expanded = new
                .range(chars.clone()..)
                .next()
                .filter(|(key, _)| key.starts_with(&chars))
                .map(|(key, _)| key.clone());
            if let Some(key) = expanded {
                let next = new.remove(&key).unwrap();
                if key != chars {
                    if !intact {
                        return Err(local(&chars, file));
                    }
                    let extra = &key[chars.len()..];
                    if let Some(c) = extra.chars().find(|&c| files.keys().any(|g| g.contains(c))) {
                        return Err(format!(
                            "cannot merge existing drawings. U+{:04X} is already mapped",
                            c as u32
                        ));
                    }
                    changes.shares.insert(chars.clone(), extra.to_owned());
                }
                let accepted = &source.files[file];
                let page = merge_page(
                    &design.page,
                    &chars,
                    file,
                    &before.page.svg,
                    accepted,
                    &next.page.svg,
                )?;
                if page != *accepted {
                    changes.drawings.insert(chars, (Kind::Redraw, page));
                }
            } else {
                if !intact {
                    return Err(local(&chars, file));
                }
                split(&chars, &before, &mut new, &mut changes.drawings)?;
            }
        }
        for (chars, panel) in new {
            if let Some(file) = files.get(&chars) {
                if source.files[file] != panel.page.svg {
                    return Err(local(&chars, file));
                }
            } else {
                changes.drawings.insert(chars, (Kind::Add, panel.page.svg));
            }
        }
        if changes.drawings.is_empty()
            && changes.shares.is_empty()
            && prev.is_some_and(|m| m.sha256 == digest(self.sheet.as_bytes()))
        {
            return Err("this sheet already matches the accepted source".into());
        }
        Ok(changes)
    }
}

pub(super) fn merge_page(
    page: &super::Page,
    group: &str,
    file: &str,
    before: &str,
    accepted: &str,
    after: &str,
) -> Check<String> {
    if after == before || after == accepted {
        return Ok(accepted.to_owned());
    }
    if accepted == before {
        return Ok(after.to_owned());
    }
    let previous = super::svg::parse(page, before)?;
    let current = super::svg::parse(page, accepted)?;
    if previous.width != current.width && previous.contours == current.contours {
        let next = super::svg::parse(page, after)?;
        if next.width == previous.width || next.width == current.width {
            return super::svg::resize(page, after, current.width)
                .map_err(|error| format!("retain the accepted advance of {group:?}: {error}"));
        }
    }
    Err(local(group, file))
}

fn local(group: &str, file: &str) -> String {
    format!(
        "conflict: {group:?} in art/{file} has a separate drawing. Keep that panel unchanged on the new sheet or reconcile its artwork first"
    )
}

// The original file stays with a retained subset. Extra members can
// split off onto individual pages, exactly as in --detach.
fn split(
    chars: &str,
    old: &prepare::Panel,
    new: &mut BTreeMap<String, prepare::Panel>,
    out: &mut Drawings,
) -> Check<()> {
    let error = || {
        format!(
            "keep {chars:?} on the sheet. Append new characters after the complete original group. To split a group, keep its original drawing for the remaining members and give each detached character a separate page"
        )
    };
    let mut related: Vec<_> = new
        .keys()
        .filter(|key| key.chars().any(|c| chars.contains(c)))
        .cloned()
        .collect();
    let mut covered = BTreeSet::new();
    let mut kept = false;
    // A remaining shared page has priority over an identical singleton.
    related.sort_by_key(|g| g.chars().count() == 1);
    for group in &related {
        let panel = new.remove(group).unwrap();
        for c in group.chars() {
            if !chars.contains(c) || !covered.insert(c) {
                return Err(error());
            }
        }
        if !kept
            && panel.page.svg == old.page.svg
            && chars
                .chars()
                .filter(|c| group.contains(*c))
                .eq(group.chars())
        {
            kept = true;
        } else if group.chars().count() == 1 {
            out.insert(group.to_owned(), (Kind::Detach, panel.page.svg));
        } else {
            return Err(error());
        }
    }
    if !kept || covered.len() != chars.chars().count() {
        return Err(error());
    }
    Ok(())
}

pub(super) fn checked<'a>(
    dir: &Path,
    source: &Source,
    items: &'a [Item],
    cache: &mut prepare::PageCache,
) -> Check<Option<&'a Change>> {
    let mut sheets = items.iter().filter_map(|i| {
        if let Item::Sheet(change) = i {
            Some(change)
        } else {
            None
        }
    });
    let Some(sheet) = sheets.next() else {
        return Ok(None);
    };
    if sheets.next().is_some() {
        return Err("use only one sheet per proposal".into());
    }
    let mut required = sheet.pages(dir, source, cache)?;
    for item in items {
        let (key, kind, svg) = match item {
            Item::Sheet(_) => continue,
            Item::Share(s) => {
                if required.shares.remove(&s.share).as_ref() != Some(&s.extra) {
                    return Err(format!(
                        "unexpected extension of {:?} in the sheet proposal",
                        s.share
                    ));
                }
                continue;
            }
            Item::Addition(a) => (a.add.clone(), Kind::Add, &a.svg),
            Item::Drawing(d) => (d.group.clone(), Kind::Redraw, &d.svg),
            Item::Detach(d) => (d.detach.to_string(), Kind::Detach, &d.svg),
            Item::Spacing(_) | Item::Attachment(_) | Item::Repeat(_) => continue,
            _ => {
                return Err(
                    "use one sheet with its own drawings and optional pair adjustments".into(),
                );
            }
        };
        if required
            .drawings
            .remove(&key)
            .is_none_or(|(k, s)| k != kind || s != *svg)
        {
            return Err(format!("drawing {key:?} does not match this sheet"));
        }
    }
    if let Some(key) = required.shares.keys().next() {
        return Err(format!(
            "missing extension of {key:?} from the sheet proposal"
        ));
    }
    if let Some(key) = required.drawings.keys().next() {
        return Err(format!("missing drawing {key:?} from the sheet proposal"));
    }
    Ok(Some(sheet))
}

/// Read the accepted sheet byte for byte for a new illustration pass.
pub fn original(dir: &Path) -> Check<String> {
    let source = Source::load(dir, &project(dir)?)?;
    if source.design.sheet.is_none() {
        return Err("no sheet yet. Use propose DIR --sheet ART.svg".into());
    }
    Ok(source.files[FILE].clone())
}

/// Source pages that a raw master alone cannot reproduce. A later
/// independent edit may differ in bytes even if it renders identically.
#[derive(Default, Serialize)]
pub struct Exceptions {
    pub independent: Vec<String>,
    pub outside_sheet: Vec<String>,
}

pub(super) fn exceptions(source: &Source) -> Check<Exceptions> {
    let mut result = Exceptions::default();
    if source.design.sheet.is_none() {
        return Ok(result);
    }
    let mut cache = prepare::PageCache::default();
    let prepared = proof::prepare_master(source, &mut cache)?;
    let panels = proof::panels(&prepared);
    for (group, file) in &source.design.drawings.0 {
        if proof::independent(source, group, file, &panels) {
            result.independent.push(group.clone());
        } else if !panels.contains_key(&group.chars().next().unwrap()) {
            result.outside_sheet.push(group.clone());
        }
    }
    Ok(result)
}

/// Copy the original alongside a list of accepted drawings stored separately.
pub fn editable(dir: &Path) -> Check<(String, Exceptions)> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let svg = source
        .files
        .get(FILE)
        .filter(|_| source.design.sheet.is_some())
        .ok_or("no sheet yet. Use propose DIR --sheet ART.svg")?;
    let edits = exceptions(&source)?;
    source.confirm(dir, &p)?;
    Ok((svg.clone(), edits))
}

/// Propose a first sheet or a revision of the provided previous copy.
/// The cutout color is inherited on revisions. New characters may join
/// the project's tabular set. Other widths and local edits are protected.
pub fn propose(
    dir: &Path,
    svg: &str,
    previous: Option<&[u8]>,
    cutout: Option<&str>,
    tabular: Option<&str>,
    kerning: Option<&[u8]>,
) -> Check<Vec<Item>> {
    propose_cached(
        dir,
        svg,
        previous,
        cutout,
        tabular,
        kerning,
        &mut prepare::PageCache::default(),
    )
    .map(|(items, _)| items)
}

pub(super) fn propose_cached(
    dir: &Path,
    svg: &str,
    previous: Option<&[u8]>,
    cutout: Option<&str>,
    tabular: Option<&str>,
    kerning: Option<&[u8]>,
    cache: &mut prepare::PageCache,
) -> Check<(Vec<Item>, edit::Plan)> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    preflight(&source, svg, previous)?;
    let cutout = cutout
        .map(prepare::color)
        .transpose()?
        .or_else(|| source.design.sheet.as_ref().and_then(|s| s.cutout.clone()));
    let change = Change {
        sheet: svg.to_owned(),
        source_sha256: source.fingerprint.clone(),
        before: previous.map(digest),
        cutout,
    };
    let pages = change.pages(dir, &source, cache)?;
    let mut actions: Vec<_> = pages
        .drawings
        .iter()
        .map(|(key, (kind, svg))| match kind {
            Kind::Add => Request::Add(key, svg.as_bytes()),
            Kind::Redraw => Request::Redraw(key, svg.as_bytes()),
            Kind::Detach => Request::Detach(key.parse().unwrap(), svg.as_bytes()),
        })
        .collect();
    actions.extend(
        pages
            .shares
            .iter()
            .map(|(group, extra)| Request::Share(group, extra)),
    );
    if let Some(chars) = tabular {
        actions.push(Request::Tabular(chars));
    }
    edit::capture_plan(
        dir,
        p,
        source,
        &actions,
        kerning,
        vec![Item::Sheet(change)],
        cache,
    )
}

#[cfg(test)]
mod tests;
