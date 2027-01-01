//! A separate, opt-in path for original SVG work. A review records
//! the requested use and the exact sources and outputs. It cannot establish
//! authorship or authenticate an approver. Approval never modifies a project.
use super::{codes, decode, digest, fresh, parse, python, read, stylesheet, variation, write};
use crate::{
    DRAFT_COPYRIGHT, DRAFT_NOTICE, Project,
    outline::{self, source::Source},
    project,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{collections::BTreeMap, fs, path::Path};
use ttf_parser::{Face, GlyphId, Tag};

const VERSION: &str = "glyphry-original-web/1";
type Check<T> = Result<T, String>;

#[derive(Clone, Deserialize, Serialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Terms {
    attribution: String,
    intended_use: String,
    terms: String,
}

impl Terms {
    fn validate(&self) -> Check<()> {
        for (name, s, limit) in [
            ("attribution", &self.attribution, 512),
            ("intended_use", &self.intended_use, 1024),
            ("terms", &self.terms, 8192),
        ] {
            if s.trim().is_empty()
                || s.len() > limit
                || s.chars()
                    .any(|c| c.is_control() && !(name == "terms" && c == '\n'))
            {
                return Err(format!(
                    "supply nonblank owner {name} up to {limit} UTF-8 bytes. Only terms may contain line feeds"
                ));
            }
        }
        Ok(())
    }
    fn license(&self) -> String {
        format!("{}\n\nIntended use\n{}", self.terms, self.intended_use)
    }
    fn notice(&self) -> String {
        format!("{}\n\n{}\n", self.attribution, self.license())
    }
}

#[derive(Deserialize, Serialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Review {
    format: String,
    family: String,
    owner: Terms,
    regular_sha256: String,
    bold_sha256: Option<String>,
    tnum: bool,
    mappings: usize,
    files: BTreeMap<String, String>,
}

impl Review {
    fn digest(&self) -> String {
        digest(&serde_json::to_vec(self).unwrap())
    }
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Decision {
    review: Review,
    review_sha256: String,
    approved: bool,
}

impl Decision {
    fn load(bytes: &[u8]) -> Check<Self> {
        let d: Self = parse(bytes, "owner approval")?;
        if !d.approved {
            return Err("private draft. Obtain the owner's explicit approval of this exact review and intended use first".into());
        }
        d.review.owner.validate()?;
        if d.review.format != VERSION
            || d.review_sha256 != d.review.digest()
            || !crate::valid_family(&d.review.family)
        {
            return Err("review changed. Run web-review and request fresh approval".into());
        }
        Ok(d)
    }
}

struct Input<'a> {
    dir: &'a Path,
    project: Project,
    source: Source,
}
impl<'a> Input<'a> {
    fn load(dir: &'a Path) -> Check<Self> {
        let p = project(dir)?;
        let original = || {
            ["base.ttf","OFL.txt"].iter().all(|file|matches!(dir.join(file).symlink_metadata(),Err(e) if e.kind()==std::io::ErrorKind::NotFound))
        };
        if !p.draft
            || p.kind != "outline"
            || p.copyright != DRAFT_COPYRIGHT
            || p.notice_sha256 != digest(DRAFT_NOTICE)
            || !original()
        {
            return Err("expected an original private SVG outline project. Keep licensed inputs and their notices on the OFL route".into());
        }
        for file in ["project.json", "outline.json", "RIGHTS.txt"] {
            if !dir.join(file).symlink_metadata().is_ok_and(|m| m.is_file()) {
                return Err(format!("expected regular file {file}"));
            }
        }
        let source = Source::load(dir, &p)?;
        Ok(Self {
            dir,
            project: p,
            source,
        })
    }
    fn confirm(&self) -> Check<()> {
        if Self::load(self.dir)?.source.fingerprint != self.source.fingerprint {
            return Err("conflict: source changed during review".into());
        }
        Ok(())
    }
}

struct Kit {
    review: Review,
    files: BTreeMap<String, Vec<u8>>,
}

