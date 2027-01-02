//! Check an agreed edit at a single location and protected text together.
//! Exact metric pairs allow a bearing adjustment without authorizing an
//! arbitrary change to the advance of the same character.

mod proof;
mod series;
use super::{Changes, MetricChange, Report, Sample, faces, text};
use crate::{document::Unique, label, parse};
pub use proof::{proof, proof_at};
use serde::{Deserialize, Serialize};
pub use series::{ResultSet, Series, run};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Expected {
    version: u8,
    #[serde(default)]
    preserve_ink_bounds: bool,
    #[serde(default)]
    added: BTreeSet<char>,
    #[serde(default)]
    removed: BTreeSet<char>,
    #[serde(default)]
    redrawn: BTreeSet<char>,
    #[serde(default = "empty")]
    metric_details: Unique<char, MetricChange>,
}

fn empty() -> Unique<char, MetricChange> {
    Unique(BTreeMap::new())
}

fn delta(left: &Changes, right: &Changes) -> Changes {
    Changes {
        added: &left.added - &right.added,
        removed: &left.removed - &right.removed,
        redrawn: &left.redrawn - &right.redrawn,
        metrics: &left.metrics - &right.metrics,
    }
}

#[derive(Debug, Serialize)]
pub struct Shift {
    pub advances: [i64; 2],
    pub sample: Sample,
}

#[derive(Debug, Serialize)]
pub struct Settings {
    /// Resolved axes at this location in baseline and candidate order.
    pub axes: [BTreeMap<String, label::Axis>; 2],
    pub features: BTreeMap<String, u32>,
    pub language: Option<String>,
    pub direction: Option<label::Direction>,
}

#[derive(Debug, Serialize)]
pub struct Review {
    /// Omitted for default shaping of two static fonts.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub settings: Option<Settings>,
    pub matches: bool,
    pub actual: Report,
    pub unexpected: Changes,
    pub missing: Changes,
    /// Metric locations shared by the two change sets, with wrong values.
    pub wrong_metrics: BTreeSet<char>,
    /// Present only on request. Bounds are in font units in left, bottom,
    /// right, top order. A blank outline has no rectangle.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub changed_ink_bounds: Option<BTreeMap<char, BoundsChange>>,
    /// Count includes labels that were incomplete in one or both fonts.
    pub checked: usize,
    pub incomplete_before: Vec<usize>,
    pub incomplete_after: Vec<usize>,
    pub shifted: Vec<Shift>,
}

type Extent = Option<[f64; 4]>;
pub type BoundsChange = [Extent; 2];

fn extents(face: &ttf_parser::Face<'_>, c: char) -> Extent {
    use kurbo::Shape;
    let id = face.glyph_index(c)?;
    let bounds = crate::outline::paths(face, id)
        .iter()
        .filter(|p| p.segments().next().is_some())
        .map(|p| p.bounding_box())
        .reduce(|a, b| a.union(b))?;
    Some([bounds.x0, bounds.y0, bounds.x1, bounds.y1])
}

fn bounds_changes(
    old: &ttf_parser::Face<'_>,
    new: &ttf_parser::Face<'_>,
    redrawn: &BTreeSet<char>,
) -> BTreeMap<char, BoundsChange> {
    let mut changed = BTreeMap::new();
    // Identical path commands imply identical extrema. Only common
    // mappings whose commands actually changed need a second pass.
    for &c in redrawn {
        let pair = [extents(old, c), extents(new, c)];
        let different = match pair {
            [Some(a), Some(b)] => a.iter().zip(b).any(|(l, r)| (l - r).abs() > 1e-7),
            [None, None] => false,
            _ => true,
        };
        if different {
            changed.insert(c, pair);
        }
    }
    changed
}

/// Compare exact expected drawings, coverage and horizontal metrics. Require
/// unchanged line metrics and complete, positionally identical shaped samples.
/// Supply a version 1 JSON object with optional added, removed, redrawn and
/// metric_details fields as in [Report]. Only changed metrics belong here.
/// Set preserve_ink_bounds to require unchanged curve extrema as well.
/// Input text is never copied into the report. Sample indices start at zero.
pub fn check(
    before: &[u8],
    after: &[u8],
    expected: &[u8],
    samples: &[impl AsRef<str>],
) -> Result<Review, String> {
    check_at(before, after, expected, samples, Default::default())
}

/// Apply the same settings in both fonts. Coordinates control outlines,
/// metrics and shaped labels. Features and language affect the labels only.
/// The result covers this location alone.
pub fn check_at(
    before: &[u8],
    after: &[u8],
    expected: &[u8],
    samples: &[impl AsRef<str>],
    options: label::Options<'_>,
) -> Result<Review, String> {
    let direction = options.direction;
    text::with_pair(before, after, options, |pair| {
        evaluate(pair, expected, samples, direction)
    })
}

