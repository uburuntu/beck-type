//! Pick the vertical design space before adding any artwork. The baseline
//! and units per em stay fixed across every page in the project.
use crate::write;
use serde_json::Value;
use std::path::Path;

/// Empty outline project settings, in 1,000 units per em. SVG coordinates
/// increase down from the cap area. Font metrics are relative to y=700.
#[derive(Debug, Clone, Copy)]
pub struct Canvas {
    /// Upper edge in SVG coordinates. Negative values reserve room above capitals.
    pub top: i16,
    /// Lower edge in SVG coordinates. Values over 700 leave room for descenders.
    pub bottom: i16,
    /// Optional line ascent. The default is at least 825 and covers the page.
    pub ascent: Option<u16>,
    /// Height above the baseline of a flat capital.
    pub cap_height: u16,
    /// Advance of U+0020.
    pub space: u16,
}

impl Default for Canvas {
    fn default() -> Self {
        Self {
            top: -50,
            bottom: 750,
            ascent: None,
            cap_height: 700,
            space: 220,
        }
    }
}

impl Canvas {
    /// Create a private project and a first-letter example that uses this
    /// exact page. Invalid settings do not create a project.
    pub fn init(self, dir: &Path, family: &str) -> Result<Value, String> {
        let Self {
            top,
            bottom,
            cap_height,
            space,
            ..
        } = self;
        let height = i32::from(bottom) - i32::from(top);
        if top > 0 || bottom < 700 || !(700..=4000).contains(&height) {
            return Err(
                "choose page edges spanning y=0 through the baseline at 700, up to 4000 units tall"
                    .into(),
            );
        }
        let full = 700 - top;
        let ascent = self.ascent.unwrap_or(825.max(full as u16));
        if !(full as u16..=4000).contains(&ascent) {
            return Err(format!(
                "choose an ascent between {full} and 4000 to cover this page"
            ));
        }
        if !(150..=full as u16).contains(&cap_height) || !(1..=4000).contains(&space) {
            return Err(format!(
                "choose a cap height between 150 and {full} and a space width between 1 and 4000"
            ));
        }
        let manifest = format!(
            r#"{{
  "page": {{ "top": {top}, "height": {height}, "baseline": 700 }},
  "ascent": {ascent},
  "cap_height": {cap_height},
  "space": {space},
  "drawings": {{}}
}}
"#
        );
        let guide = format!(
            include_str!("EMPTY.md"),
            top = top,
            bottom = bottom,
            height = height,
            cap = 700 - i32::from(cap_height),
            bar = 700 - (cap_height / 4).min(160)
        );
        crate::start_with(dir, family, "outline", |stage| {
            let art = stage.join("art");
            std::fs::create_dir(&art).map_err(|_| "cannot create art directory")?;
            write(
                &art,
                "README.md",
                b"Accepted SVG pages live here. Keep this directory with outline.json.\n",
            )?;
            write(stage, "outline.json", manifest.as_bytes())?;
            write(stage, "README.md", guide.as_bytes())?;
            Ok("Start with --add or --sheet. See README.md for your page and baseline")
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::outline::{measure, source::Source};
    use std::fs;

    #[test]
    fn a_personalized_first_page_survives_compilation() {
        let root = tempfile::tempdir().unwrap();
        for (name, settings, expected) in [
            ("Default", Canvas::default(), (825, -175)),
            (
                "Tall",
                Canvas {
                    top: -320,
                    bottom: 970,
                    ascent: Some(1030),
                    space: 240,
                    ..Default::default()
                },
                (1030, -270),
            ),
            (
                "Short",
                Canvas {
                    top: -120,
                    bottom: 870,
                    cap_height: 685,
                    space: 247,
                    ..Default::default()
                },
                (825, -175),
            ),
            (
                "Auto",
                Canvas {
                    top: -200,
                    bottom: 950,
                    ..Default::default()
                },
                (900, -250),
            ),
        ] {
            let dir = root.path().join(name);
            settings.init(&dir, name).unwrap();
            let src = Source::load(&dir, &crate::project(&dir).unwrap()).unwrap();
            if name == "Default" {
                assert_eq!(src.manifest, include_bytes!("empty.json"));
            }
            let d = src.design;
            assert_eq!((d.ascent, d.descent()), expected);
            assert_eq!(
                (d.space, d.cap_height),
                (settings.space, settings.cap_height)
            );
            let guide = fs::read_to_string(dir.join("README.md")).unwrap();
            let svg = guide
                .split_once("```svg\n")
                .unwrap()
                .1
                .split_once("```")
                .unwrap()
                .0;
            assert_eq!(measure(d.page, svg).unwrap(), (530, 40, 1));
        }
    }

    #[test]
    fn invalid_choices_leave_no_project() {
        let root = tempfile::tempdir().unwrap();
        let dir = root.path().join("trial");
        for canvas in [
            Canvas {
                top: i16::MIN,
                ..Default::default()
            },
            Canvas {
                bottom: i16::MAX,
                ..Default::default()
            },
            Canvas {
                top: 1,
                ..Default::default()
            },
            Canvas {
                bottom: 699,
                ..Default::default()
            },
            Canvas {
                cap_height: 751,
                ..Default::default()
            },
            Canvas {
                top: -160,
                ascent: Some(859),
                ..Default::default()
            },
            Canvas {
                space: 0,
                ..Default::default()
            },
        ] {
            assert!(canvas.init(&dir, "Trial").is_err());
            assert!(!dir.exists());
        }
    }
}
