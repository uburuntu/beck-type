//! Measure the ink in the current or proposed TTF at actual shaped origins.
//! Only pairs appear in the report. Labels and decisions never enter a patch.
pub mod axis;
mod pairs;
pub use pairs::Coverage;
mod sheet;
use super::{
    Source,
    distance::{self, Relation},
    labels::{Input, Layout},
};
use crate::{digest, outline, project};
use kurbo::{BezPath, Vec2};
use serde::Serialize;
use std::{collections::BTreeMap, path::Path};
use ttf_parser::Face;

/// Review requests are advisory. An intended join can be a touch or overlap.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Concern {
    Touch,
    Overlap,
    TooClose,
    OpenedJoin,
    Uncertain,
}

/// Witness points relative to the first glyph's origin in y-up font units.
/// For overlapping shapes both points coincide in the common ink.
#[derive(Debug, Clone, Copy, Serialize)]
pub struct Reading {
    pub origin_delta: i64,
    pub relation: Relation,
    pub gap: f64,
    pub left: [f64; 2],
    pub right: [f64; 2],
    #[serde(skip_serializing_if = "Option::is_none")]
    pub concern: Option<Concern>,
}

impl Reading {
    fn assess(mut self, minimum: u16, join: bool) -> Self {
        self.concern = match self.relation {
            Relation::Uncertain => Some(Concern::Uncertain),
            Relation::Separate if join => Some(Concern::OpenedJoin),
            Relation::Separate if self.gap + distance::TOUCH < f64::from(minimum) => {
                Some(Concern::TooClose)
            }
            Relation::Touch if !join => Some(Concern::Touch),
            Relation::Overlap if !join => Some(Concern::Overlap),
            _ => None,
        };
        self
    }
}

/// Change in a pair occurrence relative to the actual comparison font.
/// No severity is inferred between uncertain and known contact.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Change {
    Introduced,
    Worsened,
    Remaining,
    Resolved,
}

#[derive(Debug, Default, Serialize)]
pub struct Changes {
    pub introduced: usize,
    pub worsened: usize,
    /// Includes improvements still short of the requested minimum.
    pub remaining: usize,
    pub resolved: usize,
}

impl Changes {
    fn record(&mut self, old: Reading, new: Reading) -> Option<Change> {
        use Concern::*;
        match (old.concern, new.concern) {
            (None, None) => None,
            (None, Some(_)) => {
                self.introduced += 1;
                Some(Change::Introduced)
            }
            (Some(_), None) => {
                self.resolved += 1;
                Some(Change::Resolved)
            }
            (Some(a), Some(b)) => {
                let worse = match (a, b) {
                    (TooClose, Touch | Overlap) | (Touch, Overlap) => true,
                    // A closed gap and an opened join need opposite corrections.
                    (TooClose, TooClose) => old.gap - new.gap > 1e-5,
                    (OpenedJoin, OpenedJoin) => new.gap - old.gap > 1e-5,
                    _ => false,
                };
                if worse {
                    self.worsened += 1;
                    Some(Change::Worsened)
                } else {
                    self.remaining += 1;
                    Some(Change::Remaining)
                }
            }
        }
    }
}

#[derive(Debug, Serialize)]
pub struct Pair {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub change: Option<Change>,
    pub pair: String,
    /// Zero-based character positions. A distant overhang can hit a
    /// non-neighbor. That case also appears when one revision clears it.
    pub at: [usize; 2],
    pub join: bool,
    pub current: Reading,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub candidate: Option<Reading>,
}

#[derive(Debug, Serialize)]
pub struct Line {
    /// One-based index in the supplied sample list.
    pub label: usize,
    pub min_gap: u16,
    pub guard: bool,
    pub score_moved: bool,
    pub pairs: Vec<Pair>,
}

