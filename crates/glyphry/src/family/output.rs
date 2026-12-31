//! Each exported family is an immutable directory. Expose its TTFs,
//! stylesheet and notice together only after every cut has passed.
use super::{Style, source::Family};
use crate::{Project, digest, grid, read, write};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    fmt::Write,
    fs,
    path::Path,
};
use ttf_parser::{Face, name_id};

pub struct Preview {
    /// The candidate family.json, including untouched hand-edited bytes.
    pub source: Vec<u8>,
    /// All static faces, keyed by their family style.
    pub fonts: BTreeMap<Style, Vec<u8>>,
    /// Generated CSS referring only to the sibling TrueType files.
    pub css: String,
    pub(super) report: Value,
    folder: String,
    notice: String,
}

fn validate(
    bytes: &[u8],
    project: &Project,
    style: Style,
    cut: &super::source::Cut<'_>,
) -> Result<(), String> {
    project.check(bytes)?;
    let face = Face::parse(bytes, 0).map_err(|_| "invalid TTF")?;
    let matches = |id, text: &str| {
        face.names()
            .into_iter()
            .any(|n| n.name_id == id && n.to_string().as_deref() == Some(text))
    };
    if face.weight().to_number() != cut.metadata.weight
        || face.is_bold() != style.bold()
        || face.is_italic() != style.italic()
        || !matches(name_id::FAMILY, &project.family)
        || !matches(name_id::SUBFAMILY, style.label())
        || !matches(name_id::POST_SCRIPT_NAME, &style.stem(&project.family))
        || (f64::from(face.italic_angle()) - cut.metadata.angle).abs() > 1. / 65536.
    {
        return Err("mismatched name, weight or slant in exported TTF".into());
    }
    if crate::web::codes(&face)?.len() != cut.spacing.len() {
        return Err("different character count in exported TTF".into());
    }
    for (&c, m) in &cut.spacing {
        let id = face.glyph_index(c).ok_or("missing glyph after export")?;
        let advance = crate::check_glyph(&face, c, id)?;
        let rows = grid::resolve(&cut.document.art, c)?;
        let left = rows
            .iter()
            .filter_map(|s| s.find('#'))
            .min()
            .map(|n| (n as i16 + m.shift) * 64)
            .unwrap_or(0);
        if advance != m.advance * 64 || face.glyph_hor_side_bearing(id) != Some(left) {
            return Err(format!(
                "unexpected spacing after export for U+{:04X}",
                c as u32
            ));
        }
    }
    Ok(())
}

impl Preview {
    pub(super) fn compile(
        p: &Project,
        data: Vec<u8>,
        edited: &BTreeMap<Style, BTreeSet<char>>,
    ) -> Result<Self, String> {
        if p.kind != "family" || p.copyright.is_empty() {
            return Err("expected family project with copyright".into());
        }
        let cuts: Family = super::source::load(&data)?;
        let mut fonts = BTreeMap::new();
        let mut css = String::new();
        let mut reports = BTreeMap::new();
        for (&style, cut) in &cuts {
            let name = format!("{}.ttf", style.stem(&p.family));
            let ttf = grid::compile_style(
                &cut.document.art,
                &p.family,
                &p.copyright,
                &cut.metadata,
                &cut.spacing,
            )
            .map_err(|e| format!("{}: {e}", style.label()))?;
            validate(&ttf, p, style, cut).map_err(|e| format!("{}: {e}", style.label()))?;
            let slant = if style.italic() { "italic" } else { "normal" };
            let weight = cut.metadata.weight;
            writeln!(
                css,
                r#"@font-face {{
  font-family: "{}";
  font-style: {slant};
  font-weight: {weight};
  src: url("./{name}") format("truetype");
}}"#,
                p.family
            )
            .unwrap();
            let targets = edited.get(&style).cloned().unwrap_or_default();
            let n = cut.document.art.len();
            reports.insert(style,json!({"file":name,"weight":weight,"style":slant,"sha256":digest(&ttf),"bytes":ttf.len(),"targets":targets,"protected":n-targets.len(),"mappings":n}));
            fonts.insert(style, ttf);
        }
        let notice = p.notice_name().to_string();
        let mut report = json!({"family":p.family,"styles":reports,"source_sha256":digest(&data),"notice":notice,"notice_sha256":p.notice_sha256,"css_sha256":digest(css.as_bytes())});
        // The output identity describes the files. A clean rebuild and a
        // preview with target annotations must yield the same paths.
        let mut exported = vec![
            report["notice_sha256"].clone(),
            report["css_sha256"].clone(),
        ];
        exported.extend(reports.values().map(|data| data["sha256"].clone()));
        let id = digest(&serde_json::to_vec(&exported).unwrap());
        let folder = format!("dist/{}-{}", p.family.replace(' ', ""), &id[..20]);
        report["directory"] = json!(folder);
        Ok(Self {
            source: data,
            fonts,
            css,
            report,
            folder,
            notice,
        })
    }

    /// Relative directory, file digests and per-style change counts.
    pub fn report(&self) -> Value {
        self.report.clone()
    }

    pub(crate) fn files(&self) -> Vec<(&str, &[u8])> {
        let mut files = vec![("family.css", self.css.as_bytes())];
        for (style, font) in &self.fonts {
            files.push((
                self.report["styles"][format!("{style:?}")]["file"]
                    .as_str()
                    .unwrap(),
                font,
            ));
        }
        files
    }

    pub(super) fn publish(&self, dir: &Path) -> Result<(), String> {
        let parent = dir.join("dist");
        let dest = dir.join(&self.folder);
        let notice = read(dir, &self.notice)?;
        if self.report["notice_sha256"] != digest(&notice) {
            return Err("conflict: notice changed during build".into());
        }
        let mut files = self.files();
        files.push((&self.notice, &notice));
        if let Err(error) = fs::create_dir(&parent)
            && error.kind() != std::io::ErrorKind::AlreadyExists
        {
            return Err("cannot create dist directory".into());
        }
        let is_dir = |p: &Path| p.symlink_metadata().is_ok_and(|m| m.is_dir());
        if !is_dir(&parent) {
            return Err("dist must be a local directory".into());
        }
        if dest.symlink_metadata().is_ok() {
            if is_dir(&dest)
                && files.iter().all(|(name, data)| {
                    dest.join(name)
                        .symlink_metadata()
                        .is_ok_and(|m| m.is_file())
                        && read(&dest, name).is_ok_and(|contents| contents == *data)
                })
            {
                return Ok(());
            }
            return Err(
                "conflict: an existing family export differs. Move it aside before rebuilding"
                    .into(),
            );
        }
        let stage = tempfile::tempdir_in(parent).map_err(|_| "cannot stage family")?;
        for (name, data) in files {
            write(stage.path(), name, data)?;
        }
        fs::rename(stage.path(), dest).map_err(|_| "cannot publish family directory".into())
    }
}
