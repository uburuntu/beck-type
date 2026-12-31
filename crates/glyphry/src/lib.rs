//! Build and revise editable pixel fonts.
//!
//! Use [init] to start a private grid project and [studio::page] for a local
//! editor. [propose] captures a single drawing. Serialize that proposal with
//! serde_json and pass it to [apply] against the current directory.
//! [build] handles grid and repair projects. [web::export] builds a WOFF2 kit.
//!
//! All writes are local. Font compilation uses an isolated python3 on PATH
//! with FontTools. Web exports also use Brotli and uharfbuzz. [doctor]
//! checks the installed versions. Inspection of TTFs uses Rust only.
//!
//! ```
//! use glyphry::{compare, inspect};
//! let original = include_bytes!("../../../arcade/pip/PipOrchard.ttf");
//! let revised = include_bytes!("../../../arcade/pip/revised.ttf");
//! let report = compare::fonts(original, revised).unwrap();
//! assert_eq!(report.unchanged, 166);
//! assert!(report.changes.metrics.is_empty());
//! let result = inspect(revised, "Але\u{308}на").unwrap();
//! assert_eq!(result["shaped_missing"], false);
//! ```
mod document;
use document::Document;
pub mod compare;
pub mod grid;
pub mod proof;
pub mod repair;
pub mod studio;
pub mod web;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs,
    io::Write,
    path::Path,
    process::{Command, Stdio},
};
pub const VERSION: &str = env!("CARGO_PKG_VERSION");

fn digest(data: &[u8]) -> String {
    Sha256::digest(data)
        .map(|b| format!("{b:02x}"))
        .as_slice()
        .concat()
}
fn read(dir: &Path, name: &str) -> Result<Vec<u8>, String> {
    fs::read(dir.join(name)).map_err(|_| format!("cannot read {name}"))
}
fn parse<T: serde::de::DeserializeOwned>(bytes: &[u8], name: &str) -> Result<T, String> {
    serde_json::from_slice(bytes)
        .map_err(|e| format!("invalid {name} line {} column {}", e.line(), e.column()))
}
fn write(dir: &Path, name: &str, bytes: &[u8]) -> Result<(), String> {
    let mut temp =
        tempfile::NamedTempFile::new_in(dir).map_err(|_| "cannot create temporary file")?;
    temp.write_all(bytes).map_err(|_| "write failed")?;
    temp.persist(dir.join(name))
        .map_err(|_| format!("cannot replace {name}"))?;
    Ok(())
}

fn python(script: &str, input: &[u8]) -> Result<Vec<u8>, String> {
    let mut child = Command::new("python3")
        .args(["-I", "-c", script])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|_| "install python3")?;
    let written = child.stdin.take().unwrap().write_all(input);
    let output = child
        .wait_with_output()
        .map_err(|_| "compiler interrupted")?;
    if written.is_err() || !output.status.success() {
        return Err("font serialization failed; check python3 -I with locked FontTools (uv sync --locked, activate .venv)".into());
    }
    Ok(output.stdout)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Project {
    family: String,
    kind: String,
    required: String,
    #[serde(default)]
    tabular: String,
    #[serde(default)]
    copyright: String,
    #[serde(default)]
    notice_sha256: String,
    #[serde(default)]
    draft: bool,
}

fn valid_family(name: &str) -> bool {
    !name.trim().is_empty()
        && name.len() <= 50
        && !name.replace(' ', "").eq_ignore_ascii_case("base")
        && name.bytes().all(|b| b.is_ascii_alphanumeric() || b == b' ')
}
fn project(dir: &Path) -> Result<Project, String> {
    let p: Project = parse(&read(dir, "project.json")?, "project.json")?;
    if !valid_family(&p.family) || p.required.is_empty() {
        return Err("expected ASCII family name and required characters".into());
    }
    let notice = if p.draft && p.kind == "grid" {
        read(dir, "RIGHTS.txt")?
    } else {
        read(dir, "OFL.txt")?
    };
    if p.notice_sha256.is_empty() || digest(&notice) != p.notice_sha256 {
        return Err("check OFL.txt or draft RIGHTS.txt against notice_sha256".into());
    }
    Ok(p)
}

