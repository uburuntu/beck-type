//! Keep the SVG originals on disk. The project only chooses drawings,
//! group membership, vertical metrics and deliberate pair adjustments.
use super::{Page, geometry::Drawing, icons, sheet};
use crate::{Project, digest, document::Unique, parse, read};
use serde::Deserialize;
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Design {
    pub page: Page,
    pub ascent: u16,
    descent: Option<i16>,
    pub cap_height: u16,
    pub space: u16,
    spaces: Option<Unique<char, u16>>,
    pub drawings: Unique<String, String>,
    pub kern: Option<Unique<String, i16>>,
    pub kern_recipe: Option<super::spacing::Recipe>,
    #[serde(default)]
    pub compositions: Vec<String>,
    #[serde(default)]
    pub attachments: Vec<super::attachment::Position>,
    pub repeats: Option<Unique<char, String>>,
    pub sheet: Option<sheet::Master>,
    pub icons: Option<Unique<String, icons::Definition>>,
    #[serde(skip)]
    pub icon_names: BTreeMap<char, String>,
}

pub(crate) struct Source {
    pub(super) design: Design,
    pub settings: Vec<u8>,
    pub manifest: Vec<u8>,
    pub files: BTreeMap<String, String>,
    pub fingerprint: String,
}

pub(super) fn filename(name: &str) -> bool {
    name.strip_suffix(".svg").is_some_and(|stem| {
        !stem.is_empty()
            && stem.len() <= 120
            && stem
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'_' | b'-'))
    })
}

fn check(spec: &Design, p: &Project) -> Result<(), String> {
    let page = spec.page;
    if !(1..=4000).contains(&spec.ascent)
        || spec.descent.is_some_and(|n| !(-4000..=0).contains(&n))
        || !(150..=spec.ascent).contains(&spec.cap_height)
        || !(1..=4000).contains(&spec.space)
        || !(1..=4000).contains(&page.height)
        || !(i32::from(page.top)..=i32::from(page.top) + i32::from(page.height))
            .contains(&i32::from(page.baseline))
    {
        return Err(
            "check SVG page, baseline, space, ascent, descent and cap height in outline.json"
                .into(),
        );
    }
    let mut seen = BTreeSet::new();
    for (c, width) in spec.space_widths() {
        use unicode_properties::{GeneralCategory, UnicodeGeneralCategory};
        if c.general_category() != GeneralCategory::SpaceSeparator
            || !seen.insert(c)
            || !(1..=4000).contains(&width)
        {
            return Err(format!(
                "check U+{:04X} in spaces. Use a Unicode space separator with advance 1..4000. Set U+0020 separately in space",
                c as u32
            ));
        }
    }
    let mut paths = BTreeSet::new();
    if spec.sheet.is_some() {
        paths.insert(sheet::FILE.to_owned());
    }
    for (chars, file) in &spec.drawings.0 {
        if !filename(file) {
            return Err("use a simple SVG filename in art/ with ASCII letters, digits, dash or underscore and .svg".into());
        }
        if !paths.insert(file.to_ascii_lowercase()) {
            return Err(format!(
                "repeated file {file}. Group all characters that share one drawing under a single key"
            ));
        }
        if chars.is_empty() {
            return Err("empty character group".into());
        }
        for c in chars.chars() {
            if c.is_control() || c.is_whitespace() || !seen.insert(c) {
                return Err(format!(
                    "expected distinct visible characters, check U+{:04X}",
                    c as u32
                ));
            }
        }
    }
    if seen.len() >= 65535 {
        return Err("expected at most 65533 mapped drawings".into());
    }
    if let Some(kern) = &spec.kern {
        for (pair, &delta) in &kern.0 {
            if pair.chars().count() != 2
                || pair
                    .chars()
                    .any(|c| !seen.contains(&c) || c.is_whitespace())
                || !(-1000..=1000).contains(&delta)
                || delta == 0
            {
                return Err(format!(
                    "check {pair:?} in kern. Use two mapped letters and a nonzero whole adjustment within one em"
                ));
            }
            if pair.chars().any(|c| p.tabular.contains(c)) {
                return Err(format!(
                    "check {pair:?}. Keep tabular characters out of kerning pairs"
                ));
            }
        }
    }
    if let Some(recipe) = &spec.kern_recipe {
        recipe.check(spec.kern.as_ref().map(|k| &k.0), &seen, &p.tabular)?;
    }
    spec.check_compositions(&seen, p)?;
    spec.check_attachments(&seen, p)
}

