//! Conditional edits for a group of glyphs. Resolve dependencies against a
//! single snapshot, then validate and compile the proposed source once.
use crate::{
    Document, digest,
    grid::{self, Art, Drawing},
    parse, project, read, writer,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{collections::BTreeSet, path::Path};

/// One edit in a proposal. A linked drawing includes the intended pixels
/// after the change, so external edits to the donor cannot silently win.
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Edit {
    pub target: char,
    pub before: Option<Drawing>,
    pub resolved: Option<Vec<String>>,
    pub after: Drawing,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub result: Option<Vec<String>>,
}

fn current(art: &Art, target: char) -> Result<Option<Vec<String>>, String> {
    art.contains_key(&target)
        .then(|| grid::resolve(art, target).map(Vec::from))
        .transpose()
}

/// Prepare a batch from a partial character map. Unmentioned glyphs,
/// including live aliases, must keep their current ink and advance.
pub fn propose(dir: &Path, changes: &[u8]) -> Result<Vec<Edit>, String> {
    let old = Document::load(&read(dir, "art.json")?)?.art;
    let changes = Document::load(changes)
        .map_err(|e| e.replace("art.json", "changes file"))?
        .art;
    propose_art(&old, changes)
}

pub(crate) fn propose_art(old: &Art, changes: Art) -> Result<Vec<Edit>, String> {
    let mut candidate = old.clone();
    candidate.extend(changes.clone());
    let mut edits = Vec::with_capacity(changes.len());
    for (target, after) in changes {
        let result = match &after {
            Drawing::Rows(_) => None,
            Drawing::Link(_) => current(&candidate, target)?,
        };
        edits.push(Edit {
            target,
            before: old.get(&target).cloned(),
            resolved: current(old, target)?,
            after,
            result,
        });
    }
    plan(old, &edits)?;
    Ok(edits)
}

fn targets(chars: &BTreeSet<char>) -> String {
    chars
        .iter()
        .map(|c| format!("U+{:04X}", *c as u32))
        .collect::<Vec<_>>()
        .join(", ")
}

pub(crate) fn plan(old: &Art, edits: &[Edit]) -> Result<Art, String> {
    if edits.is_empty() {
        return Err("expected at least one edit".into());
    }
    let mut named = BTreeSet::new();
    let mut conflicts = BTreeSet::new();
    for edit in edits {
        let c = edit.target;
        if !named.insert(c) {
            return Err(format!("duplicate target U+{:04X}", c as u32));
        }
        if old.get(&c) != edit.before.as_ref() || current(old, c)? != edit.resolved {
            conflicts.insert(c);
        }
    }
    if !conflicts.is_empty() {
        return Err(format!(
            "conflict: target changed since proposal at {}",
            targets(&conflicts)
        ));
    }
    let mut art = old.clone();
    for edit in edits {
        art.insert(edit.target, edit.after.clone());
    }
    for edit in edits {
        let c = edit.target;
        let new = grid::resolve(&art, c)?;
        grid::validate(c, new)?;
        if (matches!(edit.after, Drawing::Link(_)) || edit.result.is_some())
            && edit.result.as_deref() != Some(new)
        {
            return Err(format!(
                "conflict: linked result changed at U+{:04X}",
                c as u32
            ));
        }
    }
    let mut protected = BTreeSet::new();
    for &c in old.keys() {
        let a = grid::resolve(old, c)?;
        let b = grid::resolve(&art, c)?;
        if !named.contains(&c) && a != b {
            protected.insert(c);
        }
        if a.first().map(String::len) != b.first().map(String::len) {
            return Err(format!("edit would change advance at U+{:04X}", c as u32));
        }
    }
    if !protected.is_empty() {
        return Err(format!(
            "edit would change linked {}. Include those tiles in the proposal or detach them first",
            targets(&protected)
        ));
    }
    Ok(art)
}

/// A checked in-memory build. No files have been changed yet.
pub struct Preview {
    pub font: Vec<u8>,
    /// Replacement artwork. For a multi-page outline edit, a JSON object
    /// mapping filenames in art/ to the complete replacement SVG strings.
    /// For a spacing edit this is the revised outline.json manifest.
    /// For new files or combined edits it maps project-relative paths
    /// to replacement text, including the revised manifest.
    pub source: Vec<u8>,
    pub file: String,
    pub edited: BTreeSet<char>,
    pub protected: usize,
    /// Pair values are independent of direct edits to the glyphs.
    pub pairs: std::collections::BTreeMap<String, crate::outline::spacing::Change>,
}
impl Preview {
    pub fn report(&self) -> Value {
        let mut report = json!({"source_sha256":digest(&self.source),"file":self.file,"sha256":digest(&self.font),"protected":self.protected,"targets":self.edited});
        if !self.pairs.is_empty() {
            report["pairs"] = json!(self.pairs);
        }
        report
    }
}

pub(crate) struct Checked {
    pub art: Art,
    pub edits: Vec<Edit>,
    pub composition: Option<crate::marks::Receipt>,
}

/// Validate the original project and all inputs before either a graphical
/// review or a build. Check bases again on the final candidate in case an
/// artist included a donor in the group.
pub(crate) fn checked(old: &Art, data: &[u8]) -> Result<Checked, String> {
    #[derive(Deserialize)]
    #[serde(untagged)]
    enum Input {
        Group(crate::marks::Proposal),
        List(Vec<Edit>),
        Single(Edit),
    }
    let (edits, composition) = match parse(data, "patch")? {
        Input::Group(group) => {
            if group.edits.is_empty() {
                return Err("nothing to apply. Check protected and unchanged letters".into());
            }
            group.composition.check(old)?;
            (group.edits, Some(group.composition))
        }
        Input::List(edits) => (edits, None),
        Input::Single(edit) => (vec![edit], None),
    };
    let art = plan(old, &edits)?;
    if let Some(source) = &composition {
        source.check(&art)?
    }
    Ok(Checked {
        art,
        edits,
        composition,
    })
}

fn prepare(
    dir: &Path,
    p: &crate::Project,
    snapshot: &[u8],
    data: &[u8],
) -> Result<Preview, String> {
    if p.kind == "repair" {
        return crate::repair::prepare(dir, p, snapshot, data);
    }
    let document = Document::load(snapshot)?;
    let Checked { art, edits, .. } = checked(&document.art, data)?;
    let changes = edits
        .into_iter()
        .map(|e| (e.target, e.after))
        .collect::<Art>();
    let revised = document.replace(&changes);
    if Document::load(&revised)?.art != art {
        return Err("failed to preserve artwork".into());
    }
    let font = p.grid(&art)?;
    Ok(Preview {
        source: revised,
        font,
        file: format!("{}.ttf", p.family.replace(' ', "")),
        protected: art.len() - changes.len(),
        pairs: Default::default(),
        edited: changes.into_keys().collect(),
    })
}

fn snapshot(dir: &Path, p: &crate::Project) -> Result<(&'static str, Vec<u8>), String> {
    let name = match p.kind.as_str() {
        "repair" => "additions.json",
        "grid" => "art.json",
        _ => return Err("expected grid or repair".into()),
    };
    Ok((name, read(dir, name)?))
}

/// Compile a grid, outline or repair proposal for review without changing the project.
pub fn preview(dir: &Path, data: &[u8]) -> Result<Preview, String> {
    preview_for(dir, &project(dir)?, data)
}

fn preview_for(dir: &Path, p: &crate::Project, data: &[u8]) -> Result<Preview, String> {
    if p.kind == "outline" {
        return crate::outline::preview(dir, p, data);
    }
    let (_, snapshot) = snapshot(dir, p)?;
    prepare(dir, p, &snapshot, data)
}

/// Try a proposal in the target app before accepting it. Writes the
/// checked TTFs and notice together in a fresh directory. Families also
/// include the same stylesheet as an accepted build. Leaves the project,
/// installed exports and proposal untouched. Keep drafts private.
pub fn preview_fonts(dir: &Path, data: &[u8], dest: &Path) -> Result<Value, String> {
    let fresh = || match dest.symlink_metadata() {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(()),
        _ => Err("choose a new preview directory"),
    };
    fresh()?;
    let p = project(dir)?;
    let parent = dest
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let stage = tempfile::tempdir_in(parent).map_err(|_| "cannot stage preview fonts")?;
    let save = |name: &str, bytes: &[u8]| crate::write(stage.path(), name, bytes);
    let mut report = if p.kind == "family" {
        let candidate = crate::family::preview_for(dir, &p, data)?;
        for (name, bytes) in candidate.files() {
            save(name, bytes)?;
        }
        candidate.report()
    } else {
        let candidate = preview_for(dir, &p, data)?;
        save(&candidate.file, &candidate.font)?;
        candidate.report()
    };
    let name = p.notice_name();
    let notice = read(dir, name)?;
    if digest(&notice) != p.notice_sha256 || project(dir)? != p {
        return Err("conflict: notice or project changed during preview".into());
    }
    save(name, &notice)?;
    report["notice"] = json!(name);
    report["notice_sha256"] = json!(p.notice_sha256);
    report["directory"] = json!(dest.to_str().ok_or("choose a UTF-8 preview path")?);
    fresh()?;
    std::fs::rename(stage.path(), dest).map_err(|_| "cannot create preview directory")?;
    Ok(report)
}

/// Apply a single edit or a list of edits to the current artwork. Conflicts
/// and validation errors reject the entire proposal before either file changes.
pub fn apply(dir: &Path, data: &[u8]) -> Result<Value, String> {
    let _guard = writer(dir)?;
    let p = project(dir)?;
    if p.kind == "family" {
        return crate::family::apply_locked(dir, &p, data);
    }
    if p.kind == "outline" {
        return crate::outline::apply_locked(dir, &p, data);
    }
    let (name, snapshot) = snapshot(dir, &p)?;
    let preview = prepare(dir, &p, &snapshot, data)?;
    let changed = Replacement {
        name,
        before: Some(&snapshot),
        after: &preview.source,
    };
    install(dir, &[changed], &preview, || {
        if p.kind == "repair" {
            crate::repair::confirm(dir, &p, &snapshot)?;
        }
        Ok(())
    })
}

pub(crate) struct Replacement<'a> {
    pub name: &'a str,
    /// None creates a new file and must never replace an existing one.
    pub before: Option<&'a [u8]>,
    pub after: &'a [u8],
}

