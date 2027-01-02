use super::{
    Archive, Check, FAMILY, FORMAT, FORMATS, LIMIT, WITH_LINT, capture, family, prepare, sheet,
};
use crate::{
    Project, digest, document::Unique, outline::source::Design, parse, start_project, write,
};
use serde_json::{Value, json};
use std::{collections::BTreeMap, fs, path::Path};

const MARKER: &str = r#"<script type="application/json" id="data">"#;

enum Contents {
    One(Box<Archive>),
    Pair(Box<family::Pair>),
}

// Only read the one inert JSON object. Do not open the page, interpret
// scripts, load external assets, extract paths or execute a recipe.
fn decode(bytes: &[u8]) -> Check<(Contents, Option<Value>)> {
    if bytes.len() > 4 * LIMIT {
        return Err("expected a handoff up to 64 MiB".into());
    }
    let text = std::str::from_utf8(bytes)
        .map_err(|_| "expected a UTF-8 handoff")?
        .trim();
    let data = if text.starts_with('<') {
        let (_, tail) = text
            .split_once(MARKER)
            .ok_or("expected a Glyphry handoff made with pack")?;
        let (payload, rest) = tail
            .split_once("</script>")
            .ok_or("incomplete handoff data")?;
        if rest.contains(MARKER) {
            return Err("expected one handoff".into());
        }
        let fields: Unique<String, Value> = parse(payload.as_bytes(), "handoff specimen")?;
        Some(json!(fields.0))
    } else {
        None
    };
    let body = match &data {
        None => text,
        Some(obj) => obj["archive"]
            .as_str()
            .ok_or("expected editable sources in the handoff")?,
    };
    if body.len() > LIMIT {
        return Err("expected at most 16 MiB of editable sources".into());
    }
    // Recognize a newer version even if it adds fields or changes the schema.
    // Never echo the incoming value, which may contain private text.
    #[derive(serde::Deserialize)]
    struct Header {
        format: String,
    }
    let header: Header = parse(body.as_bytes(), "editable handoff")?;
    if !FORMATS.contains(&header.format.as_str()) {
        return Err(format!(
            "unsupported handoff format. This Glyphry reads {}. Check the sender's Glyphry version",
            FORMATS.join(" and ")
        ));
    }
    let contents = if header.format == FAMILY {
        Contents::Pair(parse(body.as_bytes(), "master handoff")?)
    } else {
        Contents::One(parse(body.as_bytes(), "editable handoff")?)
    };
    Ok((contents, data))
}

fn validate(archive: &Archive) -> Check<()> {
    match (archive.format.as_str(), &archive.lint) {
        (FORMAT, None) => (),
        (WITH_LINT, Some(lint)) => {
            if digest(lint.text.as_bytes()) != lint.sha256 {
                return Err("received lint.json differs from its recorded digest".into());
            }
        }
        _ => return Err("mismatched lint policy and handoff format".into()),
    }
    Ok(())
}

fn instructions(p: &Project, d: &Design, files: &[String]) -> String {
    let bottom = i32::from(d.page.top) + i32::from(d.page.height);
    let mut s = format!(
        "# {}\n\nKeep `{}` with the artwork and exports. ",
        p.family,
        p.notice_name()
    );
    if p.draft {
        s.push_str("Private draft. Confirm rights before distribution. ");
    }
    s.push_str(&format!("This folder was restored from a Glyphry handoff. Its README describes the settings at that time. Check `outline.json` for later changes.\n\nThe SVG page runs from y = {} to {bottom}, with the baseline at {} and cap top at {}. Space advances {} units per 1,000.\n\n",d.page.top,d.page.baseline,i32::from(d.page.baseline)-i32::from(d.cap_height),d.space));
    if d.sheet.is_some() {
        s.push_str("Use `glyphry redraw . --sheet before.svg`. Edit a copy, keep the original, then run `glyphry propose . --sheet work.svg --from before.svg > edit.patch`. ");
        if !files.is_empty() {
            s.push_str("These accepted pages are stored separately. Keep their edits when changing shared parts.\n\n");
            for path in files {
                s.push_str(&format!("- `art/{path}`\n"));
            }
        }
        s.push_str("\n\n");
    }
    if d.icons.is_some() {
        s.push_str("Run `glyphry icons . --proof icons.html` to find each named drawing. Use `@name` for the group when redrawing an icon.\n\n");
    }
    if d.kern_recipe.is_some() {
        s.push_str("Run `glyphry kern . --recipe > fit.json` to see the accepted class rules and hand-set pairs. Edit the rules and run `glyphry kern . fit.json > fit.patch`. Use `--kern fit.json` at the end of a sheet proposal to review drawing and class changes together.\n\n");
    }
    s.push_str("To edit one page, pass a single character or code to `glyphry redraw . CHAR work.svg`. Use the returned group in full. Edit the copy, then run `glyphry propose . GROUP work.svg > edit.patch`.\n\nReview with `glyphry sheet . edit.patch --proof review.html`. Accept with `glyphry apply . edit.patch`, then make the next handoff with `glyphry pack . next.html`. Keep notes and work in progress separately.\n");
    s
}

