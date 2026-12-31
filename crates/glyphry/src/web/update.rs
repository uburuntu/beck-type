//! Reissue a working kit after a reviewed outline change. The old TTF,
//! notice, stylesheet and web font are pinned. The page and its explicit
//! manifest are working files and may have changed since the last export.
use super::{Job, digest, fallback, fresh, install, read, ready};
use crate::{
    compare,
    repair::{self, redraw},
};
use serde::Deserialize;
use serde_json::{Value, json, value::RawValue};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

#[derive(Deserialize, PartialEq)]
struct Receipt {
    source_sha256: String,
    notice_sha256: String,
    css_sha256: String,
    recipe_sha256: String,
    #[serde(default)]
    keep_features: Vec<String>,
    sha256: String,
    #[serde(default)]
    preview_sha256: BTreeMap<String, String>,
}

#[derive(PartialEq)]
struct Previous {
    receipt_sha256: String,
    report: Receipt,
    css: Vec<u8>,
    font: Vec<u8>,
    unlisted_page: Option<Vec<u8>>,
}

impl Previous {
    fn read(dir: &Path, job: &Job) -> Result<Self, String> {
        let receipt = read(dir, "report.json")?;
        let old: Receipt = crate::parse(&receipt, "web report")?;
        let css = read(dir, "font.css")?;
        let font = read(dir, "font.woff2")?;
        for (file, actual, expected) in [
            ("base.ttf", &job.r.source_sha256, &old.source_sha256),
            ("OFL.txt", &job.r.notice_sha256, &old.notice_sha256),
            ("font.css", &digest(&css), &old.css_sha256),
            ("font.woff2", &digest(&font), &old.sha256),
        ] {
            if actual != expected {
                return Err(format!(
                    "{file} differs from report.json. Use the previous web kit as the starting point"
                ));
            }
        }
        if let Some(i) = old
            .keep_features
            .iter()
            .position(|name| !job.r.keep_features.contains(name))
        {
            return Err(format!(
                "keep_features dropped a previous requirement. Check item {} in report.json keep_features",
                i + 1
            ));
        }
        for (index, name) in old.preview_sha256.keys().enumerate() {
            if !job.r.preview_files.contains(name) {
                return Err(format!(
                    "missing a previous asset from preview_files. Check item {} in report.json preview_sha256",
                    index + 1
                ));
            }
        }
        let unlisted_page = if job.r.preview_files.iter().any(|name| name == "index.html") {
            None
        } else {
            Some(read(dir, "index.html")?)
        };
        Ok(Self {
            receipt_sha256: digest(&receipt),
            report: old,
            css,
            font,
            unlisted_page,
        })
    }
    // The kit report records the new file digests. Distinguish the
    // recipient's changes from the font revision in the command output.
    fn edits(&self, original: &[u8], next: &Value) -> Value {
        let mut added = Vec::new();
        let mut edited = Vec::new();
        if let Some(files) = next["preview_sha256"].as_object() {
            for (name, sha) in files {
                match self.report.preview_sha256.get(name) {
                    None => added.push(name),
                    Some(old) if sha != old.as_str() => edited.push(name),
                    _ => {}
                }
            }
        }
        json!({"recipe_edited":self.report.recipe_sha256!=digest(original),"preview_added":added,"preview_edited":edited})
    }
}

// Deserialize the previously validated object by reference to patch just
// the string value, even if its digest also occurs in another field.
fn repin(data: &mut Vec<u8>, sha: &str) -> Result<(), String> {
    #[derive(Deserialize)]
    struct Pin<'a> {
        #[serde(borrow)]
        source_sha256: &'a RawValue,
    }
    let pin: Pin = serde_json::from_slice(data).map_err(|_| "invalid web recipe")?;
    let raw = pin.source_sha256.get();
    let start = raw.as_ptr() as usize - data.as_ptr() as usize;
    data.splice(start..start + raw.len(), serde_json::to_vec(sha).unwrap());
    Ok(())
}

// Require the exact list twice. A source change outside the selected
// ranges or a subsetter that loses an edit must never look successful.
fn verify(
    before: &[u8],
    after: &[u8],
    expected: &BTreeSet<char>,
    from: Option<&[u8]>,
) -> Result<compare::Report, String> {
    let a = crate::sfnt(before)?;
    let b = crate::sfnt(after)?;
    let left = redraw::source_face(&a)?;
    let right = redraw::source_face(&b)?;
    let original = from.map(redraw::source_face).transpose()?;
    let mut report = compare::fonts(&a, &b)?;
    if report.changes.redrawn != *expected {
        let codes = |chars: &BTreeSet<char>| {
            chars
                .iter()
                .map(|c| format!("U+{:04X}", *c as u32))
                .collect::<Vec<_>>()
        };
        return Err(format!(
            "expected redraws {:?}, found {:?}",
            codes(expected),
            codes(&report.changes.redrawn)
        ));
    }
    if report.line_metrics.is_some()
        || !report.changes.added.is_empty()
        || !report.changes.removed.is_empty()
        || !report.changes.metrics.is_empty()
    {
        return Err("web update requires identical mappings and metrics".into());
    }
    let mut edited = BTreeSet::new();
    for &c in expected {
        let id = left.glyph_index(c).ok_or("missing original glyph")?;
        if right.glyph_index(c) != Some(id)
            || left.glyph_bounding_box(id) != right.glyph_bounding_box(id)
        {
            return Err(format!("glyph ID or bounds changed for U+{:04X}", c as u32));
        }
        if let Some(source) = &original {
            let original_id = source.glyph_index(c).ok_or("missing source glyph")?;
            if crate::outline::paths(&right, id) != crate::outline::paths(source, original_id)
                || right.glyph_hor_advance(id) != source.glyph_hor_advance(original_id)
                || right.glyph_hor_side_bearing(id) != source.glyph_hor_side_bearing(original_id)
            {
                return Err(format!(
                    "web glyph differs from the accepted TTF for U+{:04X}",
                    c as u32
                ));
            }
        }
        edited.insert(id);
    }
    redraw::protect(&left, &right, &edited)?;
    report.before_sha256 = digest(before);
    report.after_sha256 = digest(after);
    Ok(report)
}