/// The concern count applies to the candidate, or to the current font
/// when no proposal was supplied. Count occurrences, including repeats.
#[derive(Debug, Serialize)]
pub struct Report {
    pub source_sha256: String,
    /// Hash of the comparison font. With additions it contains the new
    /// pages at their natural advances alongside all existing drawings.
    pub font_sha256: String,
    /// Characters added to the baseline for a meaningful spacing comparison.
    #[serde(skip_serializing_if = "String::is_empty")]
    pub baseline_additions: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub candidate_sha256: Option<String>,
    pub units_per_em: u16,
    pub concerns: usize,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub concern_changes: Option<Changes>,
    pub protected_scores_moved: usize,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub coverage: Option<Coverage>,
    pub lines: Vec<Line>,
}

struct Ink {
    paths: Vec<BezPath>,
    left: i64,
    right: i64,
}

struct Reader {
    ink: BTreeMap<char, Ink>,
    seen: BTreeMap<(char, char, i64), Reading>,
}

impl Reader {
    fn new(font: &[u8], layout: &Layout) -> Result<Self, String> {
        let face = Face::parse(font, 0).map_err(|_| "invalid spacing font")?;
        let mut ink = BTreeMap::new();
        for c in layout.labels.iter().flat_map(|l| l.text.chars()) {
            if c.is_whitespace() || ink.contains_key(&c) {
                continue;
            }
            let id = face.glyph_index(c).ok_or("missing spacing glyph")?;
            let bounds = face.glyph_bounding_box(id).ok_or("missing spacing ink")?;
            ink.insert(
                c,
                Ink {
                    paths: outline::paths(&face, id),
                    left: bounds.x_min.into(),
                    right: bounds.x_max.into(),
                },
            );
        }
        Ok(Self {
            ink,
            seen: BTreeMap::new(),
        })
    }
    fn may_contact(&self, a: char, b: char, dx: i64) -> bool {
        self.ink[&a].right >= self.ink[&b].left + dx
    }
    fn read(&mut self, a: char, b: char, dx: i64) -> Result<Reading, String> {
        if let Some(value) = self.seen.get(&(a, b, dx)) {
            return Ok(*value);
        }
        let (relation, g) = distance::measure(
            &self.ink[&a].paths,
            &self.ink[&b].paths,
            Vec2::new(dx as f64, 0.),
        )
        .ok_or("unable to resolve ink clearance within the curve limits")?;
        let result = Reading {
            origin_delta: dx,
            relation,
            gap: g.distance,
            left: [g.left.x, g.left.y],
            right: [g.right.x, g.right.y],
            concern: None,
        };
        self.seen.insert((a, b, dx), result);
        Ok(result)
    }
}

/// Shape and measure every non-blank neighbor in a list of spacing labels.
/// Include non-neighbors if either build has ink contact. Review the current
/// font alone or compare to an SVG or spacing proposal without installing it.
/// A label can request a minimum gap in font units and name intentional joins,
/// for example `{"text":"TOO","min_gap":40,"joins":["OO"]}`.
/// Geometric clearance is not a judgment of optical balance or rasterization.
pub fn clearance(dir: &Path, samples: &[u8], patch: Option<&[u8]>) -> Result<Report, String> {
    Labels {
        samples,
        min_gap: 0,
    }
    .check(dir, patch)
}

/// Include a portable SVG close-up of one pair per label. The sheet uses
/// the same compiled curves as the report and contains the supplied text.
pub fn proof(dir: &Path, samples: &[u8], patch: Option<&[u8]>) -> Result<(Report, String), String> {
    Labels {
        samples,
        min_gap: 0,
    }
    .proof(dir, patch)
}

/// A batch of up to 1,024 labels. A stricter per-label minimum wins.
/// Intentional joins are still assessed as joins.
#[derive(Clone, Copy)]
pub struct Labels<'a> {
    pub samples: &'a [u8],
    pub min_gap: u16,
}