fn sfnt(bytes: &[u8]) -> Result<std::borrow::Cow<'_, [u8]>, String> {
    if bytes.starts_with(b"wOF2") {
        return web::decode(bytes).map(std::borrow::Cow::Owned);
    }
    Ok(std::borrow::Cow::Borrowed(bytes))
}
fn shape(face: &rustybuzz::Face<'_>, text: &str) -> rustybuzz::GlyphBuffer {
    let mut buf = rustybuzz::UnicodeBuffer::new();
    buf.push_str(text);
    buf.guess_segment_properties();
    rustybuzz::shape(face, &[], buf)
}
/// Return direct mapping gaps and the actual shaped run (including .notdef).
pub fn inspect(bytes: &[u8], text: &str) -> Result<Value, String> {
    let fingerprint = digest(bytes);
    let bytes = sfnt(bytes)?;
    let face = rustybuzz::Face::from_slice(&bytes, 0).ok_or("invalid sfnt font")?;
    let run = shape(&face, text);
    let missing: Vec<_> = text
        .chars()
        .filter(|&c| face.glyph_index(c).is_none())
        .map(|c| format!("U+{:04X}", c as u32))
        .collect();
    let glyphs: Vec<_> = run
        .glyph_infos()
        .iter()
        .zip(run.glyph_positions())
        .map(|(g, p)| json!({"id":g.glyph_id,"byte":g.cluster,"advance":p.x_advance}))
        .collect();
    Ok(
        json!({"sha256":fingerprint,"missing_direct":missing,"glyphs":glyphs,"shaped_missing":run.glyph_infos().iter().any(|g|g.glyph_id==0),"upem":face.units_per_em()}),
    )
}
impl Project {
    fn check(&self, bytes: &[u8]) -> Result<(), String> {
        let face = ttf_parser::Face::parse(bytes, 0).map_err(|_| "invalid TTF")?;
        let mut width = None;
        for c in self.required.chars().chain(self.tabular.chars()) {
            let fail = || format!("missing or unusable U+{:04X}", c as u32);
            let id = face.glyph_index(c).ok_or_else(fail)?;
            let advance = face
                .glyph_hor_advance(id)
                .filter(|a| *a > 0)
                .ok_or_else(fail)?;
            if id.0 == 0 || (!c.is_whitespace() && face.glyph_bounding_box(id).is_none()) {
                return Err(fail());
            }
            if self.tabular.contains(c) && *width.get_or_insert(advance) != advance {
                return Err("unequal tabular advances".into());
            }
        }
        Ok(())
    }
    fn grid(&self, art: &grid::Art) -> Result<Vec<u8>, String> {
        if self.kind != "grid" || self.copyright.is_empty() {
            return Err("expected grid project with copyright".into());
        }
        let bytes = grid::compile(art, &self.family, &self.copyright)?;
        self.check(&bytes)?;
        Ok(bytes)
    }
}

// Lock a stable project file, not art.json which is replaced by rename.
// This coordinates CLI and SDK writers. External editors need not honor it.
fn writer(dir: &Path) -> Result<fs::File, String> {
    let file = fs::File::open(dir.join("project.json")).map_err(|_| "cannot read project.json")?;
    file.try_lock()
        .map_err(|_| "cannot lock project.json, check for another writer")?;
    Ok(file)
}

/// Build beside the sources. A failed check leaves the previous TTF in place.
pub fn build(dir: &Path) -> Result<Value, String> {
    let _guard = writer(dir)?;
    let p = project(dir)?;
    let bytes = match p.kind.as_str() {
        "grid" => p.grid(&Document::load(&read(dir, "art.json")?)?.art)?,
        "repair" => repair::build(
            &read(dir, "base.ttf")?,
            &p.family,
            std::str::from_utf8(&read(dir, "additions.json")?)
                .map_err(|_| "invalid additions.json")?,
        )?,
        _ => return Err("expected grid or repair".into()),
    };
    p.check(&bytes)?;
    let name = format!("{}.ttf", p.family.replace(' ', ""));
    write(dir, &name, &bytes)?;
    Ok(json!({"file":name,"sha256":digest(&bytes),"bytes":bytes.len()}))
}