impl Design {
    pub(super) fn space_widths(&self) -> impl Iterator<Item = (char, u16)> + '_ {
        std::iter::once((' ', self.space)).chain(
            self.spaces
                .iter()
                .flat_map(|s| s.0.iter().map(|(&c, &w)| (c, w))),
        )
    }

    pub(super) fn blanks(&self) -> BTreeMap<char, Drawing> {
        self.space_widths()
            .map(|(c, width)| {
                (
                    c,
                    Drawing {
                        width,
                        ..Default::default()
                    },
                )
            })
            .collect()
    }

    // Reserve the full page depth even before a low letter is added. These
    // values are stable across revisions, independent of the current ink.
    pub fn descent(&self) -> i16 {
        self.descent.unwrap_or_else(|| {
            let page_end = i32::from(self.page.top) + i32::from(self.page.height);
            let bottom = i32::from(self.page.baseline) - page_end;
            (i32::from(self.ascent) - 1000).min(bottom) as i16
        })
    }

    pub fn load(data: &[u8], p: &Project) -> Result<Self, String> {
        let mut design: Self = parse(data, "outline.json")?;
        design.icon_names = design.check_names()?;
        check(&design, p)?;
        Ok(design)
    }
}

impl Source {
    pub fn load(dir: &Path, p: &Project) -> Result<Self, String> {
        if p.kind != "outline" || p.copyright.is_empty() {
            return Err("expected an outline project with copyright".into());
        }
        let project = read(dir, "project.json")?;
        if parse::<Project>(&project, "project.json")? != *p {
            return Err("conflict: project changed while reading outline inputs".into());
        }
        let manifest = read(dir, "outline.json")?;
        let design = Design::load(&manifest, p)?;
        let art = dir.join("art");
        if !art.symlink_metadata().is_ok_and(|m| m.is_dir()) {
            return Err("expected an art directory in the outline project".into());
        }
        let mut files = BTreeMap::new();
        let mut digests = BTreeMap::new();
        let original = design.sheet.iter().map(|_| sheet::FILE);
        for name in design
            .drawings
            .0
            .values()
            .map(String::as_str)
            .chain(original)
        {
            let path = art.join(name);
            if !path
                .symlink_metadata()
                .is_ok_and(|m| m.is_file() && m.len() <= 256 * 1024)
            {
                return Err(format!(
                    "expected art/{name} to be a regular SVG file up to 256 KiB"
                ));
            }
            let svg =
                fs::read_to_string(path).map_err(|_| format!("cannot read UTF-8 art/{name}"))?;
            digests.insert(name, digest(svg.as_bytes()));
            files.insert(name.to_owned(), svg);
        }
        if let Some(master) = &design.sheet
            && digests[sheet::FILE] != master.sha256
        {
            return Err("conflict: art/sheet.svg changed. Keep a copy of the edit, restore the accepted sheet and submit the copy using propose --sheet".into());
        }
        let fingerprint =
            digest(&serde_json::to_vec(&(digest(&project), digest(&manifest), digests)).unwrap());
        Ok(Self {
            design,
            settings: project,
            manifest,
            files,
            fingerprint,
        })
    }
    pub fn count(&self) -> usize {
        self.design
            .drawings
            .0
            .keys()
            .map(|s| s.chars().count())
            .sum::<usize>()
            + self.design.space_widths().count()
    }

    pub fn drawings(&self) -> Result<BTreeMap<char, Drawing>, String> {
        if self.design.drawings.0.is_empty() {
            return Err("empty outline project. Start with glyphry propose DIR --add GROUP NEW.svg and preview the resulting patch before applying it".into());
        }
        let mut art = self.design.blanks();
        for (chars, file) in &self.design.drawings.0 {
            let tile = self
                .design
                .drawing(chars, &self.files[file])
                .map_err(|error| format!("art/{file} ({chars}): {error}"))?;
            for path in &tile.paths {
                use kurbo::Shape;
                let ink = path.bounding_box();
                if ink.y0 < f64::from(self.design.descent()) - 1e-6
                    || ink.y1 > f64::from(self.design.ascent) + 1e-6
                {
                    return Err(format!(
                        "art/{file} ({chars}): ink exceeds line metrics. Set ascent to at least {} and descent to {} or lower in outline.json",
                        ink.y1.ceil().max(f64::from(self.design.ascent)),
                        ink.y0.floor().min(f64::from(self.design.descent()))
                    ));
                }
            }
            for c in chars.chars() {
                art.insert(c, tile.clone());
            }
        }
        if let Some(kern) = &self.design.kern {
            for (pair, adjust) in &kern.0 {
                let left = pair.chars().next().unwrap();
                if i32::from(art[&left].width) + i32::from(*adjust) <= 0 {
                    return Err(format!(
                        "kerning leaves no advance for U+{:04X}",
                        left as u32
                    ));
                }
            }
        }
        Ok(art)
    }
    pub fn confirm(&self, dir: &Path, p: &Project) -> Result<(), String> {
        if crate::project(dir)? != *p || Self::load(dir, p)?.fingerprint != self.fingerprint {
            return Err("conflict: outline inputs changed during build".into());
        }
        Ok(())
    }
}
