//! Build and revise editable pixel fonts. See the arcade projects for examples.
pub mod grid;
pub mod repair;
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
        return Err("font serialization failed; check python3 -I and fontTools==4.61.1".into());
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
}

fn project(dir: &Path) -> Result<Project, String> {
    let p: Project = parse(&read(dir, "project.json")?, "project.json")?;
    if p.family.trim().is_empty()
        || p.family.len() > 50
        || !p
            .family
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b' ')
        || p.required.is_empty()
    {
        return Err("expected ASCII family name and required characters".into());
    }
    let notice = read(dir, "OFL.txt")?;
    if p.notice_sha256.is_empty() || digest(&notice) != p.notice_sha256 {
        return Err("check OFL.txt against notice_sha256".into());
    }
    Ok(p)
}

/// Return direct mapping gaps and the actual shaped run (including .notdef).
pub fn inspect(bytes: &[u8], text: &str) -> Result<Value, String> {
    let fingerprint = digest(bytes);
    let decoded;
    let bytes = if bytes.starts_with(b"wOF2") {
        decoded = web::decode(bytes)?;
        decoded.as_slice()
    } else {
        bytes
    };
    let face = rustybuzz::Face::from_slice(bytes, 0).ok_or("invalid sfnt font")?;
    let mut buf = rustybuzz::UnicodeBuffer::new();
    buf.push_str(text);
    buf.guess_segment_properties();
    let run = rustybuzz::shape(&face, &[], buf);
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

/// Build beside the sources. A failed check leaves the previous TTF in place.
pub fn build(dir: &Path) -> Result<Value, String> {
    let p = project(dir)?;
    let bytes = match p.kind.as_str() {
        "grid" => p.grid(&parse(&read(dir, "art.json")?, "art.json")?)?,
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
    if name.eq_ignore_ascii_case("base.ttf") {
        return Err("reserved name Base".into());
    }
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
pub fn propose(dir: &Path, target: char, rows: &[u8]) -> Result<Patch, String> {
    let art: grid::Art = parse(&read(dir, "art.json")?, "art.json")?;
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
    let p = project(dir)?;
    let snapshot = read(dir, "art.json")?;
    let mut art: grid::Art = parse(&snapshot, "art.json")?;
    if art.get(&patch.target) != patch.before.as_ref()
        || (art.contains_key(&patch.target)
            && Some(grid::resolve(&art, patch.target)?) != patch.resolved.as_deref())
    {
        return Err("conflict: target changed since proposal".into());
    }
    let old = art.clone();
    art.insert(patch.target, grid::Drawing::Rows(patch.after));
    for &c in old.keys() {
        let a = grid::resolve(&old, c)?;
        let b = grid::resolve(&art, c)?;
        if c != patch.target && a != b {
            return Err(format!("edit would change linked U+{:04X}", c as u32));
        }
        if a.first().map(String::len) != b.first().map(String::len) {
            return Err("edit would change advance".into());
        }
    }
    let font = p.grid(&art)?;
    let mut revised = serde_json::to_vec_pretty(&art).unwrap();
    revised.push(b'\n');
    if read(dir, "art.json")? != snapshot {
        return Err("conflict: project changed during build".into());
    }
    let name = format!("{}.ttf", p.family.replace(' ', ""));
    if name.eq_ignore_ascii_case("base.ttf") {
        return Err("reserved name Base".into());
    }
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
