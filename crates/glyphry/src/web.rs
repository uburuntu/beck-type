//! A single browser face from pinned OFL inputs.
use super::{digest, parse, python, read, write};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{collections::BTreeSet, path::Path};
use ttf_parser::Face;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Recipe {
    family: String,
    source_sha256: String,
    notice_sha256: String,
    ranges: Vec<[u32; 2]>,
    required: String,
    #[serde(default, deserialize_with = "explicit")]
    layout: Option<String>,
}

// An omitted option preserves the legacy recipe. Explicit null is not a profile.
fn explicit<'de, D: serde::Deserializer<'de>>(d: D) -> Result<Option<String>, D::Error> {
    String::deserialize(d).map(Some)
}

fn feature_tags(face: &Face<'_>) -> BTreeSet<String> {
    [face.tables().gsub, face.tables().gpos]
        .into_iter()
        .flatten()
        .flat_map(|table| table.features)
        .map(|feature| feature.tag.to_string())
        .collect()
}

// Compact profiles adjust the locked FontTools defaults. Include any feature
// explicitly required by a script's default or named language system.
fn layout_filter(face: &Face<'_>, profile: Option<&str>) -> Result<Value, String> {
    let exclude = match profile {
        None | Some("all") => return Ok(Value::Null),
        Some("code") => &[][..],
        Some("text") => &["calt"][..],
        _ => return Err("expected layout all, text or code".into()),
    };
    let mut include = BTreeSet::from(["zero".to_owned()]);
    for table in [face.tables().gsub, face.tables().gpos]
        .into_iter()
        .flatten()
    {
        for script in table.scripts {
            for lang in script.default_language.into_iter().chain(script.languages) {
                if let Some(index) = lang.required_feature {
                    let feature = table
                        .features
                        .get(index)
                        .ok_or("invalid required feature")?;
                    include.insert(feature.tag.to_string());
                }
            }
        }
    }
    if exclude.iter().any(|tag| include.contains(*tag)) {
        return Err("source requires calt, choose layout code or all".into());
    }
    Ok(json!({"include": include, "exclude": exclude}))
}

pub(crate) fn decode(bytes: &[u8]) -> Result<Vec<u8>, String> {
    python(
        "from fontTools.ttLib.woff2 import decompress\nimport sys,io\nout=io.BytesIO()\ndecompress(io.BytesIO(sys.stdin.buffer.read()),out)\nsys.stdout.buffer.write(out.getvalue())",
        bytes,
    )
}

pub(crate) fn codes(face: &Face) -> Result<BTreeSet<u32>, String> {
    let mut all = BTreeSet::new();
    for table in face
        .tables()
        .cmap
        .ok_or("missing cmap")?
        .subtables
        .into_iter()
        .filter(|t| t.is_unicode())
    {
        table.codepoints(|cp| {
            if char::from_u32(cp)
                .and_then(|c| face.glyph_index(c))
                .is_some()
            {
                all.insert(cp);
            }
        });
    }
    Ok(all)
}

fn ranges(set: &BTreeSet<u32>) -> String {
    let mut it = set.iter().copied().peekable();
    let mut out = vec![];
    while let Some(first) = it.next() {
        let mut last = first;
        while it.next_if_eq(&(last + 1)).is_some() {
            last += 1
        }
        out.push(if last == first {
            format!("U+{first:04X}")
        } else {
            format!("U+{first:04X}-{last:04X}")
        });
    }
    out.join(", ")
}

