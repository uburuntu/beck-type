//! Build and revise editable pixel and outline fonts.
//!
//! Use [init] to start a private grid project and [studio::page] for a local
//! editor. [propose] captures a single drawing. Serialize that proposal with
//! serde_json and pass it to [apply] against the current directory.
//! Use [outline::init] to start a display face from SVG artwork and
//! [outline::propose] to redraw one source. [revision::preview] checks the
//! proposed TTF without writing it. [build] also handles families and repairs.
//! [web::export] builds a WOFF2 kit.
//!
//! All writes are local. Font compilation uses an isolated Python with
//! FontTools. The wheel sets GLYPHRY_PYTHON to its interpreter. A native
//! invocation defaults to python3 on PATH. Web exports also use Brotli and uharfbuzz. [doctor]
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
pub mod family;
pub mod grid;
pub mod label;
pub mod marks;
pub mod outline;
mod path;
pub mod proof;
mod raster;
pub mod repair;
pub mod revision;
pub use revision::apply;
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

/// Read a Unicode scalar written as U+ and four to six hexadecimal
/// digits. Useful for private-use characters without a keyboard key.
pub fn parse_codepoint(value: &str) -> Result<char, String> {
    value
        .strip_prefix("U+")
        .or_else(|| value.strip_prefix("u+"))
        .filter(|s| (4..=6).contains(&s.len()) && s.bytes().all(|c| c.is_ascii_hexdigit()))
        .and_then(|s| u32::from_str_radix(s, 16).ok())
        .and_then(char::from_u32)
        .ok_or_else(|| "expected one Unicode scalar such as U+E120 (4 to 6 hex digits)".into())
}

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
    // Keep doctor and the compiler in the same environment, including
    // when uv links the tool into a different directory on PATH.
    let interpreter = match std::env::var_os("GLYPHRY_PYTHON") {
        Some(exe) if Path::new(&exe).is_absolute() => exe,
        Some(_) => return Err("GLYPHRY_PYTHON must be an absolute interpreter path".into()),
        None => "python3".into(),
    };
    let mut child = Command::new(interpreter)
        .args(["-I", "-c", script])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|_| "cannot run Python. Check GLYPHRY_PYTHON or install python3")?;
    let written = child.stdin.take().unwrap().write_all(input);
    let output = child
        .wait_with_output()
        .map_err(|_| "compiler interrupted")?;
    if written.is_err() || !output.status.success() {
        return Err(
            "font serialization failed. Check the compiler environment with glyphry doctor".into(),
        );
    }
    Ok(output.stdout)
}

#[derive(Clone, Deserialize, PartialEq, Eq)]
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
impl Project {
    fn notice_name(&self) -> &'static str {
        if self.draft && matches!(self.kind.as_str(), "grid" | "family" | "outline") {
            "RIGHTS.txt"
        } else {
            "OFL.txt"
        }
    }
}

