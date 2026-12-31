//! Extend a pinned Regular TrueType font without overwriting existing letters.

use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Recipe {
    source_sha256: String,
    additions: Vec<Addition>,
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
        if self.additions.is_empty() {
            return Err("expected at least one addition".into());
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
            if let Addition::Draw { outline, .. } = addition
                && outline.iter().map(|p| p[0]).min() != face.glyph_hor_side_bearing(id)
            {
                return Err(format!(
                    "U+{:04X} must retain the donor left bearing {:?}",
                    character as u32,
                    face.glyph_hor_side_bearing(id)
                ));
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

/// Add missing characters to a static Regular or a weight-only variable font
/// with a Regular default. Returns a renamed static TTF. Requires python3 with
/// FontTools installed in the interpreter environment (see the workspace lock).
///
/// Pass the contents of an additions.json recipe. Each addition either copies
/// a letter or draws one clockwise polygon using a donor's horizontal metrics.
/// Review and carry the source license when distributing the result.
pub fn build(source: &[u8], family: &str, additions: &str) -> Result<Vec<u8>, String> {
    let recipe: Recipe = super::parse(additions.as_bytes(), "additions.json")?;
    recipe.validate(source)?;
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
    let mut input = serde_json::to_vec(&(family, recipe.additions)).unwrap();
    input.push(b'\n');
    input.extend_from_slice(source);
    let output = super::python(include_str!("repair.py"), &input)?;
    if super::compare::fonts(source, &output)?.changes != expected {
        return Err("unexpected change to mapped drawings or metrics during repair".into());
    }
    Ok(output)
}

#[cfg(test)]
mod tests {
    use super::*;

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
