//! Preselect pairs for exact measurement in the compiled outline font.
use super::Layout;
use crate::revision::Preview;
use serde::Serialize;
use std::collections::{BTreeMap, BTreeSet};
use ttf_parser::Face;

/// How many ordered pairs the all-pairs review considered, including
/// repeated letters. Space and cross-script letter pairs are excluded.
#[derive(Debug, Serialize)]
pub struct Coverage {
    pub min_gap: u16,
    pub characters: usize,
    pub checked: usize,
    /// Unadjusted pairs with enough space between their ink boxes in
    /// both versions. All other pairs have individual lines in the report.
    pub clear_by_bounds: usize,
}

struct Sides {
    left: i32,
    right: i32,
}

fn bearings(bytes: &[u8], layout: &Layout) -> Result<BTreeMap<char, Sides>, String> {
    let face = Face::parse(bytes, 0).map_err(|_| "invalid spacing font")?;
    let mut result = BTreeMap::new();
    for &c in layout.advance.keys().filter(|&&c| !c.is_whitespace()) {
        let id = face.glyph_index(c).ok_or("missing spacing glyph")?;
        let bbox = face.glyph_bounding_box(id).ok_or("missing spacing ink")?;
        let width = face
            .glyph_hor_advance(id)
            .ok_or("missing spacing advance")?;
        result.insert(
            c,
            Sides {
                left: bbox.x_min.into(),
                right: i32::from(width) - i32::from(bbox.x_max),
            },
        );
    }
    Ok(result)
}

pub(super) fn select(
    layout: &mut Layout,
    font: &[u8],
    candidate: Option<&Preview>,
    minimum: u16,
    all: bool,
) -> Result<Option<Coverage>, String> {
    // Include all adjusted pairs, even when an edit removes an adjustment.
    // Their nominal advances alone cannot establish the actual ink gap.
    let mut keys: BTreeSet<String> = layout.pairs.keys().cloned().collect();
    if let Some(proposal) = candidate {
        keys.extend(proposal.pairs.keys().cloned());
    }
    let coverage = if all {
        let before = bearings(font, layout)?;
        if before.len() > 1024 {
            return Err("use --kerned or --samples above 1024 spacing characters".into());
        }
        let after = candidate.map(|p| bearings(&p.font, layout)).transpose()?;
        let mut checked = 0;
        let mut clear_by_bounds = 0;
        for (&a, first) in &before {
            for (&b, second) in &before {
                let (left, right) = (layout.scripts[&a], layout.scripts[&b]);
                if left != right && left != "Symbols" && right != "Symbols" {
                    continue;
                }
                checked += 1;
                let pair = format!("{a}{b}");
                if keys.contains(&pair) {
                    continue;
                }
                // Glyphry exports fixed advances with explicit pairs only.
                // A strictly positive lower bound rules out even a touch.
                let safe = |l: &Sides, r: &Sides| l.right + r.left >= i32::from(minimum.max(1));
                if safe(first, second)
                    && after.as_ref().is_none_or(|next| safe(&next[&a], &next[&b]))
                {
                    clear_by_bounds += 1;
                } else {
                    keys.insert(pair);
                    if keys.len() > 65536 {
                        return Err("over 65,536 pairs need contour checks. Reduce the minimum gap or use --kerned or --samples".into());
                    }
                }
            }
        }
        Some(Coverage {
            min_gap: minimum,
            characters: before.len(),
            checked,
            clear_by_bounds,
        })
    } else {
        None
    };
    layout.select_pairs(font, keys, minimum)?;
    Ok(coverage)
}