/// Rebuild a package in a fresh directory. Regenerate omitted pages only
/// for exact group matches. Check both fingerprints and, for an HTML
/// package, its embedded specimen data before publishing the directory.
pub fn unpack(bytes: &[u8], dir: &Path) -> Check<Value> {
    restore(bytes, dir, false)
}

/// Activate the sender's lint policy when restoring a trusted handoff.
/// Refuse a handoff without the requested policy.
pub fn unpack_with_lint(bytes: &[u8], dir: &Path) -> Check<Value> {
    restore(bytes, dir, true)
}

fn restore(bytes: &[u8], dir: &Path, activate: bool) -> Check<Value> {
    let (contents, embedded) = decode(bytes)?;
    match contents {
        Contents::One(a) => single(*a, embedded, dir, activate),
        Contents::Pair(pair) => family::restore(*pair, embedded, dir, activate),
    }
}

pub(super) fn single(
    mut a: Archive,
    embedded: Option<Value>,
    dir: &Path,
    activate: bool,
) -> Check<Value> {
    validate(&a)?;
    if activate && a.lint.is_none() {
        return Err("this handoff has no lint policy. Omit --with-lint".into());
    }
    let p: Project = parse(a.project.as_bytes(), "project.json")?;
    if p.kind != "outline" || p.notice_sha256 != digest(a.notice.as_bytes()) {
        return Err("expected an outline project and its original notice".into());
    }
    let d = Design::load(a.outline.as_bytes(), &p)?;
    let mut report = Value::Null;
    start_project(dir, &p.family, |stage| {
        let mut cache = prepare::PageCache::default();
        let art = stage.join("art");
        fs::create_dir(&art).map_err(|_| "cannot create art directory")?;
        write(stage, "project.json", a.project.as_bytes())?;
        write(stage, "outline.json", a.outline.as_bytes())?;
        write(stage, p.notice_name(), a.notice.as_bytes())?;
        let panels = match (&d.sheet, &a.sheet) {
            (None, None) => BTreeMap::new(),
            (Some(m), Some(svg))
                if digest(svg.as_bytes()) == m.sha256 && svg.len() <= 256 * 1024 =>
            {
                write(&art, sheet::FILE, svg.as_bytes())?;
                cache.sheet(d.page, svg, m.cutout.as_deref())?
            }
            _ => return Err("expected the original sheet from this project".into()),
        };
        // Design::load has validated all names and case-insensitive
        // uniqueness. Only the manifest may choose output filenames.
        let mut separate = vec![];
        for (group, file) in &d.drawings.0 {
            let svg = if let Some(page) = a.drawings.remove(file) {
                separate.push(file.clone());
                page
            } else {
                panels
                    .get(group)
                    .ok_or_else(|| format!("missing drawing for art/{file}"))?
                    .page
                    .svg
                    .clone()
            };
            write(&art, file, svg.as_bytes())?;
        }
        if !a.drawings.is_empty() {
            return Err("unexpected drawing outside the project".into());
        }
        let mut guide = instructions(&p, &d, &separate);
        let policy = if let Some(lint) = &a.lint {
            let name = if activate {
                guide.push_str("\nThe sender’s review decisions are active in `lint.json`. Inspect them and run `glyphry sketch . --strict --proof review.png`.\n");
                "lint.json"
            } else {
                guide.push_str("\nThe sender’s review decisions are inactive. Read `lint.received.json`. To accept them, rename it to `lint.json` and run `glyphry sketch . --strict --proof review.png`.\n");
                "lint.received.json"
            };
            write(stage, name, lint.text.as_bytes())?;
            Some(name)
        } else {
            None
        };
        let restored = capture(stage, &mut cache, policy)?;
        if restored.report["source_sha256"] != a.source_sha256 {
            return Err("restored sources differ from the handoff fingerprint".into());
        }
        if restored.report["sha256"] != a.sha256 {
            return Err("the rebuilt TTF differs from the handoff. Check glyphry doctor and the original tool versions".into());
        }
        if embedded.is_some_and(|mut data| {
            // A previous release may have recognized fewer typed spellings.
            // Only additional verified forms can differ. Require every
            // original entry and the rest of the specimen to agree exactly.
            let current = &restored.data["forms"];
            if data["forms"]
                .as_object()
                .is_none_or(|before| before.iter().any(|(text, c)| current.get(text) != Some(c)))
            {
                return true;
            }
            data["forms"] = current.clone();
            data != restored.data
        }) {
            return Err("embedded specimen differs from the rebuilt handoff".into());
        }
        let file = format!("{}.ttf", p.family.replace(' ', ""));
        write(stage, &file, &restored.font)?;
        write(stage, "README.md", guide.as_bytes())?;
        report = restored.report;
        report["file"] = json!(file);
        if let Some(name) = policy {
            report["lint"]["file"] = json!(name);
            report["lint"]["active"] = json!(activate);
        }
        Ok("Open README.md to edit the rebuilt project")
    })?;
    Ok(report)
}
