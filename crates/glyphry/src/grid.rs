//! Grid artwork. Coordinates start at the upper left, baseline after row twelve.
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

/// A local drawing or a live link to another character.
#[derive(Debug, Serialize, Deserialize, Clone, PartialEq, Eq)]
#[serde(untagged)]
pub enum Drawing {
    Rows(Vec<String>),
    Link(char),
}
pub type Art = BTreeMap<char, Drawing>;
type Point = (i32, i32);

/// Resolve links and reject cycles before drawing.
pub fn resolve(art: &Art, mut key: char) -> Result<&[String], String> {
    let mut seen = BTreeSet::new();
    loop {
        if !seen.insert(key) {
            return Err(format!("cyclic link U+{:04X}", key as u32));
        }
        match art.get(&key) {
            None => return Err(format!("missing drawing U+{:04X}", key as u32)),
            Some(Drawing::Link(c)) => key = *c,
            Some(Drawing::Rows(rows)) => return Ok(rows),
        }
    }
}

// Directed exposed edges keep ink on the right. At diagonal contact, turn
// right first so a pair of isolated pixels never becomes a bow tie.
fn contours(rows: &[String]) -> Vec<Vec<Point>> {
    let mut edges = BTreeSet::new();
    for (y, row) in rows.iter().enumerate() {
        for (x, cell) in row.bytes().enumerate() {
            if cell != b'#' {
                continue;
            }
            let (x, y) = (x as i32, 12 - y as i32);
            let corners = [(x, y), (x + 1, y), (x + 1, y - 1), (x, y - 1), (x, y)];
            for edge in corners.windows(2) {
                if !edges.remove(&(edge[1], edge[0])) {
                    edges.insert((edge[0], edge[1]));
                }
            }
        }
    }
    let mut paths = Vec::new();
    while let Some((start, mut at)) = edges.pop_first() {
        let mut path = vec![start];
        let mut turns = BTreeMap::new();
        let mut dir = (at.0 - start.0, at.1 - start.1);
        while at != start {
            let (dx, dy) = dir;
            let step = [(dy, -dx), dir, (-dy, dx)]
                .into_iter()
                .find(|s| edges.remove(&(at, (at.0 + s.0, at.1 + s.1))))
                .expect("closed boundary");
            if step != dir {
                // A diagonal contact can also connect a counter to the
                // outside. Close the loop at its second visit and resume
                // the outer walk at that corner, preserving edge direction.
                if let Some(&index) = turns.get(&at) {
                    let cycle = path.split_off(index);
                    for point in &cycle {
                        turns.remove(point);
                    }
                    paths.push(cycle);
                }
                turns.insert(at, path.len());
                path.push(at);
            }
            dir = step;
            at = (at.0 + step.0, at.1 + step.1);
        }
        paths.push(path);
    }
    paths
}

pub(crate) fn validate(c: char, rows: &[String]) -> Result<(), String> {
    if rows.len() != 16
        || !(1..=64).contains(&rows[0].len())
        || rows
            .iter()
            .any(|r| r.len() != rows[0].len() || !r.bytes().all(|b| matches!(b, b'#' | b'.')))
        || rows.iter().any(|r| r.contains('#')) == c.is_whitespace()
    {
        return Err(format!(
            "invalid U+{:04X}: expected 16 equal rows of 1-64 dots or # cells, ink except for whitespace",
            c as u32
        ));
    }
    Ok(())
}

/// Validate all cells and convert artwork into closed TrueType contours.
pub fn compile(art: &Art, family: &str, copyright: &str) -> Result<Vec<u8>, String> {
    let mut glyphs = vec![];
    for &c in art.keys() {
        let rows = resolve(art, c)?;
        validate(c, rows)?;
        glyphs.push((c as u32, rows[0].len() + 1, contours(rows)));
    }
    super::python(
        include_str!("serialize.py"),
        &serde_json::to_vec(&(family, copyright, glyphs)).unwrap(),
    )
}

/// Render direct tiles to eight lines of terminal half-blocks. No shaping
/// or fallback is applied. A missing tile is an error.
pub fn terminal(dir: &std::path::Path, text: &str) -> Result<String, String> {
    if text.is_empty() || text.chars().count() > 256 {
        return Err("expected 1–256 characters".into());
    }
    let art = crate::document::Document::load(&crate::read(dir, "art.json")?)?.art;
    let mut lines: [String; 8] = Default::default();
    for c in text.chars() {
        let rows = resolve(&art, c)?;
        validate(c, rows)?;
        for (line, pair) in lines.iter_mut().zip(rows.as_chunks::<2>().0) {
            for (a, b) in pair[0].bytes().zip(pair[1].bytes()) {
                line.push(match (a, b) {
                    (b'#', b'#') => '█',
                    (b'#', _) => '▀',
                    (_, b'#') => '▄',
                    _ => ' ',
                });
            }
            line.push(' ');
        }
    }
    Ok(lines.join("\n"))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn boundaries() {
        let paths = |s: &str| contours(&s.lines().map(String::from).collect::<Vec<_>>());
        assert_eq!(paths("##\n##")[0].len(), 4);
        assert_eq!(paths("#.\n.#").len(), 2);
        let ring = paths("###\n#.#\n###");
        assert_eq!(ring.len(), 2);
        let area: i32 = ring
            .iter()
            .map(|p| {
                p.iter()
                    .zip(p.iter().cycle().skip(1))
                    .map(|(a, b)| a.0 * b.1 - a.1 * b.0)
                    .sum::<i32>()
            })
            .sum();
        assert_eq!(area, -16);
        assert_eq!(paths(".##\n#.#\n###").len(), 2);
    }

    #[test]
    fn every_four_by_four_mask_has_simple_contours_and_exact_winding() {
        for mask in 0..=u16::MAX {
            let rows: Vec<String> = (0..4)
                .map(|y| {
                    (0..4)
                        .map(|x| {
                            if mask & (1 << (4 * y + x)) == 0 {
                                '.'
                            } else {
                                '#'
                            }
                        })
                        .collect()
                })
                .collect();
            let mut winding = [[0; 4]; 4];
            for path in contours(&rows) {
                let n = path.len();
                assert!(n >= 4);
                let mut seen = BTreeSet::new();
                for i in 0..n {
                    let (mut x, mut y) = path[i];
                    let (u, v) = path[(i + 1) % n];
                    // Axis-aligned edges must alternate, including at closure.
                    assert_ne!(x == u, y == v);
                    assert_ne!(x == u, u == path[(i + 2) % n].0);
                    let (dx, dy) = ((u - x).signum(), (v - y).signum());
                    while (x, y) != (u, v) {
                        assert!(seen.insert((x, y)), "{rows:?} repeats ({x}, {y})");
                        if dy != 0 {
                            // Rays from cell centers to the right cross this edge.
                            let row = (12 - y.max(y + dy)) as usize;
                            for cell in &mut winding[row][..x as usize] {
                                *cell += dy;
                            }
                        }
                        x += dx;
                        y += dy;
                    }
                }
            }
            for (row, counts) in rows.iter().zip(winding) {
                for (cell, count) in row.bytes().zip(counts) {
                    assert_eq!(count, -i32::from(cell == b'#'), "{rows:?}");
                }
            }
        }
    }
}