/// Carry exactly the requested redraws from a built static repair project
/// into a fresh copy of an exported web kit. Keep the same coverage, CSS,
/// names, positioning, substitutions and original OFL. Include the working
/// versions of all explicitly named preview files. A new asset must be
/// listed in the recipe. No HTML or CSS dependencies are inferred.
///
/// Returns the normal kit report under `kit` plus separate `ttf` and
/// `woff2` comparison reports. The `working_copy` summary identifies changes
/// to the incoming page. The output is itself a regular web kit.
pub fn update(recipe: &Path, project: &Path, chars: &str, dest: &Path) -> Result<Value, String> {
    let expected: BTreeSet<char> = chars.chars().collect();
    if expected.is_empty() || expected.len() != chars.chars().count() {
        return Err("name each redrawn character once".into());
    }
    fresh(dest)?;
    let mut job = Job::load(recipe)?;
    job.coverage.validate()?;
    let dir = recipe.parent().ok_or("expected a recipe file")?;
    let old = Previous::read(dir, &job)?;
    for &c in &expected {
        if !job.coverage.selected.contains(&(c as u32)) {
            return Err(format!("U+{:04X} is outside the web selection", c as u32));
        }
    }
    let p = crate::project(project)?;
    if p.kind != "repair" {
        return Err("expected a static repair project".into());
    }
    if p.notice_sha256 != job.r.notice_sha256 {
        return Err("project OFL.txt differs from the web kit".into());
    }
    let snapshot = read(project, "additions.json")?;
    let file = format!("{}.ttf", p.family.replace(' ', ""));
    let source = repair::current(project, &p)?;
    p.check(&source)?;
    if read(project, &file)? != source {
        return Err("the project TTF is stale. Review the source and run glyphry build".into());
    }
    let ttf = verify(&job.source, &source, &expected, None).map_err(|e| format!("TTF: {e}"))?;
    let original = job.data.clone();
    job.source = source;
    job.r.source_sha256 = ttf.after_sha256.clone();
    repin(&mut job.data, &job.r.source_sha256)?;
    let product = ready(&job, dest)?;
    if old.css != product.css.as_bytes() {
        let previous = super::decode(&old.font)?;
        let codes = super::codes(&redraw::source_face(&previous)?)?;
        if let Some(cp) = codes.difference(&job.coverage.selected).next() {
            return Err(format!(
                "web selection would drop U+{cp:04X}. Use a fresh web export to change coverage"
            ));
        }
        if let Some(cp) = job.coverage.selected.difference(&codes).next() {
            return Err(format!(
                "web selection would add U+{cp:04X}. Use a fresh web export to change coverage"
            ));
        }
        return Err(
            "web update would change font.css. Keep the same CSS family and selection".into(),
        );
    }
    if let Some(page) = &old.unlisted_page
        && *page != fallback(&job.r.family).as_bytes()
    {
        return Err("list the edited index.html in preview_files".into());
    }
    let woff2 = verify(&old.font, &product.font, &expected, Some(&job.source))
        .map_err(|e| format!("WOFF2: {e}"))?;
    let kit = install(&job, product, dest, || {
        let check = Job::load(recipe)?;
        if check.data != original
            || check.assets != job.assets
            || Previous::read(dir, &check)? != old
            || read(project, &file)? != job.source
        {
            return Err("conflict: web inputs changed during update".into());
        }
        repair::confirm(project, &p, &snapshot)
    })?;
    Ok(json!({"kit":kit,"ttf":ttf,"woff2":woff2,"working_copy":old.edits(&original,&kit)}))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn preserve_other_fields_line_endings_and_escapes() {
        let input = r#"{ "required":"abc", "source_sha256"  :  "\u0061bc",
 "preview_files" : ["é.svg"],"notice_sha256":"abc" }
"#
        .replace('\n', "\r\n");
        let mut bytes = input.as_bytes().to_vec();
        repin(&mut bytes, "new").unwrap();
        assert_eq!(bytes, input.replace(r"\u0061bc", "new").as_bytes());
    }
}
