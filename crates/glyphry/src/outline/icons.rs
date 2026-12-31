//! Named, private-use drawings. Keep the editable SVG as the accepted
//! page. Resolve its layers in memory when measuring or compiling.
use super::{Drawing, Item, Page, Request, Source, edit, manifest, prepare, source::Design, svg};
use crate::{document::Unique, parse, parse_codepoint, project};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
};

mod proof;
#[cfg(test)]
mod tests;
pub use proof::{Specimen, review};

type Check<T> = Result<T, String>;

/// Labels stay with the mapping. A different display language in a game
/// can use the same stable name to find its own translation.
#[derive(Clone, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Definition {
    pub code: String,
    pub label: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub cutout: Option<String>,
}

impl Definition {
    fn character(&self) -> Check<char> {
        let c = parse_codepoint(&self.code)?;
        if !matches!(c as u32, 0xe000..=0xf8ff|0xf0000..=0xffffd|0x100000..=0x10fffd) {
            return Err("use a private-use code such as U+E120 for an icon".into());
        }
        if self.label.trim().is_empty()
            || self.label.chars().count() > 96
            || self.label.chars().any(char::is_control)
        {
            return Err("give the icon a readable label of up to 96 characters".into());
        }
        Ok(c)
    }
    fn draw(&self, page: Page, raw: &str) -> Check<Drawing> {
        // Preserve point order on a page that already meets the flat
        // outline contract. A cutter requires interpreting paint order.
        if self.cutout.is_none()
            && let Ok(flat) = svg::parse(&page, raw)
        {
            return Ok(flat);
        }
        let svg = prepare::layered(page, raw, self.cutout.as_deref())?;
        svg::parse(&page, &svg)
    }
}

fn valid_name(name: &str) -> Check<()> {
    if name.len() > 48
        || !name.starts_with(|c: char| c.is_ascii_lowercase())
        || !name
            .bytes()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'-')
    {
        return Err("start each icon name with a lowercase letter. Use up to 48 lowercase ASCII letters, digits and dashes".into());
    }
    Ok(())
}

impl Design {
    fn definitions(&self) -> impl Iterator<Item = (&String, &Definition)> {
        self.icons.iter().flat_map(|items| items.0.iter())
    }

    pub(super) fn check_names(&self) -> Check<BTreeMap<char, String>> {
        let mut codes = BTreeMap::new();
        for (name, def) in self.definitions() {
            valid_name(name)?;
            let c = def.character()?;
            if codes.insert(c, name.clone()).is_some()
                || !self.drawings.0.contains_key(&c.to_string())
            {
                return Err(format!("{name} needs its own drawing at {}", def.code));
            }
        }
        Ok(codes)
    }

    pub(super) fn drawing(&self, group: &str, raw: &str) -> Check<Drawing> {
        if let Ok(c) = group.parse::<char>()
            && let Some(name) = self.icon_names.get(&c)
            && let Some(def) = self.icons.as_ref().and_then(|defs| defs.0.get(name))
        {
            return def
                .draw(self.page, raw)
                .map_err(|e| format!("{name} ({}): {e}", def.code));
        }
        svg::parse(&self.page, raw)
    }
}

/// Resolve an exact icon name. The code remains the stable identity in
/// a font, even if a caller rearranges the icons for display.
pub fn resolve(dir: &Path, name: &str) -> Check<char> {
    valid_name(name)?;
    let source = Source::load(dir, &project(dir)?)?;
    source
        .design
        .definitions()
        .find(|(n, _)| *n == name)
        .ok_or_else(|| format!("no icon named {name}. List names with glyphry icons DIR"))?
        .1
        .character()
}

/// An immutable name and code, always accompanied by a checked addition
/// or by a matching original for a previously flattened single glyph.
#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Registration {
    pub icon: String,
    pub definition: Definition,
}

pub(super) fn registrations<'a>(
    design: &Design,
    items: &'a [Item],
) -> Check<BTreeMap<String, &'a Registration>> {
    let mut names: BTreeSet<_> = design.definitions().map(|(n, _)| n.as_str()).collect();
    let mut records = BTreeMap::new();
    for item in items {
        if let Item::Icon(r) = item {
            valid_name(&r.icon)?;
            let c = r.definition.character()?;
            if !names.insert(&r.icon)
                || design.icon_names.contains_key(&c)
                || records.insert(c.to_string(), r).is_some()
            {
                return Err(format!(
                    "icon names and codes must be unique. Check {} ({})",
                    r.icon, r.definition.code
                ));
            }
        }
    }
    Ok(records)
}

pub(super) fn adopt(
    source: &Source,
    record: &Registration,
    group: &str,
    raw: &str,
) -> Check<String> {
    let design = &source.design;
    let name = design
        .drawings
        .0
        .get(group)
        .ok_or("register one independently mapped icon at a time")?;
    let accepted = &source.files[name];
    // Geometry alone cannot tell us whether we would erase annotations
    // or a hand-maintained flat source.
    if accepted != raw
        && *accepted != prepare::layered(design.page, raw, record.definition.cutout.as_deref())?
    {
        return Err(format!(
            "{} already has a different drawing at {}. Keep the accepted SVG or supply the exact original used to prepare it",
            record.icon, record.definition.code
        ));
    }
    let current = design.drawing(group, accepted)?;
    let proposed = record.definition.draw(design.page, raw)?;
    if current.width != proposed.width || current.contours != proposed.contours {
        return Err(format!(
            "{} already has a different drawing at {}. Register the matching original before proposing an edit",
            record.icon, record.definition.code
        ));
    }
    Ok(name.clone())
}

