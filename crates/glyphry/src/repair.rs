//! Extend a pinned Regular TrueType font without overwriting existing letters.

pub mod anchors;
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
}

#[derive(Deserialize, Serialize)]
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
/// Review and carry the source license when distributing the result.
pub fn build(source: &[u8], family: &str, additions: &str) -> Result<Vec<u8>, String> {
    let recipe: Recipe = super::parse(additions.as_bytes(), "additions.json")?;
    if recipe.additions.is_empty() && recipe.anchors.is_empty() {
        return Err("expected at least one addition or attachment".into());
    }
    let base = compile_base(source, family, &recipe)?;
    if recipe.anchors.is_empty() {
        return Ok(base);
    }
    anchors::place(&base, &recipe.anchors)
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