/// A conditional edit. Capture the target before making any changes.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Patch {
    pub target: char,
    pub before: Option<grid::Drawing>,
    pub resolved: Option<Vec<String>>,
    pub after: Vec<String>,
}
/// Prepare a conditional addition or redraw from a JSON array of rows.
/// Validation against the current project and font compilation happen in [apply].
pub fn propose(dir: &Path, target: char, rows: &[u8]) -> Result<Patch, String> {
    let art: grid::Art = Document::load(&read(dir, "art.json")?)?.art;
    Ok(Patch {
        target,
        before: art.get(&target).cloned(),
        resolved: art
            .contains_key(&target)
            .then(|| grid::resolve(&art, target).map(Vec::from))
            .transpose()?,
        after: parse(rows, "alternate drawing")?,
    })
}
/// Apply against the latest artwork, keeping every other resolved drawing fixed.
pub fn apply(dir: &Path, data: &[u8]) -> Result<Value, String> {
    let patch: Patch = parse(data, "patch")?;
    let _guard = writer(dir)?;
    let p = project(dir)?;
    let snapshot = read(dir, "art.json")?;
    let document = Document::load(&snapshot)?;
    let art = &document.art;
    if art.get(&patch.target) != patch.before.as_ref()
        || (art.contains_key(&patch.target)
            && Some(grid::resolve(art, patch.target)?) != patch.resolved.as_deref())
    {
        return Err("conflict: target changed since proposal".into());
    }
    let old = art;
    let mut art = old.clone();
    art.insert(patch.target, grid::Drawing::Rows(patch.after));
    for &c in old.keys() {
        let a = grid::resolve(old, c)?;
        let b = grid::resolve(&art, c)?;
        if c != patch.target && a != b {
            return Err(format!("edit would change linked U+{:04X}", c as u32));
        }
        if a.first().map(String::len) != b.first().map(String::len) {
            return Err("edit would change advance".into());
        }
    }
    let font = p.grid(&art)?;
    let revised = document.replace(patch.target, &art[&patch.target]);
    if Document::load(&revised)?.art != art {
        return Err("failed to preserve artwork".into());
    }
    if read(dir, "art.json")? != snapshot {
        return Err("conflict: project changed during build".into());
    }
    let name = format!("{}.ttf", p.family.replace(' ', ""));
    write(dir, "art.json", &revised)?;
    if let Err(e) = write(dir, &name, &font) {
        if read(dir, "art.json")? == revised {
            write(dir, "art.json", &snapshot)?;
        }
        return Err(e);
    }
    Ok(
        json!({"source_sha256":digest(&revised),"file":name,"sha256":digest(&font),"protected":art.len()-1}),
    )
}

/// Start a private grid project. The only initial character is space.
pub fn init(dir: &Path, family: &str) -> Result<Value, String> {
    if !valid_family(family) {
        return Err("use 1–50 ASCII letters, digits and spaces; Base is reserved".into());
    }
    if dir.exists() {
        return Err("choose a new directory".into());
    }
    let parent = dir
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let stage = tempfile::tempdir_in(parent).map_err(|_| "cannot stage in project parent")?;
    let rights=b"Private design draft. Ownership and permission for distribution have not been established.\n";
    let project = json!({"family":family,"kind":"grid","required":" ","tabular":"","draft":true,"copyright":"Private draft. Rights unverified.","notice_sha256":digest(rights)});
    let rows = vec!["........"; 16];
    let art = json!({" ":vec!["...";16]});
    for (name, bytes) in [
        ("RIGHTS.txt", rights.as_slice()),
        (
            "project.json",
            &serde_json::to_vec_pretty(&project).unwrap(),
        ),
        ("art.json", &serde_json::to_vec_pretty(&art).unwrap()),
        ("tile.json", &serde_json::to_vec_pretty(&rows).unwrap()),
        ("README.md", include_bytes!("DRAFT.md").as_slice()),
    ] {
        write(stage.path(), name, bytes)?;
    }
    std::fs::rename(stage.path(), dir).map_err(|_| "cannot create project")?;
    Ok(json!({"family":family,"next":"Draw in tile.json, then follow README.md"}))
}

/// Probe the same isolated interpreter used by the compiler. Inspection
/// and proof of TTF input are native and need no Python modules.
pub fn doctor() -> Value {
    let installed = python(include_str!("doctor.py"), &[])
        .ok()
        .and_then(|bytes| serde_json::from_slice::<Value>(&bytes).ok())
        .unwrap_or(Value::Null);
    let grid = installed["fonttools"] == "4.61.1";
    let web = grid && installed["brotli"] == "1.2.1" && installed["uharfbuzz"] == "0.55.0";
    json!({
        "protocol":1,
        "installed":installed,
        "summary":if web{"Ready for TTF and web"}else if grid{"Ready for TTF. Web dependencies differ or are missing."}else{"Native commands available. Check FontTools before building."},
        "matches_pins":{"ttf":grid,"web":web},
        "setup":["python3 -m venv .glyphry-env",". .glyphry-env/bin/activate","python3 -m pip install fonttools==4.61.1 brotli==1.2.1 uharfbuzz==0.55.0"],
        "interpreter":"python3 -I",
        "native":["init","studio","show","inspect TTF","proof TTF","compare TTF"]
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn concurrent_writers_cannot_replace_the_source() {
        let parent = tempfile::tempdir().unwrap();
        let dir = parent.path().join("sample");
        init(&dir, "Sample").unwrap();
        let original = read(&dir, "art.json").unwrap();
        let pending = propose(&dir, 'A', &read(&dir, "tile.json").unwrap()).unwrap();
        let data = serde_json::to_vec(&pending).unwrap();
        let guard = writer(&dir).unwrap();
        assert!(apply(&dir, &data).unwrap_err().contains("lock"));
        assert!(build(&dir).unwrap_err().contains("lock"));
        drop(guard);
        assert!(apply(&dir, &data).unwrap_err().contains("invalid U+0041"));
        assert_eq!(original, read(&dir, "art.json").unwrap());
    }
}