impl Labels<'_> {
    /// Check all occurrences without recording full strings in the report.
    pub fn check(self, dir: &Path, patch: Option<&[u8]>) -> Result<Report, String> {
        Ok(review(dir, Selection::Labels(self), patch)?.report)
    }

    /// For more than 64 labels, show up to 12 priority details in the SVG.
    pub fn proof(self, dir: &Path, patch: Option<&[u8]>) -> Result<(Report, String), String> {
        let review = review(dir, Selection::Labels(self), patch)?;
        let svg = sheet::render(&review);
        Ok((review.report, svg))
    }
}

/// Select the set of adjacent drawings to inspect. Use [clearance] with
/// actual words as well, for intentional joins, spaces and score guards.
#[derive(Clone, Copy, Debug)]
pub enum Pairs {
    /// Include existing adjustments as well as proposed changes and removals.
    Kerned,
    /// All supported one-script pairs, including figures and punctuation.
    /// The report includes all adjusted pairs and any other pairs for which
    /// ink boxes cannot rule out a problem in either version.
    All,
}

impl Pairs {
    /// Check a minimum gap in font units. Zero checks for contact.
    pub fn check(self, dir: &Path, min_gap: u16, patch: Option<&[u8]>) -> Result<Report, String> {
        Ok(review(dir, Selection::Pairs(self, min_gap), patch)?.report)
    }

    /// Include an SVG of up to twelve pairs, prioritizing concerns and fixes.
    pub fn proof(
        self,
        dir: &Path,
        min_gap: u16,
        patch: Option<&[u8]>,
    ) -> Result<(Report, String), String> {
        let review = review(dir, Selection::Pairs(self, min_gap), patch)?;
        let svg = sheet::render(&review);
        Ok((review.report, svg))
    }
}

enum Selection<'a> {
    Labels(Labels<'a>),
    Pairs(Pairs, u16),
}

struct Review {
    isolated: bool,
    report: Report,
    layout: Layout,
    before: Reader,
    after: Option<(Reader, Vec<Vec<i64>>)>,
}