fn proof(family: &str, face: &Face<'_>) -> Check<String> {
    let line: String = codes(face)?
        .into_iter()
        .filter_map(char::from_u32)
        .filter(|c| c.is_alphanumeric())
        .take(32)
        .collect();
    Ok(format!(
        r#"<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{family} / Web proof</title><link rel="stylesheet" href="font.css">
<style>body{{margin:10vh 7vw;color:#18342f;background:#f6f2e7;font:1rem system-ui}}p{{font:clamp(32px,7vw,88px)/1.3 '{family}',monospace;overflow-wrap:anywhere}}a{{color:inherit}}</style>
<h1>{family}</h1><a href="TERMS.txt">Attribution, terms and intended use</a>
<p contenteditable="true" spellcheck="false" dir="auto">{line}</p>
Edit the line to try the face. Check for fallback in developer tools."#
    ))
}

fn inspect(ttf: &[u8], woff: &[u8], family: &str, owner: &Terms) -> Check<(usize, String, String)> {
    if !woff.starts_with(b"wOF2") {
        return Err("expected font.woff2".into());
    }
    let decoded = decode(woff)?;
    let mut a = Face::parse(ttf, 0).map_err(|_| "invalid base.ttf")?;
    let mut b = Face::parse(&decoded, 0).map_err(|_| "invalid font.woff2")?;
    let chosen = codes(&a)?;
    if chosen.is_empty()
        || chosen != codes(&b)?
        || a.number_of_glyphs() != b.number_of_glyphs()
        || a.units_per_em() != 1000
        || b.units_per_em() != 1000
    {
        return Err("web font changed the glyph set or units".into());
    }
    for c in chosen.iter().filter_map(|&cp| char::from_u32(cp)) {
        if a.glyph_index(c) != b.glyph_index(c) {
            return Err(format!("web mapping changed for {c}"));
        }
    }
    for (id, text) in [
        (0, owner.attribution.as_str()),
        (1, family),
        (13, &owner.license()),
    ] {
        let rows = a
            .names()
            .into_iter()
            .filter(|n| n.name_id == id && n.is_unicode())
            .collect::<Vec<_>>();
        if rows.is_empty() || rows.iter().any(|n| n.to_string().as_deref() != Some(text)) {
            return Err(format!("name ID {id} differs from approved text"));
        }
    }
    for name in [
        b"name", b"OS/2", b"hhea", b"GPOS", b"GDEF", b"GSUB", b"gvar", b"HVAR", b"STAT",
    ] {
        let tag = Tag::from_bytes(name);
        if a.raw_face().table(tag) != b.raw_face().table(tag) {
            return Err(format!("web conversion changed {tag}"));
        }
    }
    let css = stylesheet(family, &variation::verify(&a, &b, true)?.css, &chosen);
    let html = proof(family, &a)?;
    let weights: &[u16] = if a.is_variable() {
        &outline::weights::TEST
    } else {
        &[400]
    };
    for &weight in weights {
        if a.is_variable() {
            for face in [&mut a, &mut b] {
                face.set_variation(Tag::from_bytes(b"wght"), weight.into())
                    .ok_or("missing weight axis")?;
            }
        }
        for id in (0..a.number_of_glyphs()).map(GlyphId) {
            if a.glyph_hor_advance(id) != b.glyph_hor_advance(id)
                || a.glyph_hor_side_bearing(id) != b.glyph_hor_side_bearing(id)
                || outline::paths(&a, id) != outline::paths(&b, id)
            {
                return Err(format!("web glyph {} changed at weight {weight}", id.0));
            }
        }
    }
    Ok((chosen.len(), css, html))
}

fn build(a: &Input<'_>, b: Option<&Input<'_>>, tnum: bool, owner: &Terms) -> Check<Kit> {
    owner.validate()?;
    let font = if let Some(b) = b {
        let scratch = tempfile::tempdir().map_err(|_| "cannot stage original family")?;
        let dest = scratch.path().join("family");
        let report = outline::weights::export(a.dir, b.dir, &dest, None, tnum)?;
        if report["regular_sha256"] != a.source.fingerprint
            || report["bold_sha256"] != b.source.fingerprint
        {
            return Err("conflict: family changed during review".into());
        }
        read(&dest, "Variable.ttf")?
    } else {
        if tnum {
            return Err("--tnum requires a second master with --bold".into());
        }
        outline::compile(&a.project, &a.source)?
    };
    let mut input = serde_json::to_vec(&(&owner.attribution, owner.license())).unwrap();
    input.push(b'\n');
    input.extend(font);
    let encoded = python(include_str!("original.py"), &input)?;
    let (len, data) = encoded.split_at_checked(4).ok_or("missing encoded font")?;
    let (ttf, woff) = data
        .split_at_checked(u32::from_be_bytes(len.try_into().unwrap()) as usize)
        .ok_or("truncated encoded font")?;
    let family = &a.project.family;
    let (mappings, css, html) = inspect(ttf, woff, family, owner)?;
    let files = BTreeMap::from([
        ("base.ttf".to_owned(), ttf.to_vec()),
        ("web/font.woff2".into(), woff.to_vec()),
        ("web/font.css".into(), css.into_bytes()),
        ("web/TERMS.txt".into(), owner.notice().into_bytes()),
        ("web/index.html".into(), html.into_bytes()),
    ]);
    let review = Review {
        format: VERSION.into(),
        family: family.clone(),
        owner: owner.clone(),
        regular_sha256: a.source.fingerprint.clone(),
        bold_sha256: b.map(|m| m.source.fingerprint.clone()),
        tnum,
        mappings,
        files: files.iter().map(|(k, v)| (k.clone(), digest(v))).collect(),
    };
    Ok(Kit { review, files })
}

fn confirm(a: &Input<'_>, b: Option<&Input<'_>>) -> Check<()> {
    a.confirm()?;
    if let Some(b) = b {
        b.confirm()?;
    }
    Ok(())
}

/// Produce an unapproved record for owner review. Nothing is written to
/// either project. All characters and shaping tables are preserved.
pub fn review(dir: &Path, bold: Option<&Path>, tnum: bool, terms: &[u8]) -> Check<Value> {
    let terms: Terms = parse(terms, "owner terms")?;
    let a = Input::load(dir)?;
    let b = bold.map(Input::load).transpose()?;
    let kit = build(&a, b.as_ref(), tnum, &terms)?;
    confirm(&a, b.as_ref())?;
    Ok(json!(Decision {
        approved: false,
        review_sha256: kit.review.digest(),
        review: kit.review
    }))
}

/// A matching, explicitly approved revision may be written to a new local
/// kit. Only web/ is intended for the stated web use. Never publishes.
pub fn export(dir: &Path, bold: Option<&Path>, approval: &[u8], dest: &Path) -> Check<Value> {
    fresh(dest)?;
    let decision = Decision::load(approval)?;
    let a = Input::load(dir)?;
    let b = bold.map(Input::load).transpose()?;
    let r = &decision.review;
    if r.regular_sha256 != a.source.fingerprint
        || r.bold_sha256 != b.as_ref().map(|m| m.source.fingerprint.clone())
    {
        return Err(
            "stale approval. Review the current SVG sources and obtain fresh approval".into(),
        );
    }
    let kit = build(&a, b.as_ref(), r.tnum, &r.owner)?;
    if kit.review != *r {
        return Err(
            "kit differs from the approved review. Check tool versions and review again".into(),
        );
    }
    let mut result = Value::Null;
    crate::start_project(dest, &r.family, |stage| {
        fs::create_dir(stage.join("web")).map_err(|_| "cannot stage web directory")?;
        for (name, data) in &kit.files {
            write(stage, name, data)?;
        }
        write(
            stage,
            "approval.json",
            &serde_json::to_vec_pretty(&decision).unwrap(),
        )?;
        result = check(stage)?;
        confirm(&a, b.as_ref())?;
        Ok("Keep base.ttf and approval.json private")
    })?;
    Ok(result)
}

/// Reopen and verify a local kit against its own approved review. This
/// tests consistency. Retain the owner's original review independently.
pub fn check(dir: &Path) -> Check<Value> {
    verify(dir, None)
}

/// Compare against a second copy of the approval held separately from
/// the kit. Use this when the kit may have been replaced or edited.
pub fn verify(dir: &Path, approval: Option<&[u8]>) -> Check<Value> {
    if !dir
        .join("approval.json")
        .symlink_metadata()
        .is_ok_and(|m| m.is_file())
    {
        return Err("expected a regular approval.json".into());
    }
    let decision = Decision::load(&read(dir, "approval.json")?)?;
    if let Some(bytes) = approval
        && Decision::load(bytes)?.review != decision.review
    {
        return Err("kit does not match the supplied approval".into());
    }
    let r = &decision.review;
    let web = dir.join("web");
    if !web.symlink_metadata().is_ok_and(|m| m.is_dir())
        || fs::read_dir(&web)
            .map_err(|_| "cannot read web folder")?
            .count()
            != 4
    {
        return Err("expected just font.css, font.woff2, index.html and TERMS.txt in web/".into());
    }
    let file = |name: &str| -> Check<Vec<u8>> {
        if !dir.join(name).symlink_metadata().is_ok_and(|m| m.is_file()) {
            return Err(format!("expected regular file {name}"));
        }
        let data = read(dir, name)?;
        if Some(&digest(&data)) != r.files.get(name) {
            return Err(format!("{name} differs from owner review"));
        }
        Ok(data)
    };
    let ttf = file("base.ttf")?;
    let woff = file("web/font.woff2")?;
    let face = Face::parse(&ttf, 0).map_err(|_| "invalid base.ttf")?;
    if r.bold_sha256.is_some() != face.is_variable()
        || r.tnum != super::feature_tags(&face).contains("tnum")
    {
        return Err("web variation or tabular settings differ from review".into());
    }
    let (mappings, css, html) = inspect(&ttf, &woff, &r.family, &r.owner)?;
    if mappings != r.mappings
        || r.files.len() != 5
        || file("web/font.css")? != css.as_bytes()
        || file("web/index.html")? != html.as_bytes()
        || file("web/TERMS.txt")? != r.owner.notice().as_bytes()
    {
        return Err("review differs from reopened kit".into());
    }
    Ok(
        json!({"family":r.family,"review_sha256":decision.review_sha256,"files":r.files,"mappings":mappings,"bytes":woff.len(),"variable":r.bold_sha256.is_some(),"web":"web","published":false}),
    )
}