// Stage every new file and the original artwork before the first rename.
// A failed installation can then restore pages without allocating more space.
// External editors need not honor the writer lock. Recheck before replacing
// each page, and never roll a manual correction back on failure.
pub(crate) fn install(
    dir: &Path,
    changes: &[Replacement<'_>],
    preview: &Preview,
    confirm: impl FnOnce() -> Result<(), String>,
) -> Result<Value, String> {
    use std::io::Write;
    fn stage(dir: &Path, bytes: &[u8]) -> Result<tempfile::TempPath, String> {
        let mut file = tempfile::NamedTempFile::new_in(dir).map_err(|_| "cannot stage revision")?;
        file.write_all(bytes).map_err(|_| "cannot stage revision")?;
        Ok(file.into_temp_path())
    }
    let mut staged = Vec::new();
    for change in changes {
        let path = dir.join(change.name);
        let parent = path.parent().ok_or("invalid revision path")?;
        staged.push((
            change,
            change.before.map(|b| stage(parent, b)).transpose()?,
            stage(parent, change.after)?,
        ));
    }
    let font = stage(dir, &preview.font)?;
    confirm()?;
    let mut installed = Vec::new();
    let current = |name: &str, bytes: &[u8]| {
        dir.join(name).symlink_metadata().is_ok_and(|m| m.is_file())
            && read(dir, name).is_ok_and(|v| v == bytes)
    };
    let result = (|| {
        for (change, old, next) in staged {
            let path = dir.join(change.name);
            if let Some(before) = change.before {
                if !current(change.name, before) {
                    return Err("conflict: project changed during build".to_string());
                }
                next.persist(path)
                    .map_err(|_| format!("cannot replace {}", change.name))?;
            } else {
                next.persist_noclobber(path)
                    .map_err(|_| format!("conflict: cannot create {}", change.name))?;
            }
            installed.push((change, old));
        }
        if !changes.iter().all(|c| current(c.name, c.after)) {
            return Err("conflict: artwork changed during install".into());
        }
        font.persist(dir.join(&preview.file))
            .map_err(|_| format!("cannot replace {}", preview.file))?;
        Ok(preview.report())
    })();
    if let Err(mut error) = result {
        for (change, old) in installed.into_iter().rev() {
            let path = dir.join(change.name);
            if !current(change.name, change.after)
                || match old {
                    Some(saved) => saved.persist(path).is_err(),
                    None => std::fs::remove_file(path).is_err(),
                }
            {
                error.push_str(&format!(". Check {} before rebuilding", change.name));
            }
        }
        return Err(error);
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::init;
    use std::fs;

    fn rows(ink: &str) -> Drawing {
        Drawing::Rows(vec![ink.into(); 16])
    }
    fn write_art(dir: &Path, art: &Art) {
        fs::write(dir.join("art.json"), serde_json::to_vec(art).unwrap()).unwrap();
    }
    #[test]
    fn shared_redraw_is_explicit_and_tracks_the_new_donor() {
        let root = tempfile::tempdir().unwrap();
        let dir = root.path().join("links");
        init(&dir, "Links").unwrap();
        let mut art = Art::from([
            ('A', rows("##.")),
            ('А', Drawing::Link('A')),
            ('Δ', Drawing::Link('А')),
        ]);
        write_art(&dir, &art);
        let mut edits = Art::from([('A', rows(".##"))]);
        let prepare = |map: &Art| propose(&dir, &serde_json::to_vec(map).unwrap());
        let error = prepare(&edits).err().unwrap();
        assert!(error.contains("U+0394") && error.contains("U+0410"));
        edits.insert('А', Drawing::Link('A'));
        edits.insert('Δ', Drawing::Link('А'));
        let pending = prepare(&edits).unwrap();
        let after = plan(&art, &pending).unwrap();
        assert_eq!(grid::resolve(&after, 'Δ').unwrap()[0], ".##");
        assert_eq!(after[&'А'], Drawing::Link('A'));
        let alias = prepare(&Art::from([('Z', Drawing::Link('А'))])).unwrap();
        art.insert('A', rows("#.#"));
        assert!(
            plan(&art, &alias)
                .unwrap_err()
                .contains("linked result changed")
        );
        assert!(plan(&art, &pending).unwrap_err().contains("U+0410"));
    }
    #[test]
    fn two_conflicts_reject_every_target_before_compiling() {
        let root = tempfile::tempdir().unwrap();
        let dir = root.path().join("three");
        init(&dir, "Three").unwrap();
        let original = Art::from([('X', rows("##.")), ('Y', rows("##.")), ('Z', rows("##."))]);
        write_art(&dir, &original);
        let change = original.keys().map(|&c| (c, rows(".##"))).collect::<Art>();
        let pending = propose(&dir, &serde_json::to_vec(&change).unwrap()).unwrap();
        let duplicate = [&pending[0], &pending[0]];
        assert!(
            apply(&dir, &serde_json::to_vec(&duplicate).unwrap())
                .unwrap_err()
                .contains("duplicate")
        );
        assert!(apply(&dir, b"[]").unwrap_err().contains("at least one"));
        let mut manual = original.clone();
        manual.insert('X', rows("#.#"));
        manual.insert('Z', rows("###"));
        write_art(&dir, &manual);
        let old = read(&dir, "art.json").unwrap();
        let err = apply(&dir, &serde_json::to_vec(&pending).unwrap()).unwrap_err();
        assert_eq!(
            err,
            "conflict: target changed since proposal at U+0058, U+005A"
        );
        assert_eq!(read(&dir, "art.json").unwrap(), old);
        assert!(!dir.join("Three.ttf").exists());
    }
    #[test]
    fn mixed_edits_preserve_raw_neighbors_and_spacing() {
        let original = br#"{ "B": "A", "C" : ["..."], "A":"Z", "Z":"C" }"#;
        let source = Document::load(original).unwrap();
        let changes = Art::from([
            ('B', rows("#.#")),
            ('A', rows("##.")),
            ('D', Drawing::Link('C')),
            ('E', Drawing::Link('D')),
        ]);
        let bytes = source.replace(&changes);
        let modified = Document::load(&bytes).unwrap();
        assert_eq!(modified.art.len(), 6);
        assert!(
            std::str::from_utf8(&bytes)
                .unwrap()
                .contains(r#", "C" : ["..."], "A":"#)
        );
        for (key, drawing) in changes {
            assert_eq!(modified.art[&key], drawing);
        }
    }
}
