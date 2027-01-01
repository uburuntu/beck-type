//! Browser faces from pinned OFL inputs or separately approved original outlines.
mod assets;
pub mod original;
#[cfg(test)]
mod tests;
mod update;
mod variation;
use super::{digest, parse, python, read, write};
use crate::label::settings::{feature_tags, tag};
use assets::Assets;
use serde::Deserialize;
use serde_json::{Value, json};
use std::{collections::BTreeSet, path::Path};
use ttf_parser::Face;
pub use update::update;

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
    #[serde(default, deserialize_with = "explicit")]
    variations: Option<String>,
    #[serde(default)]
    keep_features: Vec<String>,
    #[serde(default)]
    include: String,
    #[serde(default, deserialize_with = "explicit")]
    max_bytes: Option<usize>,
    #[serde(default)]
    preview_files: Vec<String>,
}

// An omitted option preserves the legacy recipe. Explicit null is not a profile.
fn explicit<'de, D: serde::Deserializer<'de>, T: Deserialize<'de>>(
    d: D,
) -> Result<Option<T>, D::Error> {
    T::deserialize(d).map(Some)
}

// Compact profiles adjust the locked FontTools defaults. Include any feature
// explicitly required by a script's default or named language system.
fn layout_filter(face: &Face<'_>, profile: Option<&str>, keep: &[String]) -> Result<Value, String> {
    let exclude = match profile {
        None | Some("all") => return Ok(Value::Null),
        Some("code") => &[][..],
        Some("text") if keep.iter().any(|t| t == "calt") => &[][..],
        Some("text") => &["calt"][..],
        _ => return Err("expected layout all, text or code".into()),
    };
    let mut include = BTreeSet::from(["zero".to_owned()]);
    include.extend(keep.iter().cloned());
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

struct Job {
    r: Recipe,
    data: Vec<u8>,
    source: Vec<u8>,
    notice: Vec<u8>,
    assets: Assets,
    coverage: Coverage,
}

struct Coverage {
    source_count: usize,
    selected: BTreeSet<u32>,
    absent: BTreeSet<char>,
    excluded: BTreeSet<char>,
}

impl Coverage {
    fn select(r: &Recipe, mut mapped: BTreeSet<u32>) -> Self {
        let source_count = mapped.len();
        let extra: BTreeSet<_> = r.include.chars().map(u32::from).collect();
        let absent: BTreeSet<_> = r
            .required
            .chars()
            .chain(r.include.chars())
            .filter(|c| !mapped.contains(&u32::from(*c)))
            .collect();
        if !r.ranges.is_empty() {
            mapped.retain(|cp| {
                extra.contains(cp) || r.ranges.iter().any(|[a, b]| a <= cp && cp <= b)
            });
        }
        let excluded = r
            .required
            .chars()
            .filter(|c| !mapped.contains(&u32::from(*c)) && !absent.contains(c))
            .collect();
        Self {
            source_count,
            selected: mapped,
            absent,
            excluded,
        }
    }

    fn validate(&self) -> Result<(), String> {
        if let Some(&c) = self.absent.first() {
            return Err(format!("source lacks U+{:04X}", c as u32));
        }
        if self.selected.is_empty() {
            return Err("selection is empty".into());
        }
        if let Some(&c) = self.excluded.first() {
            return Err(format!("ranges omit U+{:04X}", c as u32));
        }
        Ok(())
    }
}

struct Product {
    font: Vec<u8>,
    css: String,
    report: Value,
}

impl Job {
    fn load(recipe: &Path) -> Result<Self, String> {
        let dir = recipe.parent().ok_or("expected a recipe file")?;
        let data = std::fs::read(recipe).map_err(|_| "cannot read web recipe")?;
        let r: Recipe = parse(&data, "web recipe")?;
        let source = read(dir, "base.ttf")?;
        let notice = read(dir, "OFL.txt")?;
        if digest(&source) != r.source_sha256 {
            return Err("check base.ttf against source_sha256 in the web recipe".into());
        }
        if digest(&notice) != r.notice_sha256 {
            return Err("check OFL.txt against notice_sha256 in the web recipe".into());
        }
        if !String::from_utf8_lossy(&notice).contains("SIL OPEN FONT LICENSE Version 1.1") {
            return Err("expected an OFL 1.1 notice in OFL.txt".into());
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

        variation::validate(&face, r.variations.as_deref())?;
        let available = feature_tags(&face);
        let mut seen = BTreeSet::new();
        for name in &r.keep_features {
            tag(name)?;
            if !seen.insert(name) {
                return Err(format!("duplicate keep_features tag {name}"));
            }
            if !available.contains(name) {
                return Err(format!(
                    "source lacks feature {name}. Inspect base.ttf to see available_features"
                ));
            }
        }
        layout_filter(&face, r.layout.as_deref(), &r.keep_features)?;
        let coverage = Coverage::select(&r, codes(&face)?);
        let assets = Assets::read(dir, &r.preview_files)?;
        Ok(Self {
            r,
            data,
            source,
            notice,
            assets,
            coverage,
        })
    }

    fn produce(&self, layout: Option<&str>) -> Result<Product, String> {
        let source = &self.source;
        let face = Face::parse(source, 0).map_err(|_| "invalid base.ttf")?;
        let filter = layout_filter(&face, layout, &self.r.keep_features)?;
        let preserve = self.r.variations.is_some();
        let selected = &self.coverage.selected;
        let mut input = serde_json::to_vec(&(selected, filter, preserve)).unwrap();
        input.push(b'\n');
        input.extend_from_slice(source);
        let font = python(include_str!("web.py"), &input)?;
        let sfnt = decode(&font)?;
        let reopened = Face::parse(&sfnt, 0).map_err(|_| "cannot reopen web font")?;
        if codes(&reopened)? != *selected {
            return Err("web font coverage changed".into());
        }
        let delivery = variation::verify(&face, &reopened, preserve)?;
        let descriptors = delivery.css;
        let family = &self.r.family;
        let css = stylesheet(family, &descriptors, selected);
        let mut report = json!({"sha256":digest(&font),"css_sha256":digest(css.as_bytes()),"bytes":font.len(),"mappings":selected.len(),"source_sha256":digest(source),"recipe_sha256":digest(&self.data),"notice_sha256":digest(&self.notice)});
        if preserve {
            report["variations"] = json!("preserve");
            report["axes"] = json!(delivery.axes);
        }
        if layout.is_some() || preserve || !self.r.keep_features.is_empty() {
            let delivered = feature_tags(&reopened);
            for name in &self.r.keep_features {
                if !delivered.contains(name) {
                    return Err(format!(
                        "web font lost feature {name}. Include characters it covers or remove it from keep_features"
                    ));
                }
            }
            if !self.r.keep_features.is_empty() {
                report["keep_features"] = json!(self.r.keep_features);
            }
            report["layout"] = json!(layout.unwrap_or("all"));
            report["features"] = json!(delivered);
            report["omitted_features"] = json!(
                feature_tags(&face)
                    .difference(&delivered)
                    .collect::<Vec<_>>()
            );
        }

        if let Some(limit) = self.r.max_bytes {
            report["max_bytes"] = json!(limit);
            report["within_budget"] = json!(font.len() <= limit);
            report["over_by"] = json!(font.len().saturating_sub(limit));
            report["remaining"] = json!(limit.saturating_sub(font.len()));
        }
        self.assets.report(&mut report);
        Ok(Product { font, css, report })
    }
}

fn stylesheet(family: &str, descriptors: &str, selected: &BTreeSet<u32>) -> String {
    format!(
        "@font-face {{\n  font-family: '{family}';\n  src: url('font.woff2') format('woff2');\n{descriptors}  font-display: swap;\n  unicode-range: {};\n}}\n",
        ranges(selected)
    )
}

/// Measure full, code and text layouts without writing files. Return the
/// reason a character is absent before attempting any conversion. A size
/// estimate comes from a real encode and reopen with the same pinned inputs.
pub fn plan(recipe: &Path) -> Result<Value, String> {
    let job = Job::load(recipe)?;
    let coverage = &job.coverage;
    let codepoints = |items: &BTreeSet<char>| {
        items
            .iter()
            .map(|c| format!("U+{:04X}", *c as u32))
            .collect::<Vec<_>>()
    };
    let chosen = job.r.layout.as_deref().unwrap_or("all");
    let mut result = json!({
        "layout":chosen,
        "max_bytes":job.r.max_bytes,
        "source_mappings":coverage.source_count,
        "selected_mappings":coverage.selected.len(),
        "source_missing":codepoints(&coverage.absent),
        "excluded_by_ranges":codepoints(&coverage.excluded),
        "profiles":{},
        "ready":false,
    });
    if let Err(problem) = coverage.validate() {
        result["error"] = json!(problem);
        return Ok(result);
    }
    for layout in ["all", "code", "text"] {
        match job.produce(Some(layout)) {
            Ok(p) => {
                if layout == chosen {
                    result["ready"] = json!(p.report["within_budget"] != false)
                }
                result["profiles"][layout] = p.report;
            }
            Err(message) => {
                if layout == chosen {
                    return Err(message);
                }
                result["profiles"][layout] = json!({"error":message});
            }
        }
    }
    Ok(result)
}

/// Export a browser-ready web kit into a new directory. Existing directories
/// are left alone. An optional max_bytes limit applies to font.woff2 alone.
/// The default layout keeps all features. Code keeps the FontTools defaults
/// plus zero, and text omits contextual alternates unless explicitly kept.
/// Use variations "preserve" to retain source axes and static weights.
/// A requested keep_features tag must survive subsetting.
pub fn export(recipe: &Path, dest: &Path) -> Result<Value, String> {
    let job = Job::load(recipe)?;
    let product = ready(&job, dest)?;
    install(&job, product, dest, || Ok(()))
}

fn ready(job: &Job, dest: &Path) -> Result<Product, String> {
    job.coverage.validate()?;
    fresh(dest)?;
    let product = job.produce(job.r.layout.as_deref())?;
    let font = &product.font;
    if let Some(limit) = job.r.max_bytes
        && font.len() > limit
    {
        return Err(format!(
            "WOFF2 needs {} bytes, {} over max_bytes {}. Run glyphry web-plan to compare layouts",
            font.len(),
            font.len() - limit,
            limit
        ));
    }
    Ok(product)
}

fn fresh(dest: &Path) -> Result<(), String> {
    match dest.symlink_metadata() {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(()),
        Err(_) => Err("cannot check destination".into()),
        Ok(_) => Err("choose a new destination".into()),
    }
}

fn install(
    job: &Job,
    product: Product,
    dest: &Path,
    confirm: impl FnOnce() -> Result<(), String>,
) -> Result<Value, String> {
    let Product { font, css, report } = product;
    let html = fallback(&job.r.family);
    let parent = dest
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let stage = tempfile::tempdir_in(parent).map_err(|_| "cannot stage in destination parent")?;
    for (name, bytes) in [
        ("font.woff2", font.as_slice()),
        ("font.css", css.as_bytes()),
        ("OFL.txt", &job.notice),
        ("recipe.json", &job.data),
        ("base.ttf", &job.source),
        ("report.json", &serde_json::to_vec_pretty(&report).unwrap()),
    ] {
        write(stage.path(), name, bytes)?;
    }
    job.assets.install(stage.path(), &html)?;
    confirm()?;
    fresh(dest)?;
    std::fs::rename(stage.path(), dest).map_err(|_| "cannot install kit")?;
    Ok(report)
}

fn fallback(family: &str) -> String {
    format!(
        r#"<!doctype html><meta charset="utf-8"><title>{family}</title>
<link rel="stylesheet" href="font.css">
<style>body{{max-width:42rem;margin:12vh auto;padding:1em;color:#193132;background:#fff9ec;font:1rem system-ui}}p{{font:2rem/1.6 '{family}',monospace;overflow-wrap:anywhere;border-bottom:2px solid #eb7456}}</style>
<h1>{family}</h1>Type to try the font. Check for fallback in developer tools.
<p contenteditable="true" spellcheck="false">O0 1Il 105080</p>
<a href="OFL.txt">License</a>"#
    )
}
