//! Compose editable pixel letters from shared marks. The source of truth
//! remains art.json. Keep the last accepted proposal alongside a recipe
//! to distinguish its generated rows from a local redraw on the next pass.
use crate::{
    Document, digest,
    grid::{self, Art, Drawing},
    parse, read, revision,
};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

fn grid_art(dir: &Path) -> Result<Art, String> {
    if dir.join("outline.json").exists() && crate::outline::is_outline(dir)? {
        return Err("accents and compose need a pixel grid. For outlines, draw shared accents on the master sheet and check the compiled forms with glyphry sheet --help".into());
    }
    Ok(Document::load(&read(dir, "art.json")?)?.art)
}

mod suggest;
pub use suggest::plan;

type Rows = Vec<String>;

/// A small mark can be used with many bases at independent positions.
/// Coordinates start at the top left. The lower edge is exclusive, so
/// a heavier overline grows up, away from the base letter.
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Placement {
    pub base: char,
    pub motif: String,
    pub left: u8,
    pub bottom: u8,
    /// Erase a rectangle [left, top, width, height], for example a dot.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub clear: Option<[u8; 4]>,
    /// Remove one of two identical adjacent body rows and add air on top.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub drop_row: Option<u8>,
    /// Require a shared edge (ogonek), otherwise keep the mark separate.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub joined: bool,
}

#[derive(Serialize, Deserialize, Debug, Default)]
#[serde(deny_unknown_fields)]
pub struct Recipe {
    #[serde(deserialize_with = "unique")]
    pub motifs: BTreeMap<String, Rows>,
    #[serde(deserialize_with = "unique")]
    pub letters: BTreeMap<char, Placement>,
    /// A planning aid. Supply a placement, draw a tile, or explicitly
    /// remove it here to narrow the intended coverage.
    #[serde(
        default,
        skip_serializing_if = "BTreeMap::is_empty",
        deserialize_with = "unique"
    )]
    pub unplaced: BTreeMap<char, String>,
}

// BTreeMap's default deserializer discards earlier copies of duplicate keys.
fn unique<'de, K, V, D>(d: D) -> Result<BTreeMap<K, V>, D::Error>
where
    K: Deserialize<'de> + Ord,
    V: Deserialize<'de>,
    D: serde::Deserializer<'de>,
{
    struct Map<K, V>(std::marker::PhantomData<(K, V)>);
    impl<'de, K: Deserialize<'de> + Ord, V: Deserialize<'de>> serde::de::Visitor<'de> for Map<K, V> {
        type Value = BTreeMap<K, V>;
        fn expecting(&self, fmt: &mut std::fmt::Formatter) -> std::fmt::Result {
            fmt.write_str("a map with unique keys")
        }
        fn visit_map<M: serde::de::MapAccess<'de>>(
            self,
            mut m: M,
        ) -> Result<Self::Value, M::Error> {
            let mut values = BTreeMap::new();
            while let Some((k, v)) = m.next_entry()? {
                if values.insert(k, v).is_some() {
                    return Err(serde::de::Error::custom("duplicate key"));
                }
            }
            Ok(values)
        }
    }
    d.deserialize_map(Map(std::marker::PhantomData))
}

fn valid_mark(rows: &[String]) -> bool {
    (1..=16).contains(&rows.len())
        && (1..=64).contains(&rows[0].len())
        && rows
            .iter()
            .all(|r| r.len() == rows[0].len() && r.bytes().all(|b| matches!(b, b'#' | b'.')))
        && rows.iter().any(|r| r.contains('#'))
}

