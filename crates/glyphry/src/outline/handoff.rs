//! A private, editable handoff. Keep the layered original and store an
//! individual drawing only if the master cannot reproduce its exact bytes.
//! Restoring requires a matching source fingerprint and a fresh build of
//! the same TTF. These checks establish consistency, not authorship.
mod family;
mod restore;
#[cfg(test)]
mod tests;

use super::{composition, lint, prepare, proof, sheet};
use crate::{digest, document::Unique, read};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde::{Deserialize, Deserializer, Serialize};
use serde_json::{Value, json};
use std::{collections::BTreeMap, path::Path};

pub use family::{Axis, pack_family};
pub use restore::{unpack, unpack_with_lint};

type Check<T> = Result<T, String>;
const FORMAT: &str = "glyphry-outline/1";
const WITH_LINT: &str = "glyphry-outline/2";
const FAMILY: &str = "glyphry-masters/1";
/// Supported editable handoffs for single outlines and paired masters.
pub const FORMATS: [&str; 3] = [FORMAT, WITH_LINT, FAMILY];
const LIMIT: usize = 16 * 1024 * 1024;

// JSON fields contain the *original* text, including whitespace, ordering
// and line endings. A change in formatting can invalidate an artist's patch.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Archive {
    format: String,
    source_sha256: String,
    sha256: String,
    project: String,
    outline: String,
    notice: String,
    sheet: Option<String>,
    #[serde(deserialize_with = "files")]
    drawings: BTreeMap<String, String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    lint: Option<Decisions>,
}

// Policy is private by default. Keep a separate digest so a change to
// review notes cannot invalidate a pending artwork edit.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Decisions {
    text: String,
    sha256: String,
}

fn files<'de, D: Deserializer<'de>>(de: D) -> Result<BTreeMap<String, String>, D::Error> {
    Ok(Unique::deserialize(de)?.0)
}

/// Both representations can be reopened with [unpack]. The HTML also
/// carries a specimen of the exact rebuilt font. The public summary
/// omits source files, notice text and font data.
pub struct Package {
    pub report: Value,
    pub html: String,
    pub json: String,
}

fn regular(dir: &Path, name: &str) -> Check<()> {
    if !dir
        .join(name)
        .symlink_metadata()
        .is_ok_and(|m| m.is_file() && m.len() <= LIMIT as u64)
    {
        return Err(format!("expected {name} to be a regular file up to 16 MiB"));
    }
    Ok(())
}

/// Capture the accepted outline project, including any named icons and
/// independent pages. Ignore previous exports, sample labels, guides and
/// files outside the declared source. Never change the artist's folder.
pub fn pack(dir: &Path) -> Check<Package> {
    package(dir, None)
}

/// Include the project's validated lint.json with its private rationale.
/// A recipient must opt in separately to activate these exceptions.
pub fn pack_with_lint(dir: &Path) -> Check<Package> {
    package(dir, Some("lint.json"))
}

fn package(dir: &Path, policy: Option<&str>) -> Check<Package> {
    let Capture { report, data, .. } = capture(dir, &mut prepare::PageCache::default(), policy)?;
    let html = proof::html(include_str!("handoff/board.html"), &data);
    if html.len() > 4 * LIMIT {
        return Err("the handoff specimen exceeds 64 MiB".into());
    }
    let json = data["archive"].as_str().unwrap().to_owned();
    Ok(Package { report, html, json })
}

struct Capture {
    report: Value,
    data: Value,
    font: Vec<u8>,
}

fn capture(dir: &Path, cache: &mut prepare::PageCache, policy: Option<&str>) -> Check<Capture> {
    let mut metadata = None;
    let lint = if let Some(name) = policy {
        let bytes = lint::read_config(dir, name)?
            .ok_or_else(|| format!("missing {name} for --with-lint"))?;
        let (strict, exceptions) = lint::Policy::parse(&bytes)?.settings();
        let sha256 = digest(&bytes);
        metadata = Some(json!({"sha256":sha256,"strict":strict,"exceptions":exceptions}));
        Some(Decisions {
            text: String::from_utf8(bytes).map_err(|_| "expected UTF-8 lint.json")?,
            sha256,
        })
    } else {
        None
    };
    regular(dir, "project.json")?;
    let p: crate::Project = crate::parse(&read(dir, "project.json")?, "project.json")?;
    if p.kind != "outline" {
        return Err("pack needs an outline project with accepted drawings".into());
    }
    regular(dir, p.notice_name())?;
    regular(dir, "outline.json")?;
    let snapshot = proof::Snapshot::load(dir, None, cache)?;
    let source = &snapshot.source;
    if p != crate::parse::<crate::Project>(&source.settings, "project.json")? {
        return Err("conflict: project changed while packing".into());
    }
    let art = &snapshot.glyphs;
    let font = &snapshot.font;
    let d = &source.design;
    let master = source.files.get(sheet::FILE).filter(|_| d.sheet.is_some());
    let groups = sheet::groups(&snapshot, cache)?;
    let mut drawings = BTreeMap::new();
    let mut independent = vec![];
    for row in &groups {
        if row["origin"] == "independent" {
            independent.push(&row["group"]);
        }
        if row["origin"] != "sheet" {
            let file = row["file"].as_str().unwrap();
            drawings.insert(file.to_owned(), source.files[file].clone());
        }
    }
    let payload = Archive {
        format: if lint.is_some() { WITH_LINT } else { FORMAT }.into(),
        lint,
        source_sha256: source.fingerprint.clone(),
        sha256: digest(font),
        project: String::from_utf8(source.settings.clone())
            .map_err(|_| "expected UTF-8 project.json")?,
        outline: String::from_utf8(source.manifest.clone())
            .map_err(|_| "expected UTF-8 outline.json")?,
        notice: snapshot.notice.clone(),
        sheet: master.cloned(),
        drawings,
    };
    let json = serde_json::to_string(&payload).unwrap();
    if json.len() > LIMIT {
        return Err("the editable handoff exceeds 16 MiB".into());
    }
    let forms = composition::proof_forms(font, art.keys().copied(), &d.attachments)?;
    let mut report = json!({
        "family":p.family,"sha256":payload.sha256,"source_sha256":payload.source_sha256,
        "notice":p.notice_name(),"notice_sha256":p.notice_sha256,"draft":p.draft,
        "groups":groups.len(),"characters":art.len(),"independent":independent,
        "sheet":master.is_some(),"regenerated":groups.len()-payload.drawings.len(),
        "icons":d.icon_names.len(),"pairs":d.kern.as_ref().map_or(0,|k|k.0.len())
    });
    let mut data = json!({
        "family":p.family,"sha256":payload.sha256,"source_sha256":payload.source_sha256,
        "notice":payload.notice,"draft":p.draft,"tabular":p.tabular,"space":d.space,
        "pair_count":report["pairs"],"coverage":art.keys().collect::<String>(),
        "forms":forms,"groups":groups,"archive":json,"font":STANDARD.encode(font)
    });
    if let (Some(name), Some(info)) = (policy, metadata) {
        let latest =
            lint::read_config(dir, name)?.ok_or("conflict: lint policy removed while packing")?;
        if info["sha256"] != digest(&latest) {
            return Err("conflict: lint policy changed while packing".into());
        }
        report["lint"] = info.clone();
        data["lint"] = info;
    }
    snapshot.confirm(dir)?;
    Ok(Capture {
        report,
        data,
        font: snapshot.font,
    })
}
