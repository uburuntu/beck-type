//! Extend a pinned Regular TrueType font. Existing letters are protected
//! from additions. Only explicit redraws can replace a source outline.

pub mod anchors;
pub mod redraw;
mod rows;
use anchors::Anchor;
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Recipe {
    source_sha256: String,
    additions: Vec<Addition>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    anchors: Vec<Anchor>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    redraws: Vec<redraw::Edit>,
}

#[derive(Deserialize, Serialize, PartialEq)]
#[serde(untagged, deny_unknown_fields)]
enum Addition {
    Copy {
        character: char,
        copy: char,
    },
    Draw {
        character: char,
        metrics: char,
        outline: Vec<[i16; 2]>,
    },
}

impl Recipe {
    fn validate(&self, source: &[u8]) -> Result<(), String> {
        if super::digest(source) != self.source_sha256 {
            return Err("source digest differs from additions.json".into());
        }
        let face = ttf_parser::Face::parse(source, 0).map_err(|_| "invalid source font")?;
        let mut seen = BTreeSet::new();
        for addition in &self.additions {
            let (character, donor) = match addition {
                Addition::Copy { character, copy } => (*character, *copy),
                Addition::Draw {
                    character,
                    outline,
                    metrics,
                } => {
                    // TrueType outer contours turn clockwise in y-up coordinates.
                    let area: i64 = outline
                        .iter()
                        .zip(outline.iter().cycle().skip(1))
                        .map(|(&[x, y], &[u, v])| {
                            i64::from(x) * i64::from(v) - i64::from(y) * i64::from(u)
                        })
                        .sum();
                    if area >= 0 {
                        return Err(format!(
                            "U+{:04X} needs a clockwise outer contour",
                            *character as u32
                        ));
                    }
                    (*character, *metrics)
                }
            };
            if face.glyph_index(character).is_some() {
                return Err(format!("refusing to overwrite U+{:04X}", character as u32));
            }
            let id = face
                .glyph_index(donor)
                .ok_or_else(|| format!("missing donor U+{:04X}", donor as u32))?;
            match addition {
                Addition::Copy { .. } => {
                    super::check_glyph(&face, character, id)?;
                }
                Addition::Draw { outline, .. } => {
                    // Only metrics are borrowed. A space can supply a valid
                    // advance and bearing for a new, visible drawing.
                    super::check_ink(character, true)?;
                    super::check_advance(character, face.glyph_hor_advance(id))?;
                    if outline.iter().map(|p| p[0]).min() != face.glyph_hor_side_bearing(id) {
                        return Err(format!(
                            "U+{:04X} must retain the donor left bearing {:?}",
                            character as u32,
                            face.glyph_hor_side_bearing(id)
                        ));
                    }
                }
            }
            if !(0x20..0xffff).contains(&(character as u32)) || !seen.insert(character) {
                return Err(format!(
                    "expected a unique BMP addition, got U+{:04X}",
                    character as u32
                ));
            }
        }
        Ok(())
    }
}

/// Add characters or mark attachments to a static Regular or a variable font
/// with a Regular default. Returns a renamed static TTF. Requires python3 with
/// FontTools installed in the interpreter environment (see the workspace lock).
///
/// Pass the contents of an additions.json recipe. Each addition either copies
/// a letter or draws one clockwise polygon using a donor's horizontal metrics.
/// Whitespace must stay blank and other additions need a nonempty outline.
/// Nonspacing and enclosing marks may use a zero advance. All axes are
/// pinned to their defaults. Optional anchors position individual marks
/// after additions, without changing existing drawings or advances.
/// For a static font, an explicit `redraws` array opts into retaining
/// existing glyph slots and replacing only approved outlines. An empty
/// array produces the baseline under the new family name.
/// Review and carry the source license when distributing the result.
pub fn build(source: &[u8], family: &str, additions: &str) -> Result<Vec<u8>, String> {
    let recipe: Recipe = super::parse(additions.as_bytes(), "additions.json")?;
    if recipe.additions.is_empty() && recipe.anchors.is_empty() || !recipe.redraws.is_empty() {
        redraw::source_face(source)?;
    }
    let base = positioned(source, family, &recipe)?;
    finalize(source, base, &recipe)
}

pub(crate) fn current(dir: &std::path::Path, p: &crate::Project) -> Result<Vec<u8>, String> {
    let snapshot = crate::read(dir, "additions.json")?;
    let font = build(
        &crate::read(dir, "base.ttf")?,
        &p.family,
        std::str::from_utf8(&snapshot).map_err(|_| "invalid additions.json")?,
    )?;
    confirm(dir, p, &snapshot)?;
    Ok(font)
}

fn positioned(source: &[u8], family: &str, recipe: &Recipe) -> Result<Vec<u8>, String> {
    let base = compile_base(source, family, recipe)?;
    if recipe.anchors.is_empty() {
        Ok(base)
    } else {
        anchors::place(&base, &recipe.anchors)
    }
}