fn review(dir: &Path, selection: Selection<'_>, patch: Option<&[u8]>) -> Result<Review, String> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let items = patch
        .map(outline::edit::items)
        .transpose()?
        .unwrap_or_default();
    let samples = match selection {
        Selection::Labels(data) => Input::Clearance(data.samples, data.min_gap),
        Selection::Pairs(_, _) => Input::Editor(None),
    };
    let super::Baseline {
        bytes: font,
        mut layout,
        added,
        ..
    } = super::baseline(dir, &p, &source, &items, samples)?;
    let candidate = patch
        .map(|data| outline::preview(dir, &p, data))
        .transpose()?;
    let coverage = match selection {
        Selection::Pairs(mode, min_gap) => pairs::select(
            &mut layout,
            &font,
            candidate.as_ref(),
            min_gap,
            matches!(mode, Pairs::All),
        )?,
        Selection::Labels(_) => None,
    };
    let mut before = Reader::new(&font, &layout)?;
    let mut after = if let Some(proposal) = candidate {
        Some((
            digest(&proposal.font),
            Reader::new(&proposal.font, &layout)?,
            layout.revised(&proposal)?,
        ))
    } else {
        None
    };
    let mut lines = Vec::new();
    let mut concerns = 0;
    let mut concern_changes = patch.map(|_| Changes::default());
    let mut protected_scores_moved = 0;
    for (index, label) in layout.labels.iter().enumerate() {
        let chars: Vec<_> = label.text.chars().collect();
        let positions = &layout.origins[index];
        let mut pairs = Vec::new();
        let mut score_moved = false;
        for (i, &a) in chars.iter().enumerate() {
            if a.is_whitespace() {
                continue;
            }
            if layout.scores.contains(a)
                && after
                    .as_ref()
                    .is_some_and(|(_, _, next)| next[index][i] != positions[i])
            {
                score_moved = true;
            }
            for (j, &b) in chars.iter().enumerate().skip(i + 1) {
                if b.is_whitespace() {
                    continue;
                }
                let dx = positions[j] - positions[i];
                let adjacent = j == i + 1;
                let next = after
                    .as_mut()
                    .map(|(_, reader, x)| (reader, x[index][j] - x[index][i]));
                if !adjacent
                    && !before.may_contact(a, b, dx)
                    && !next
                        .as_ref()
                        .is_some_and(|(reader, d)| reader.may_contact(a, b, *d))
                {
                    continue;
                }
                let pair = format!("{a}{b}");
                let join = adjacent && label.joins.contains(&pair);
                let min = if adjacent { label.min_gap } else { 0 };
                let current = before.read(a, b, dx)?.assess(min, join);
                let candidate = next
                    .map(|(reader, d)| reader.read(a, b, d).map(|v| v.assess(min, join)))
                    .transpose()?;
                let active = candidate.unwrap_or(current);
                if !adjacent && current.concern.is_none() && active.concern.is_none() {
                    continue;
                }
                concerns += usize::from(active.concern.is_some());
                let change = concern_changes
                    .as_mut()
                    .and_then(|totals| totals.record(current, active));
                pairs.push(Pair {
                    change,
                    pair,
                    at: [i, j],
                    join,
                    current,
                    candidate,
                });
            }
        }
        protected_scores_moved += usize::from(score_moved && label.guard);
        lines.push(Line {
            label: index + 1,
            min_gap: label.min_gap,
            guard: label.guard,
            score_moved,
            pairs,
        });
    }
    source.confirm(dir, &p)?;
    let report = Report {
        source_sha256: source.fingerprint,
        font_sha256: digest(&font),
        baseline_additions: added,
        candidate_sha256: after.as_ref().map(|(digest, _, _)| digest.clone()),
        units_per_em: 1000,
        concerns,
        concern_changes,
        protected_scores_moved,
        coverage,
        lines,
    };
    Ok(Review {
        isolated: matches!(selection, Selection::Pairs(_, _)),
        report,
        layout,
        before,
        after: after.map(|(_, reader, origins)| (reader, origins)),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn distinguish_narrowing_gaps_from_widening_joins() {
        use Change::*;
        use Concern::*;
        let mut totals = Changes::default();
        let reading = |relation, gap, join| {
            Reading {
                origin_delta: 0,
                relation,
                gap,
                left: [0., 0.],
                right: [0., 0.],
                concern: None,
            }
            .assess(45, join)
        };
        let gap = |n| reading(Relation::Separate, n, false);
        let join = |n| reading(Relation::Separate, n, true);
        let touch = reading(Relation::Touch, 0., false);
        let overlap = reading(Relation::Overlap, 0., false);
        let uncertain = reading(Relation::Uncertain, 0., false);
        assert_eq!(totals.record(gap(80.), gap(50.)), None);
        assert_eq!(totals.record(gap(80.), gap(35.)), Some(Introduced));
        for (a, b) in [
            (gap(40.), gap(35.)),
            (join(35.), join(40.)),
            (gap(10.), touch),
            (touch, overlap),
        ] {
            assert_eq!(totals.record(a, b), Some(Worsened));
            assert_eq!(totals.record(b, a), Some(Remaining));
        }
        assert_eq!(totals.record(uncertain, touch), Some(Remaining));
        assert_eq!(totals.record(uncertain, uncertain), Some(Remaining));
        assert_eq!(totals.record(gap(40.), gap(40. - 1e-7)), Some(Remaining));
        assert_eq!(totals.record(uncertain, gap(45.)), Some(Resolved));
        assert_eq!(
            totals.record(join(1.), reading(Relation::Touch, 0., true)),
            Some(Resolved)
        );
        assert_eq!(
            (
                totals.introduced,
                totals.worsened,
                totals.remaining,
                totals.resolved
            ),
            (1, 4, 7, 2)
        );
        assert!(matches!(gap(1.).concern, Some(TooClose)));
    }
}
