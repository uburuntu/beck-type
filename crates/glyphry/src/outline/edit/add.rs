//! New pages become required coverage on acceptance. Only the new letters
//! can join the tabular set. Keep all earlier artwork and settings intact.
use super::{Project, Source, detach::available, manifest};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

/// A new SVG page for one or more previously unmapped characters.
#[derive(Serialize, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Addition {
    pub family: String,
    pub source_sha256: String,
    pub add: String,
    pub file: String,
    pub svg: String,
    /// The subset that must have the project's common fixed advance.
    pub tabular: String,
}

fn first(group: &str) -> Result<char, String> {
    group
        .chars()
        .next()
        .ok_or_else(|| "expected a character to add".into())
}

impl Addition {
    pub(super) fn new(
        dir: &Path,
        p: &Project,
        source: &Source,
        group: &str,
        svg: &str,
        tabular: &str,
    ) -> Result<Self, String> {
        Ok(Self {
            family: p.family.clone(),
            source_sha256: source.fingerprint.clone(),
            add: group.into(),
            file: available(dir, first(group)?)?,
            svg: svg.into(),
            tabular: group.chars().filter(|&c| tabular.contains(c)).collect(),
        })
    }

    pub(super) fn check(&self, dir: &Path, p: &Project, source: &Source) -> Result<(), String> {
        if self.family != p.family || self.source_sha256 != source.fingerprint {
            return Err("conflict: the project changed. Propose the new drawing again".into());
        }
        check_new(source, &self.add, &self.tabular)?;
        if self.file != available(dir, first(&self.add)?)? {
            return Err("conflict: destination for the new drawing changed. Propose again".into());
        }
        Ok(())
    }
}

/// Append new characters to a drawing without copying the page. The
/// previous group remains an exact prefix, in the artist's order.
#[derive(Serialize, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Share {
    pub family: String,
    pub source_sha256: String,
    pub share: String,
    pub extra: String,
    pub tabular: String,
}

impl Share {
    pub(super) fn check(&self, p: &Project, source: &Source) -> Result<(), String> {
        if self.family != p.family || self.source_sha256 != source.fingerprint {
            return Err("conflict: the project changed. Check the shared drawing again".into());
        }
        if !source.design.drawings.0.contains_key(&self.share) {
            return Err(format!(
                "use an exact existing group for --share, check {:?}",
                self.share
            ));
        }
        if self
            .share
            .chars()
            .any(|c| source.design.icon_names.contains_key(&c))
        {
            return Err("keep a separate page for each named icon".into());
        }
        check_new(source, &self.extra, &self.tabular)
    }

    // Spacing compares a pending extension to its old drawing, even
    // when the same revision redraws the donor. No file is written.
    pub(in crate::outline) fn baseline(
        &self,
        dir: &Path,
        p: &Project,
        source: &Source,
    ) -> Result<Addition, String> {
        self.check(p, source)?;
        let file = &source.design.drawings.0[&self.share];
        Addition::new(
            dir,
            p,
            source,
            &self.extra,
            &source.files[file],
            &self.tabular,
        )
    }
}

fn check_new(source: &Source, new: &str, tabular: &str) -> Result<(), String> {
    first(new)?;
    for c in new.chars() {
        if c.is_control() || !crate::label::visible(c) {
            return Err(format!("add a visible character, check U+{:04X}", c as u32));
        }
        if let Some(key) = source.design.drawings.0.keys().find(|k| k.contains(c)) {
            return Err(format!(
                "U+{:04X} already belongs to {key:?}. Use redraw to edit that drawing",
                c as u32
            ));
        }
    }
    let mut seen = BTreeSet::new();
    if tabular.chars().any(|c| !new.contains(c) || !seen.insert(c)) {
        return Err("choose tabular characters from this addition only".into());
    }
    Ok(())
}

// Splice only the extra scalars into the original JSON strings. Leave
// escapes and whitespace alone, including an absent optional tabular key.
pub(super) fn extend(
    raw: &[u8],
    p: &mut Project,
    pages: &BTreeMap<&str, &str>,
) -> Result<Vec<u8>, String> {
    let text = std::str::from_utf8(raw).map_err(|_| "expected UTF-8 project.json")?;
    let fields = manifest::object(text)?;
    let mut edits = Vec::new();
    for (name, target) in [("required", &mut p.required), ("tabular", &mut p.tabular)] {
        let mut extra = String::new();
        let mut seen: BTreeSet<char> = target.chars().collect();
        for (required, fixed) in pages {
            let group = if name == "required" { required } else { fixed };
            extra.extend(group.chars().filter(|&c| seen.insert(c)));
        }
        if extra.is_empty() {
            continue;
        }
        target.push_str(&extra);
        let literal = serde_json::to_string(&extra).unwrap();
        if let Some(previous) = fields.get(name) {
            let end = manifest::start(text, previous) + previous.get().len() - 1;
            edits.push((end, literal[1..literal.len() - 1].to_string()));
        } else {
            let end = fields
                .values()
                .map(|value| manifest::start(text, value) + value.get().len())
                .max()
                .ok_or("empty project.json")?;
            let pad = if text.contains("\r\n") {
                "\r\n  "
            } else if text.contains('\n') {
                "\n  "
            } else {
                " "
            };
            edits.push((end, format!(",{pad}\"{name}\": {literal}")));
        }
    }
    let mut out = text.to_string();
    edits.sort_unstable_by_key(|(i, _)| *i);
    for (i, s) in edits.into_iter().rev() {
        out.insert_str(i, &s);
    }
    if crate::parse::<Project>(out.as_bytes(), "project.json")? != *p {
        return Err("new coverage did not preserve project settings".into());
    }
    Ok(out.into_bytes())
}
