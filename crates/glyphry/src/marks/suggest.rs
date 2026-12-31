//! Small editable starting points for single accents on a sixteen-row grid.
//! The candidate goes through the same collision checks as a hand placement.
use super::{Placement, Recipe, Rows, draw};
use crate::{Document, grid, read};
use std::path::Path;
use unicode_normalization::UnicodeNormalization;

enum Origin {
    Above,
    Below,
    Attached,
}

fn motif(c: char, mark: char, width: usize) -> Option<(&'static str, &'static str, Origin)> {
    use Origin::*;
    Some(match mark {
        '\u{300}' => ("grave", "##. .##", Above),
        '\u{301}' => ("acute", ".## ##.", Above),
        '\u{302}' => ("circumflex", ".###. ##.##", Above),
        '\u{303}' => ("tilde", ".##.# #.##.", Above),
        '\u{304}' if width <= 3 => ("short-bar", "###", Above),
        '\u{304}' if width < 7 => ("middle-bar", "####", Above),
        '\u{304}' => ("bar", "#####", Above),
        '\u{306}' => ("breve", "##.## .###.", Above),
        '\u{307}' => ("dot", "## ##", Above),
        '\u{308}' if width < 5 => ("small-dots", "#.# #.#", Above),
        '\u{308}' => ("dots", "##.## ##.##", Above),
        '\u{30a}' => ("ring", ".##. #..# .##.", Above),
        '\u{30b}' => ("double-acute", ".##.## ##.##.", Above),
        '\u{30c}' => ("caron", "##.## .###.", Above),
        '\u{326}' => ("comma", ".## .## ##.", Below),
        '\u{327}' if c == 'ģ' => ("turned-comma", ".## ##. ##.", Above),
        '\u{327}' if "ĢĶķĻļŅņŖŗ".contains(c) => ("comma", ".## .## ##.", Below),
        '\u{327}' => ("cedilla", ".## ..# ##.", Attached),
        '\u{328}' => ("ogonek", ".## ##. .##", Attached),
        _ => return None,
    })
}

fn suggest(c: char, art: &grid::Art) -> Result<(Placement, Rows), String> {
    let parts: Vec<char> = c.to_string().nfd().collect();
    let &[base, mark] = parts.as_slice() else {
        return Err("needs a drawing or custom placement".into());
    };
    let body = grid::resolve(art, base)?;
    grid::validate(base, body)?;
    let width = body[0].len();
    let (key, pattern, origin) =
        motif(c, mark, width).ok_or_else(|| format!("choose a motif for U+{:04X}", mark as u32))?;
    let rows: Rows = pattern.split(' ').map(String::from).collect();
    let limit = width
        .checked_sub(rows[0].len())
        .ok_or("needs a narrower motif")?;
    let mut p = Placement {
        base,
        motif: key.into(),
        left: (limit / 2) as u8,
        bottom: 0,
        clear: None,
        drop_row: None,
        joined: matches!(origin, Origin::Attached),
    };
    let mut top = body
        .iter()
        .position(|r| r.contains('#'))
        .ok_or("blank base")?;
    let foot = body.iter().rposition(|r| r.contains('#')).unwrap() + 1;
    match origin {
        Origin::Above => {
            if matches!(base, 'i' | 'j') {
                let gap = (top..foot)
                    .find(|&y| !body[y].contains('#'))
                    .ok_or("choose a dotless donor")?;
                if gap - top > 3 {
                    return Err("identify the dot to remove".into());
                }
                p.clear = Some([0, top as u8, width as u8, (gap - top) as u8]);
                top = (gap..foot).find(|&y| body[y].contains('#')).unwrap();
            }
            if top == rows.len() {
                let index = (top..foot - 1)
                    .find(|&y| body[y] == body[y + 1] && body[y].contains('#'))
                    .ok_or("no spare row above base")?;
                p.drop_row = Some(index as u8);
                top += 1;
            }
            p.bottom = top.saturating_sub(1) as u8;
        }
        Origin::Below => p.bottom = (foot + rows.len() + 1) as u8,
        Origin::Attached => {
            p.bottom = (foot + rows.len()) as u8;
            if mark == '\u{328}' {
                let right = body[foot - 1].rfind('#').unwrap();
                p.left = right.saturating_sub(1).min(limit) as u8;
            }
        }
    }
    draw(body, &rows, &p)?;
    Ok((p, rows))
}

/// Deduplicate normalized source gaps and suggest placements a creator
/// can refine. This is a direct tile inventory, not a shaping test.
pub fn plan(dir: &Path, text: &str) -> Result<Recipe, String> {
    if text.is_empty() || text.chars().count() > 4096 || text.chars().any(char::is_control) {
        return Err("expected 1–4096 printable characters".into());
    }
    let art = Document::load(&read(dir, "art.json")?)?.art;
    let mut recipe = Recipe::default();
    for c in text.nfc() {
        if art.contains_key(&c)
            || recipe.letters.contains_key(&c)
            || recipe.unplaced.contains_key(&c)
        {
            continue;
        }
        match suggest(c, &art) {
            Ok((entry, pattern)) => {
                recipe.motifs.insert(entry.motif.clone(), pattern);
                recipe.letters.insert(c, entry);
            }
            Err(reason) => {
                recipe.unplaced.insert(c, reason);
            }
        }
    }
    Ok(recipe)
}