fn evaluate(
    pair: &[label::Instance<'_, '_>; 2],
    expected: &[u8],
    samples: &[impl AsRef<str>],
    direction: Option<label::Direction>,
) -> Result<Review, String> {
    let plan: Expected = parse(expected, "revision expectations")?;
    if plan.version != 1 {
        return Err("expected version 1 revision expectations".into());
    }
    let wanted = Changes {
        added: plan.added,
        removed: plan.removed,
        redrawn: plan.redrawn,
        metrics: plan.metric_details.0.keys().copied().collect(),
    };
    for c in wanted.added.iter().chain(&wanted.removed) {
        if wanted.redrawn.contains(c)
            || wanted.metrics.contains(c)
            || wanted.added.contains(c) && wanted.removed.contains(c)
        {
            return Err("an added or removed character cannot have another expected change".into());
        }
    }
    let [before, after] = pair.each_ref().map(|instance| instance.face());
    let actual = faces(
        before,
        after,
        pair[0].sha256().to_owned(),
        pair[1].sha256().to_owned(),
    )?;
    let mut report = Review {
        settings: None,
        matches: false,
        missing: delta(&wanted, &actual.changes),
        unexpected: delta(&actual.changes, &wanted),
        wrong_metrics: actual
            .metric_details
            .iter()
            .filter_map(|(c, measured)| {
                plan.metric_details
                    .0
                    .get(c)
                    .filter(|m| *m != measured)
                    .map(|_| *c)
            })
            .collect(),
        changed_ink_bounds: plan
            .preserve_ink_bounds
            .then(|| bounds_changes(before, after, &actual.changes.redrawn)),
        actual,
        checked: samples.len(),
        incomplete_before: Vec::new(),
        incomplete_after: Vec::new(),
        shifted: Vec::new(),
    };
    let [a, b] = text::walk(pair, samples, |index, outcome| {
        match outcome {
            text::Outcome::Incomplete { before, after } => {
                if before {
                    report.incomplete_before.push(index);
                }
                if after {
                    report.incomplete_after.push(index);
                }
            }
            text::Outcome::Compared {
                widths,
                change: Some(sample),
            } => {
                report.shifted.push(Shift {
                    advances: widths,
                    sample,
                });
            }
            text::Outcome::Compared { change: None, .. } => (),
        }
        Ok(())
    })?;
    if !a.axes.is_empty()
        || !b.axes.is_empty()
        || !a.features.is_empty()
        || a.language.is_some()
        || direction.is_some()
    {
        report.settings = Some(Settings {
            axes: [a.axes, b.axes],
            features: a.features,
            language: a.language,
            direction,
        });
    }
    report.matches = report.actual.changes == wanted
        && report.wrong_metrics.is_empty()
        && report
            .changed_ink_bounds
            .as_ref()
            .is_none_or(BTreeMap::is_empty)
        && report.actual.line_metrics.is_none()
        && report.incomplete_before.is_empty()
        && report.incomplete_after.is_empty()
        && report.shifted.is_empty();
    Ok(report)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_missing_mapping_does_not_hide_the_other_samples() {
        let old = include_bytes!("../../../../arcade/port/base.ttf");
        let new = include_bytes!("../../../../arcade/port/PortPicnic.ttf");
        let plan = r#"{"version":1,"added":["О","П"]}"#.as_bytes();
        assert!(check(old, new, plan, &["POP", "00"]).unwrap().matches);
        let result = check(old, new, plan, &["П", "POP", "О"]).unwrap();
        assert!(!result.matches);
        assert_eq!(result.incomplete_before, vec![0, 2]);
        assert!(result.incomplete_after.is_empty());
        assert_eq!(result.checked, 3);
        let result = check(new, old, br#"{"version":1}"#, &["POP", "ОП"]).unwrap();
        assert_eq!(result.incomplete_after, vec![1]);
        assert_eq!(result.unexpected.removed, BTreeSet::from(['О', 'П']));
    }

    #[test]
    fn require_every_requested_change_and_reject_ambiguous_plans() {
        let old = include_bytes!("../../../../arcade/pip/PipOrchard.ttf");
        let new = include_bytes!("../../../../arcade/pip/revised.ttf");
        let plan = br#"{"version":1,"redrawn":["!","0"]}"#;
        assert!(check(old, new, plan, &["0!"]).unwrap().matches);
        let protected = br#"{"version":1,"redrawn":["!","0"],"preserve_ink_bounds":true}"#;
        let result = check(old, new, protected, &["0!"]).unwrap();
        assert!(result.matches);
        assert!(result.changed_ink_bounds.unwrap().is_empty());
        let unedited = check(old, old, plan, &["0!"]).unwrap();
        assert!(unedited.changed_ink_bounds.is_none());
        assert!(!unedited.matches);
        assert_eq!(unedited.missing.redrawn, BTreeSet::from(['!', '0']));
        for bad in [
            r#"{}"#,
            r#"{"version":2}"#,
            r#"{"version":1,"metrics":["0"]}"#,
            r#"{"version":1,"added":["A"],"redrawn":["A"]}"#,
            r#"{"version":1,"metric_details":{"1":{"advance":[1,1],"left_side_bearing":[0,1]},"\u0031":{"advance":[0,1],"left_side_bearing":[0,1]}}}"#,
        ] {
            assert!(check(old, new, bad.as_bytes(), &["0!"]).is_err());
        }
        assert!(check(old, new, plan, &[""]).is_err());
    }
}