fn project(dir: &Path) -> Result<Project, String> {
    let p: Project = parse(&read(dir, "project.json")?, "project.json")?;
    if !valid_family(&p.family) || p.required.is_empty() {
        return Err("expected ASCII family name and required characters".into());
    }
    let notice = read(dir, p.notice_name())?;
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
/// Inspect a single label with automatic paragraph direction. For typed
/// output or a language override, use [label::inspect].
pub fn inspect(bytes: &[u8], text: &str) -> Result<Value, String> {
    Ok(json!(label::inspect(
        bytes,
        text,
        label::Options::default()
    )?))
}

// Check the intended character, even when id belongs to a donor. A mark
// may legitimately have no advance. A spacing letter copied from it may not.
fn check_advance(c: char, advance: Option<u16>) -> Result<u16, String> {
    use unicode_properties::{GeneralCategory, UnicodeGeneralCategory};
    let advance = advance.ok_or_else(|| format!("missing advance for U+{:04X}", c as u32))?;
    if advance == 0
        && !matches!(
            c.general_category(),
            GeneralCategory::NonspacingMark | GeneralCategory::EnclosingMark
        )
    {
        return Err(format!(
            "expected a positive advance for U+{:04X}",
            c as u32
        ));
    }
    Ok(advance)
}

fn check_ink(c: char, has_ink: bool) -> Result<(), String> {
    if has_ink == c.is_whitespace() {
        let expected = if has_ink {
            "a blank space"
        } else {
            "a nonempty outline"
        };
        return Err(format!("expected {expected} for U+{:04X}", c as u32));
    }
    Ok(())
}

fn check_glyph(
    face: &ttf_parser::Face<'_>,
    c: char,
    id: ttf_parser::GlyphId,
) -> Result<u16, String> {
    if id.0 == 0 {
        return Err(format!("missing or unusable U+{:04X}", c as u32));
    }
    let has_ink = face
        .glyph_bounding_box(id)
        .is_some_and(|b| b.x_min < b.x_max && b.y_min < b.y_max);
    check_ink(c, has_ink)?;
    check_advance(c, face.glyph_hor_advance(id))
}

impl Project {
    fn check(&self, bytes: &[u8]) -> Result<(), String> {
        let face = ttf_parser::Face::parse(bytes, 0).map_err(|_| "invalid TTF")?;
        let mut width = None;
        for c in self.required.chars().chain(self.tabular.chars()) {
            let id = face
                .glyph_index(c)
                .ok_or_else(|| format!("missing or unusable U+{:04X}", c as u32))?;
            let advance = check_glyph(&face, c, id)?;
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

// Outline additions can replace project.json. Also hold the project's
// unchanged notice across every rename and any rollback. External editors
// need not honor these locks.
struct Writer(fs::File, Option<fs::File>);

impl Drop for Writer {
    fn drop(&mut self) {
        // Between fork and exec, an unrelated child of a multithreaded
        // host can briefly own another descriptor for this open file.
        // Closing just ours need not release the lock in time for the
        // next SDK call. Release it explicitly at the end of our scope.
        let _ = self.0.unlock();
        if let Some(notice) = &self.1 {
            let _ = notice.unlock();
        }
    }
}

fn writer(dir: &Path) -> Result<Writer, String> {
    let file = fs::File::open(dir.join("project.json")).map_err(|_| "cannot read project.json")?;
    file.try_lock()
        .map_err(|_| "cannot lock project.json, check for another writer")?;
    let mut guard = Writer(file, None);
    let p: Project = parse(&read(dir, "project.json")?, "project.json")?;
    if p.kind == "outline" {
        let notice = fs::File::open(dir.join(p.notice_name()))
            .map_err(|_| format!("cannot read {}", p.notice_name()))?;
        notice
            .try_lock()
            .map_err(|_| "cannot lock outline project, check for another writer")?;
        guard.1 = Some(notice);
    }
    Ok(guard)
}

/// Build beside the sources. A failed check leaves the previous TTF in place.
pub fn build(dir: &Path) -> Result<Value, String> {
    let _guard = writer(dir)?;
    let p = project(dir)?;
    let bytes = match p.kind.as_str() {
        "family" => return family::build(dir, &p),
        "outline" => return outline::build(dir, &p),
        "grid" => p.grid(&Document::load(&read(dir, "art.json")?)?.art)?,
        "repair" => repair::current(dir, &p)?,
        _ => return Err("expected grid, family, outline or repair".into()),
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
/// Start a private grid project. The only initial character is space.
pub fn init(dir: &Path, family: &str) -> Result<Value, String> {
    start(dir, family, None)
}

fn start(dir: &Path, family: &str, draft: Option<family::Draft>) -> Result<Value, String> {
    let kind = if draft.is_some() { "family" } else { "grid" };
    start_with(dir, family, kind, |stage| {
        let (source, art, readme, next) = if let Some(draft) = draft {
            write(
                stage,
                "changes.json",
                &serde_json::to_vec_pretty(&draft.changes).unwrap(),
            )?;
            (
                "family.json",
                draft.source,
                draft.readme,
                "Follow README.md to preview the A in changes.json for every style",
            )
        } else {
            (
                "art.json",
                json!({" ":vec!["...";16]}),
                include_str!("DRAFT.md").to_owned(),
                "Draw in tile.json, then follow README.md",
            )
        };
        write(stage, source, &serde_json::to_vec_pretty(&art).unwrap())?;
        write(
            stage,
            "tile.json",
            &serde_json::to_vec_pretty(&vec!["........"; 16]).unwrap(),
        )?;
        write(stage, "README.md", readme.as_bytes())?;
        Ok(next)
    })
}

const DRAFT_NOTICE: &[u8] =
    b"Private design draft. Ownership and permission for distribution have not been established.\n";
const DRAFT_COPYRIGHT: &str = "Private draft. Rights unverified.";

fn start_with(
    dir: &Path,
    family: &str,
    kind: &str,
    seed: impl FnOnce(&Path) -> Result<&'static str, String>,
) -> Result<Value, String> {
    start_project(dir, family, |stage| {
        let rights = DRAFT_NOTICE;
        let project = json!({"family":family,"kind":kind,"required":" ","tabular":"","draft":true,"copyright":DRAFT_COPYRIGHT,"notice_sha256":digest(rights)});
        write(stage, "RIGHTS.txt", rights)?;
        write(
            stage,
            "project.json",
            &serde_json::to_vec_pretty(&project).unwrap(),
        )?;
        seed(stage)
    })
}

fn start_project(
    dir: &Path,
    family: &str,
    seed: impl FnOnce(&Path) -> Result<&'static str, String>,
) -> Result<Value, String> {
    if !valid_family(family) {
        return Err("use 1–50 ASCII letters, digits and spaces; Base is reserved".into());
    }
    let fresh = || match dir.symlink_metadata() {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(()),
        _ => Err("choose a new directory"),
    };
    fresh()?;
    let parent = dir
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let stage = tempfile::tempdir_in(parent).map_err(|_| "cannot stage in project parent")?;
    let next = seed(stage.path())?;
    fresh()?;
    std::fs::rename(stage.path(), dir).map_err(|_| "cannot create project")?;
    Ok(json!({"family":family,"next":next}))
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
        "interpreter":if std::env::var_os("GLYPHRY_PYTHON").is_some() { "GLYPHRY_PYTHON -I" } else { "python3 -I" },
        "native":["init","studio","show","inspect TTF","proof TTF","paths TTF","compare TTF","compare-text TTF"]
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
        // Keep another descriptor alive past the end of the write.
        #[cfg(unix)]
        let _during_spawn = guard.0.try_clone().unwrap();
        assert!(apply(&dir, &data).unwrap_err().contains("lock"));
        assert!(build(&dir).unwrap_err().contains("lock"));
        drop(guard);
        assert!(apply(&dir, &data).unwrap_err().contains("invalid U+0041"));
        assert_eq!(original, read(&dir, "art.json").unwrap());
    }
}