// Copy the original donors and attach marks before applying any redraws.
// Every subsequent revision starts from this same positioned baseline.
fn finalize(source: &[u8], base: Vec<u8>, recipe: &Recipe) -> Result<Vec<u8>, String> {
    if recipe.redraws.is_empty() {
        return Ok(base);
    }
    let font = redraw::compile(source, base, &recipe.redraws)?;
    if !recipe.anchors.is_empty() {
        let face = rustybuzz::Face::from_slice(&font, 0).ok_or("invalid repaired font")?;
        anchors::verify(&face, &recipe.anchors, true)?;
    }
    Ok(font)
}

// Resolve mark placement against the exact renamed, instantiated face,
// after adding any new bases or marks.
fn compile_base(source: &[u8], family: &str, recipe: &Recipe) -> Result<Vec<u8>, String> {
    recipe.validate(source)?;
    let face = ttf_parser::Face::parse(source, 0).map_err(|_| "invalid source font")?;
    if face.tables().glyf.is_none() || face.tables().os2.is_none() {
        return Err("expected a TrueType source with glyf and OS/2 tables".into());
    }
    if face.weight().to_number() != 400
        || face
            .variation_axes()
            .into_iter()
            .any(|axis| axis.tag == ttf_parser::Tag::from_bytes(b"wght") && axis.def_value != 400.0)
    {
        return Err("repair requires a Regular face with default weight 400".into());
    }
    if family.trim().is_empty()
        || family.len() > 55
        || !family
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || c == ' ' || c == '-')
    {
        return Err("use a short ASCII family name with letters, digits, spaces or hyphens".into());
    }
    let expected = super::compare::Changes {
        added: recipe
            .additions
            .iter()
            .map(|addition| match addition {
                Addition::Copy { character, .. } | Addition::Draw { character, .. } => *character,
            })
            .collect(),
        ..Default::default()
    };
    let mut input = serde_json::to_vec(&(family, &recipe.additions)).unwrap();
    input.push(b'\n');
    input.extend_from_slice(source);
    let output = super::python(include_str!("repair.py"), &input)?;
    if super::compare::fonts(source, &output)?.changes != expected {
        return Err("unexpected change to mapped drawings or metrics during repair".into());
    }
    // A new mapping by itself does not prove the new letter is usable.
    let reopened = ttf_parser::Face::parse(&output, 0).map_err(|_| "invalid repaired font")?;
    for c in expected.added {
        let id = reopened
            .glyph_index(c)
            .ok_or_else(|| format!("missing addition U+{:04X}", c as u32))?;
        super::check_glyph(&reopened, c, id)?;
    }
    Ok(output)
}

/// Does this directory hold a repair of an existing face?
pub fn is_repair(dir: &std::path::Path) -> Result<bool, String> {
    Ok(crate::project(dir)?.kind == "repair")
}

/// Create an editable derivative of a static OFL Regular TTF under a new
/// family name. The caller must check attribution and reserved names.
/// Both input files are retained verbatim. No drawing is replaced.
pub fn init(
    dir: &std::path::Path,
    family: &str,
    source: &[u8],
    notice: &[u8],
) -> Result<serde_json::Value, String> {
    use crate::{digest, write};
    use serde_json::json;
    use ttf_parser::name_id;
    crate::start_project(dir, family, |stage| {
        if !String::from_utf8_lossy(notice).contains("SIL OPEN FONT LICENSE Version 1.1") {
            return Err("provide the source's original OFL 1.1 notice".into());
        }
        let face = redraw::source_face(source)?;
        let ps = format!("{}-Regular", family.replace(' ', ""));
        if face.names().into_iter().any(|n| {
            matches!(
                n.name_id,
                name_id::FAMILY | name_id::TYPOGRAPHIC_FAMILY | name_id::POST_SCRIPT_NAME
            ) && n
                .to_string()
                .is_some_and(|s| s.eq_ignore_ascii_case(family) || s.eq_ignore_ascii_case(&ps))
        }) {
            return Err("choose a different family name for the derivative".into());
        }
        let required = crate::web::codes(&face)?
            .into_iter()
            .filter_map(char::from_u32)
            .filter(|c| !c.is_control())
            .find(|&c| {
                face.glyph_index(c)
                    .is_some_and(|id| crate::check_glyph(&face, c, id).is_ok())
            })
            .ok_or("no usable source mappings")?;
        let project = json!({"family":family,"kind":"repair","required":required,"notice_sha256":digest(notice)});
        let recipe = json!({"source_sha256":digest(source),"additions":[],"redraws":[]});
        let data = serde_json::to_string_pretty(&recipe).unwrap();
        let baseline = build(source, family, &data)?;
        write(stage, "base.ttf", source)?;
        write(stage, "OFL.txt", notice)?;
        write(
            stage,
            "project.json",
            &serde_json::to_vec_pretty(&project).unwrap(),
        )?;
        write(stage, "additions.json", data.as_bytes())?;
        write(stage, "README.md", include_bytes!("repair/REDRAW.md"))?;
        crate::project(stage)?.check(&baseline)?;
        Ok("Run glyphry redraw on a single character. See README.md for a reversible review.")
    })
}

