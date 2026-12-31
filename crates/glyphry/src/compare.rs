//! Compare direct default-instance artwork and metrics by Unicode scalar.
//! Does not compare shaping, instructions, names or unencoded alternates.
use crate::{digest, proof::Path, sfnt, web::codes};
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;
use ttf_parser::Face;

#[derive(Debug, Default, Serialize, Deserialize, Eq, PartialEq)]
#[serde(deny_unknown_fields, default)]
pub struct Changes {
    pub added: BTreeSet<char>,
    pub removed: BTreeSet<char>,
    pub redrawn: BTreeSet<char>,
    pub metrics: BTreeSet<char>,
}

#[derive(Debug, Serialize)]
pub struct Report {
    pub before_sha256: String,
    pub after_sha256: String,
    pub unchanged: usize,
    pub changes: Changes,
}

/// Compare exact decomposed paths, advances and left bearings at default
/// coordinates. Different point ordering can count as a redraw.
pub fn fonts(before: &[u8], after: &[u8]) -> Result<Report, String> {
    let a_data = sfnt(before)?;
    let b_data = sfnt(after)?;
    let a = Face::parse(&a_data, 0).map_err(|_| "invalid baseline")?;
    let b = Face::parse(&b_data, 0).map_err(|_| "invalid candidate")?;
    if a.units_per_em() != b.units_per_em() {
        return Err("different units per em".into());
    }
    let left = codes(&a)?;
    let right = codes(&b)?;
    if left.is_empty() || right.is_empty() {
        return Err("expected mapped characters".into());
    }
    let mut changes = Changes::default();
    let mut unchanged = 0;
    for &cp in left.union(&right) {
        let c = char::from_u32(cp).ok_or("invalid Unicode mapping")?;
        match (a.glyph_index(c), b.glyph_index(c)) {
            (None, Some(_)) => {
                changes.added.insert(c);
            }
            (Some(_), None) => {
                changes.removed.insert(c);
            }
            (Some(i), Some(j)) => {
                let mut old = Path::default();
                let mut new = Path::default();
                a.outline_glyph(i, &mut old);
                b.outline_glyph(j, &mut new);
                let redrawn = old.0 != new.0;
                let metrics = a.glyph_hor_advance(i) != b.glyph_hor_advance(j)
                    || a.glyph_hor_side_bearing(i) != b.glyph_hor_side_bearing(j);
                if redrawn {
                    changes.redrawn.insert(c);
                }
                if metrics {
                    changes.metrics.insert(c);
                }
                if !metrics && !redrawn {
                    unchanged += 1
                }
            }
            _ => return Err("unresolved mapping".into()),
        }
    }
    Ok(Report {
        before_sha256: digest(before),
        after_sha256: digest(after),
        unchanged,
        changes,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn compare_reopened_designs() {
        let result = fonts(
            include_bytes!("../../../arcade/pip/PipOrchard.ttf"),
            include_bytes!("../../../arcade/pip/revised.ttf"),
        )
        .unwrap();
        assert_eq!(result.unchanged, 166);
        assert_eq!(
            result.changes,
            Changes {
                redrawn: BTreeSet::from(['!', '0']),
                ..Default::default()
            }
        );
        let result = fonts(
            include_bytes!("../../../arcade/port/base.ttf"),
            include_bytes!("../../../arcade/port/PortPicnic.ttf"),
        )
        .unwrap();
        assert_eq!(result.unchanged, 574);
        assert_eq!(
            result.changes,
            Changes {
                added: BTreeSet::from(['О', 'П']),
                ..Default::default()
            }
        );
    }
}
