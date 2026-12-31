//! Carry explicitly named local preview files. Never infer them by copying
//! the whole directory containing a project's private source materials.
use super::digest;
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
};

#[derive(Default, PartialEq)]
pub(super) struct Assets(BTreeMap<String, Vec<u8>>);

impl Assets {
    pub(super) fn read(dir: &Path, paths: &[String]) -> Result<Self, String> {
        let mut seen = BTreeSet::new();
        let mut files = BTreeMap::new();
        for (index, name) in paths.iter().enumerate() {
            let problem = |message: &str| format!("preview_files[{index}] {message}");
            let key = name.to_lowercase();
            if name.is_empty()
                || name.contains(['\\', ':'])
                || name
                    .split('/')
                    .any(|s| s.is_empty() || s == "." || s == "..")
            {
                return Err(problem(
                    "must be a relative path within the recipe directory",
                ));
            }
            let root = key.split('/').next().unwrap();
            if matches!(
                root,
                "base.ttf" | "font.css" | "font.woff2" | "ofl.txt" | "recipe.json" | "report.json"
            ) || (root == "index.html" && name != "index.html")
                || !seen.insert(key)
            {
                return Err(problem("duplicate or reserved preview path"));
            }
            let mut local = dir.to_path_buf();
            let mut parts = name.split('/').peekable();
            while let Some(part) = parts.next() {
                local.push(part);
                let kind = local
                    .symlink_metadata()
                    .map_err(|_| problem("cannot find a preview file"))?
                    .file_type();
                if (parts.peek().is_some() && !kind.is_dir())
                    || (parts.peek().is_none() && !kind.is_file())
                {
                    return Err(problem(
                        "expected regular preview files without symbolic links",
                    ));
                }
            }
            files.insert(
                name.clone(),
                fs::read(local).map_err(|_| problem("cannot read a preview file"))?,
            );
        }
        Ok(Self(files))
    }

    pub(super) fn report(&self, output: &mut Value) {
        if !self.0.is_empty() {
            let hashes: BTreeMap<_, _> = self
                .0
                .iter()
                .map(|(name, data)| (name, digest(data)))
                .collect();
            output["preview_sha256"] = json!(hashes);
        }
    }

    pub(super) fn install(&self, stage: &Path, fallback: &str) -> Result<(), String> {
        if !self.0.contains_key("index.html") {
            super::write(stage, "index.html", fallback.as_bytes())?;
        }
        for (name, data) in &self.0 {
            if let Some(parent) = stage.join(name).parent() {
                fs::create_dir_all(parent).map_err(|_| "cannot create preview folder")?;
            }
            super::write(stage, name, data)?;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn carries_the_listed_files_only() {
        let root = tempfile::tempdir().unwrap();
        let src = root.path();
        fs::create_dir(src.join("icons")).unwrap();
        fs::write(src.join("icons/key.svg"), "key").unwrap();
        fs::write(src.join("index.html"), "my page").unwrap();
        fs::write(src.join("other.html"), "unrelated").unwrap();
        let assets = Assets::read(src, &["index.html".into(), "icons/key.svg".into()]).unwrap();
        let stage = tempfile::tempdir().unwrap();
        assets.install(stage.path(), "default").unwrap();
        assert_eq!(
            fs::read(stage.path().join("index.html")).unwrap(),
            b"my page"
        );
        assert_eq!(
            fs::read(stage.path().join("icons/key.svg")).unwrap(),
            b"key"
        );
        assert!(!stage.path().join("other.html").exists());
        let missing = Assets::read(src, &["index.html".into(), "private-name.css".into()])
            .err()
            .unwrap();
        assert!(missing.contains("preview_files[1]"));
        assert!(!missing.contains("private-name"));
        for name in [
            "",
            ".",
            "icons",
            "icons/../index.html",
            "../index.html",
            "/index.html",
            "font.css",
            "OFL.txt",
            "BASE.TTF",
            "report.json",
            "index.html/key",
            "icons//key.svg",
            "C:\\index.html",
        ] {
            assert!(Assets::read(src, &[name.into()]).is_err());
        }
        assert!(Assets::read(src, &["index.html".into(), "index.html".into()]).is_err());
    }

    #[test]
    #[cfg(unix)]
    fn preview_paths_do_not_follow_links() {
        use std::os::unix::fs::symlink;
        let root = tempfile::tempdir().unwrap();
        let src = root.path();
        fs::write(src.join("manual.css"), "local").unwrap();
        symlink(src.join("manual.css"), src.join("alias.css")).unwrap();
        symlink(src, src.join("styles")).unwrap();
        for path in ["alias.css", "styles/manual.css"] {
            assert!(Assets::read(src, &[path.into()]).is_err());
        }
    }
}