// Insert new entries at the end of the existing object without rewriting
// hand-edited keys, whitespace or escapes.
pub(super) fn append(raw: &[u8], records: &BTreeMap<String, &Registration>) -> Check<Vec<u8>> {
    let text = std::str::from_utf8(raw).map_err(|_| "expected UTF-8 outline.json")?;
    let fields = manifest::object(text)?;
    let newline = if text.contains("\r\n") {
        "\r\n"
    } else if text.contains('\n') {
        "\n"
    } else {
        ""
    };
    let (target, prefix, suffix) = if let Some(icons) = fields.get("icons") {
        (icons.get(), "".to_owned(), "".to_owned())
    } else {
        (
            text,
            format!("{newline}  \"icons\": {{"),
            format!("{newline}  }}"),
        )
    };
    let values = manifest::object(target)?;
    let end = values
        .values()
        .map(|v| manifest::start(text, v) + v.get().len())
        .max()
        .unwrap_or_else(|| (target.as_ptr() as usize - text.as_ptr() as usize) + 1);
    let mut new = String::new();
    if !values.is_empty() {
        new.push(',');
    }
    new.push_str(&prefix);
    for (i, item) in records.values().enumerate() {
        if i > 0 {
            new.push(',');
        }
        new.push_str(&format!(
            "{newline}    \"{}\": {}",
            item.icon,
            serde_json::to_string(&item.definition).unwrap()
        ));
    }
    new.push_str(&suffix);
    let mut result = text.to_owned();
    result.insert_str(end, &new);
    Ok(result.into_bytes())
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Entry {
    code: String,
    label: String,
    before: Option<String>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Sheet {
    icons: Unique<String, Entry>,
    cutout: Option<String>,
    #[serde(default)]
    tabular: bool,
}

/// Create a proposal from a JSON icon list and sibling NAME.svg drawings.
/// Existing unrelated pages stay in place. Unchanged named entries are
/// skipped. An older flat drawing may be registered only if every font
/// point and the advance survive.
pub fn propose(dir: &Path, list: &Path) -> Check<Vec<Item>> {
    let data = read(list)?;
    let sheet: Sheet = parse(data.as_bytes(), "icon list")?;
    if !(1..=256).contains(&sheet.icons.0.len()) {
        return Err("list 1 to 256 icons".into());
    }
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let mut raw = BTreeMap::new();
    let mut actions = Vec::new();
    let mut records = vec![];
    let mut fixed = String::new();
    for (name, row) in sheet.icons.0 {
        valid_name(&name)?;
        let mut def = Definition {
            code: row.code,
            label: row.label,
            cutout: sheet.cutout.as_deref().map(prepare::color).transpose()?,
        };
        let c = def.character().map_err(|e| format!("{name}: {e}"))?;
        def.code = format!("U+{:04X}", c as u32);
        let key = c.to_string();
        let old = source.design.drawings.0.get(&key);
        let path = list.with_file_name(format!("{name}.svg"));
        let svg = read(&path).map_err(|e| format!("{name}.svg: {e}"))?;
        if sheet.tabular && old.is_some() && !p.tabular.contains(c) {
            return Err(format!(
                "only new icons may join the fixed-width set. Check {name}"
            ));
        }
        let same = old.is_some_and(|file| source.files[file] == svg);
        raw.insert(path.clone(), svg);
        if let Some((_, prev)) = source
            .design
            .icons
            .as_ref()
            .and_then(|defs| defs.0.get_key_value(&name))
        {
            if prev != &def {
                return Err(format!(
                    "keep the name, code, label and cutout for {name} ({})",
                    prev.code
                ));
            }
            if same {
                continue;
            }
            let digest = crate::digest(source.files[old.unwrap()].as_bytes());
            if row.before.as_deref() != Some(&digest) {
                return Err(format!(
                    "conflict: check the accepted {name}. Use glyphry icons DIR to review its source_sha256 before setting before, or edit @{name} individually"
                ));
            }
        } else {
            if row.before.is_some() {
                return Err(format!(
                    "no named {name} to revise. Omit before for a new icon"
                ));
            }
            records.push(Item::Icon(Registration {
                icon: name,
                definition: def,
            }));
        }
        if sheet.tabular && old.is_none() {
            fixed.push(c);
        }
        actions.push((key, path, old.is_none()));
    }
    let mut requests: Vec<_> = actions
        .iter()
        .map(|(key, path, add)| {
            let data = raw[path].as_bytes();
            if *add {
                Request::Add(key, data)
            } else {
                Request::Redraw(key, data)
            }
        })
        .collect();
    if requests.is_empty() {
        return Err("these icons already match their accepted sources".into());
    }
    if !fixed.is_empty() {
        requests.push(Request::Tabular(&fixed));
    }
    let items = edit::capture(
        dir,
        p,
        source,
        &requests,
        None,
        records,
        &mut Default::default(),
    )?;
    if read(list)? != data || raw.iter().any(|(path, svg)| read(path).as_ref() != Ok(svg)) {
        return Err("conflict: the icon list or a drawing changed".into());
    }
    Ok(items)
}

fn read(path: &Path) -> Check<String> {
    if !path
        .symlink_metadata()
        .is_ok_and(|m| m.is_file() && m.len() <= 256 * 1024)
    {
        return Err("expected a regular file up to 256 KiB beside the icon list".into());
    }
    fs::read_to_string(path).map_err(|_| "expected a UTF-8 icon list or SVG".into())
}