fn fingerprint(
    dir: &std::path::Path,
    p: &crate::Project,
    snapshot: &[u8],
) -> Result<String, String> {
    use crate::{digest, parse};
    let settings = crate::read(dir, "project.json")?;
    // project.json pins the OFL and additions.json pins base.ttf. Both
    // pins are independently checked on every build.
    if parse::<crate::Project>(&settings, "project.json")? != *p || p.kind != "repair" {
        return Err("expected the original repair project".into());
    }
    Ok(digest(
        [digest(&settings), digest(snapshot)].concat().as_bytes(),
    ))
}

pub(crate) fn confirm(
    dir: &std::path::Path,
    p: &crate::Project,
    snapshot: &[u8],
) -> Result<(), String> {
    use crate::{digest, parse, read};
    let recipe: Recipe = parse(snapshot, "additions.json")?;
    if crate::project(dir)? != *p
        || read(dir, "additions.json")? != snapshot
        || digest(&read(dir, "base.ttf")?) != recipe.source_sha256
    {
        return Err("conflict: repair inputs changed during build".into());
    }
    Ok(())
}

pub(crate) fn prepare(
    dir: &std::path::Path,
    p: &crate::Project,
    snapshot: &[u8],
    patch: &[u8],
) -> Result<crate::revision::Preview, String> {
    #[derive(Deserialize)]
    #[serde(untagged)]
    enum Proposal {
        Draw(redraw::Proposal),
        Attach(anchors::Proposal),
    }
    match crate::parse(patch, "repair proposal")? {
        Proposal::Draw(changes) => redraw::prepare(dir, p, snapshot, &changes),
        Proposal::Attach(anchors) => anchors::prepare(dir, p, snapshot, anchors),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validate_ink_and_spacing_against_the_target() {
        let source = include_bytes!("../../../arcade/port/base.ttf");
        let digest = crate::digest(source);
        let validate = |addition| {
            Recipe {
                source_sha256: digest.clone(),
                additions: vec![addition],
                anchors: vec![],
                redraws: vec![],
            }
            .validate(source)
        };
        let copy = |character, copy| validate(Addition::Copy { character, copy });
        let draw = |character, metrics, left| {
            validate(Addition::Draw {
                character,
                metrics,
                outline: vec![[left, 0], [left, 80], [left + 80, 80], [left + 80, 0]],
            })
        };
        // Whitespace and punctuation are valid targets. A blank donor is
        // also fine when the recipe supplies its own outline.
        copy('\u{2009}', ' ').unwrap();
        assert!(copy('\u{2009}', '.').unwrap_err().contains("blank space"));
        assert!(
            draw('\u{2009}', ' ', 0)
                .unwrap_err()
                .contains("blank space")
        );
        copy('\u{2024}', '.').unwrap();
        draw('Ә', ' ', 0).unwrap();
        assert!(copy('Ә', ' ').unwrap_err().contains("outline for U+04D8"));
        assert!(
            copy('Ә', '\u{00A0}')
                .unwrap_err()
                .contains("outline for U+04D8")
        );
        // The grave mark has a zero advance and a left bearing of 60.
        let grave = '\u{0300}';
        copy('\u{0340}', grave).unwrap();
        draw('\u{0323}', grave, 60).unwrap();
        assert!(copy('Җ', grave).unwrap_err().contains("advance for U+0496"));
        assert!(
            draw('Җ', grave, 60)
                .unwrap_err()
                .contains("advance for U+0496")
        );
        assert!(
            copy('\u{2024}', grave)
                .unwrap_err()
                .contains("advance for U+2024")
        );
    }

    #[test]
    fn protect_source_and_drawings_before_invoking_compiler() {
        let source = include_bytes!("../../../arcade/port/base.ttf");
        let json = include_str!("../../../arcade/port/additions.json");
        let mut recipe: Recipe = serde_json::from_str(json).unwrap();
        recipe.validate(source).unwrap();
        assert!(recipe.validate(b"wrong version").is_err());
        recipe.additions.push(Addition::Copy {
            character: 'О',
            copy: 'O',
        });
        assert!(recipe.validate(source).unwrap_err().contains("unique"));
        recipe.additions.pop();
        recipe.additions.push(Addition::Copy {
            character: 'Q',
            copy: 'O',
        });
        assert!(recipe.validate(source).unwrap_err().contains("overwrite"));
        recipe.additions.pop();
        recipe.additions.push(Addition::Copy {
            character: 'Ә',
            copy: 'Ә',
        });
        assert!(
            recipe
                .validate(source)
                .unwrap_err()
                .contains("missing donor")
        );
        recipe.additions.pop();
        if let Addition::Draw { outline, .. } = &mut recipe.additions[1] {
            outline.reverse();
        }
        assert!(recipe.validate(source).unwrap_err().contains("clockwise"));
    }
}