/// Read base.ttf, OFL.txt and a JSON recipe. Stage the complete kit before
/// creating a new destination directory. Existing directories are left alone.
/// Optional `layout` selects all features (`all`, the default), FontTools
/// defaults plus `zero` (`code`), or the latter without `calt` (`text`).
/// Explicit profiles report the delivered and omitted GSUB/GPOS feature tags.
pub fn export(recipe: &Path, dest: &Path) -> Result<Value, String> {
    let dir = recipe.parent().ok_or("expected a recipe file")?;
    let data = std::fs::read(recipe).map_err(|_| "cannot read web recipe")?;
    let r: Recipe = parse(&data, "web recipe")?;
    let source = read(dir, "base.ttf")?;
    let notice = read(dir, "OFL.txt")?;
    if digest(&source) != r.source_sha256
        || digest(&notice) != r.notice_sha256
        || !String::from_utf8_lossy(&notice).contains("SIL OPEN FONT LICENSE Version 1.1")
    {
        return Err("check base.ttf and OFL.txt against recipe".into());
    }
    if r.family.trim().is_empty()
        || r.family.len() > 60
        || !r
            .family
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b' ' || b == b'-')
    {
        return Err("expected simple CSS family alias".into());
    }
    if r.ranges.iter().any(|[a, b]| a > b || *b > 0x10ffff) {
        return Err("invalid Unicode range".into());
    }
    let face = Face::parse(&source, 0).map_err(|_| "invalid base.ttf")?;
    let filter = layout_filter(&face, r.layout.as_deref())?;
    let mut selected = codes(&face)?;
    for c in r.required.chars() {
        if !selected.contains(&(c as u32)) {
            return Err(format!("source lacks U+{:04X}", c as u32));
        }
    }
    selected.retain(|cp| r.ranges.is_empty() || r.ranges.iter().any(|[a, b]| a <= cp && cp <= b));
    if selected.is_empty() {
        return Err("selection is empty".into());
    }
    for c in r.required.chars() {
        if !selected.contains(&(c as u32)) {
            return Err(format!("ranges omit U+{:04X}", c as u32));
        }
    }
    let mut input = serde_json::to_vec(&(&selected, filter)).unwrap();
    input.push(b'\n');
    input.extend_from_slice(&source);
    let font = python(include_str!("web.py"), &input)?;
    let sfnt = decode(&font)?;
    let reopened = Face::parse(&sfnt, 0).map_err(|_| "cannot reopen web font")?;
    if codes(&reopened)? != selected {
        return Err("web font coverage changed".into());
    }
    let weight = if reopened.is_variable() {
        "400 600"
    } else {
        "400"
    };
    let family = r.family;
    let css = format!(
        "@font-face {{\n  font-family: '{family}';\n  src: url('font.woff2') format('woff2');\n  font-weight: {weight};\n  font-display: swap;\n  unicode-range: {};\n}}\n",
        ranges(&selected)
    );
    let html = format!(
        r#"<!doctype html><meta charset="utf-8"><title>{family}</title>
<link rel="stylesheet" href="font.css">
<style>body{{max-width:42rem;margin:12vh auto;padding:1em;color:#193132;background:#fff9ec;font:1rem system-ui}}p{{font:2rem/1.6 '{family}',monospace;overflow-wrap:anywhere;border-bottom:2px solid #eb7456}}</style>
<h1>{family}</h1>Type to try the font. Check for fallback in developer tools.
<p contenteditable="true" spellcheck="false">O0 1Il 105080</p>
<a href="OFL.txt">License</a>"#
    );
    let mut report = json!({"sha256":digest(&font),"css_sha256":digest(css.as_bytes()),"bytes":font.len(),"mappings":selected.len(),"source_sha256":digest(&source),"recipe_sha256":digest(&data),"notice_sha256":digest(&notice)});
    if let Some(layout) = r.layout {
        let delivered = feature_tags(&reopened);
        report["layout"] = json!(layout);
        report["features"] = json!(delivered);
        report["omitted_features"] = json!(
            feature_tags(&face)
                .difference(&delivered)
                .collect::<Vec<_>>()
        );
    }
    let parent = dest
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let stage = tempfile::tempdir_in(parent).map_err(|_| "cannot stage in destination parent")?;
    for (name, bytes) in [
        ("font.woff2", font.as_slice()),
        ("font.css", css.as_bytes()),
        ("index.html", html.as_bytes()),
        ("OFL.txt", &notice),
        ("recipe.json", &data),
        ("base.ttf", &source),
        ("report.json", &serde_json::to_vec_pretty(&report).unwrap()),
    ] {
        write(stage.path(), name, bytes)?;
    }
    if dest.exists() {
        return Err("choose a new destination".into());
    }
    std::fs::rename(stage.path(), dest).map_err(|_| "cannot install kit")?;
    Ok(report)
}