fn draw(base: &[String], mark: &[String], anchor: &Placement) -> Result<Rows, &'static str> {
    // The caller validated the base and mark. Work on an independent copy.
    let width = base[0].len();
    let mut pixels: Vec<Vec<u8>> = base.iter().map(|s| s.as_bytes().to_vec()).collect();
    if let Some(rect) = anchor.clear {
        let [x, y, w, h] = rect.map(usize::from);
        if w == 0 || h == 0 || x + w > width || y + h > 16 {
            return Err("clear rectangle outside base");
        }
        for line in &mut pixels[y..y + h] {
            line[x..x + w].fill(b'.');
        }
    }
    if let Some(row) = anchor.drop_row {
        let index = usize::from(row);
        if index >= 15 || pixels[index] != pixels[index + 1] || !pixels[index].contains(&b'#') {
            return Err("drop_row needs two identical adjacent inked rows");
        }
        pixels.remove(index);
        pixels.insert(0, vec![b'.'; width]);
    }
    if !pixels.iter().any(|r| r.contains(&b'#')) {
        return Err("the mask erased the whole base");
    }
    let left = usize::from(anchor.left);
    let end = usize::from(anchor.bottom);
    if left + mark[0].len() > width || end > 16 || end < mark.len() {
        return Err("motif outside base. Adjust left, bottom or motif size");
    }
    let top = end - mark.len();
    let mut ink = Vec::new();
    let mut touches = false;
    for (dy, line) in mark.iter().enumerate() {
        for (dx, b) in line.bytes().enumerate() {
            if b != b'#' {
                continue;
            }
            let (x, y) = (left + dx, top + dy);
            if pixels[y][x] == b'#' {
                return Err("motif overlaps base ink");
            }
            touches |= (x > 0 && pixels[y][x - 1] == b'#')
                || (x + 1 < width && pixels[y][x + 1] == b'#')
                || (y > 0 && pixels[y - 1][x] == b'#')
                || (y + 1 < 16 && pixels[y + 1][x] == b'#');
            ink.push((x, y));
        }
    }
    if anchor.joined && !touches {
        return Err("joined motif needs a shared edge");
    }
    if !anchor.joined && touches {
        return Err("mark touches the base. Move it or set joined to true");
    }
    for (x, y) in ink {
        pixels[y][x] = b'#'
    }
    Ok(pixels
        .into_iter()
        .map(|s| String::from_utf8(s).expect("validated ASCII cells"))
        .collect())
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Receipt {
    /// Exact resolved drawings used for this proposal.
    #[serde(deserialize_with = "unique")]
    pub bases: BTreeMap<char, Rows>,
    /// Identity of each proposed drawing, including retained generated tiles.
    #[serde(deserialize_with = "unique")]
    pub generated: BTreeMap<char, String>,
    /// Local artwork, detached edits and deletions left alone.
    pub protected: BTreeSet<char>,
    pub unchanged: BTreeSet<char>,
}

impl Receipt {
    pub(crate) fn check(&self, art: &Art) -> Result<(), String> {
        for (&c, rows) in &self.bases {
            if grid::resolve(art, c).ok() != Some(rows.as_slice()) {
                return Err(format!(
                    "conflict: composition base U+{:04X} changed. Compose again",
                    c as u32
                ));
            }
        }
        Ok(())
    }
}

/// A conditional group with the information needed to revise a motif.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Proposal {
    pub edits: Vec<revision::Edit>,
    pub composition: Receipt,
}

fn fingerprint(rows: &[String]) -> String {
    digest(rows.join("\n").as_bytes())
}

/// Propose additions or revise an accepted design. Existing artwork is
/// protected unless the last proposal still accounts for those exact rows.
pub fn compose(dir: &Path, recipe: &[u8], previous: Option<&[u8]>) -> Result<Proposal, String> {
    let plan: Recipe = parse(recipe, "mark recipe")?;
    let old = grid_art(dir)?;
    let prior = previous
        .map(|data| parse::<Proposal>(data, "previous composition"))
        .transpose()?;
    let mut report = Receipt {
        bases: BTreeMap::new(),
        generated: BTreeMap::new(),
        protected: BTreeSet::new(),
        unchanged: BTreeSet::new(),
    };
    for &c in plan.unplaced.keys() {
        if !old.contains_key(&c) && !plan.letters.contains_key(&c) {
            return Err(format!(
                "unplaced U+{:04X}. Draw the tile or add a placement",
                c as u32
            ));
        }
    }
    if plan.letters.is_empty() {
        return Err("no letters to compose".into());
    }
    if !plan.motifs.values().all(|m| valid_mark(m)) {
        return Err("motifs need 1–16 equal rows of 1–64 dots or # cells, with ink".into());
    }
    let mut changes = Art::new();
    for (&c, p) in &plan.letters {
        let recorded = prior.as_ref().and_then(|r| r.composition.generated.get(&c));
        let editable = match (old.get(&c), recorded) {
            (None, None) => !prior
                .as_ref()
                .is_some_and(|r| r.composition.protected.contains(&c)),
            (Some(Drawing::Rows(rows)), Some(hash)) => fingerprint(rows) == *hash,
            _ => false,
        };
        if !editable {
            report.protected.insert(c);
            continue;
        }
        if plan.letters.contains_key(&p.base) {
            return Err(format!("U+{:04X} needs an independent base", c as u32));
        }
        let motif = plan
            .motifs
            .get(&p.motif)
            .ok_or_else(|| format!("unknown motif for U+{:04X}", c as u32))?;
        let base = grid::resolve(&old, p.base)?;
        grid::validate(p.base, base)?;
        let rows = draw(base, motif, p).map_err(|e| format!("U+{:04X}: {e}", c as u32))?;
        grid::validate(c, &rows)?;
        report.generated.insert(c, fingerprint(&rows));
        let drawing = Drawing::Rows(rows);
        if old.get(&c) == Some(&drawing) {
            report.unchanged.insert(c);
            continue;
        }
        report.bases.entry(p.base).or_insert_with(|| base.to_vec());
        changes.insert(c, drawing);
    }
    let edits = if changes.is_empty() {
        vec![]
    } else {
        revision::propose_art(&old, changes)?
    };
    Ok(Proposal {
        edits,
        composition: report,
    })
}

#[cfg(test)]
mod tests;
