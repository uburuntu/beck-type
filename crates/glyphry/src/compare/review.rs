//! Check an agreed default-instance edit and protected text together.
//! Exact metric pairs allow a bearing adjustment without authorizing an
//! arbitrary change to the advance of the same character.

use super::{Changes, MetricChange, Report, Sample, fonts, text};
use crate::{document::Unique, label, parse};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Expected {
    version: u8,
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
pub struct Review {
    pub matches: bool,
    pub actual: Report,
    pub unexpected: Changes,
    pub missing: Changes,
    /// Metric locations shared by the two change sets, with wrong values.
    pub wrong_metrics: BTreeSet<char>,
    /// Count includes labels that were incomplete in one or both fonts.
    pub checked: usize,
    pub incomplete_before: Vec<usize>,
    pub incomplete_after: Vec<usize>,
    pub shifted: Vec<Shift>,
}

/// Compare exact expected drawings, coverage and horizontal metrics. Require
/// unchanged line metrics and complete, positionally identical shaped samples.
/// Supply a version 1 JSON object with optional added, removed, redrawn and
/// metric_details fields as in [Report]. Only changed metrics belong here.
/// Input text is never copied into the report. Sample indices start at zero.
pub fn check(
    before: &[u8],
    after: &[u8],
    expected: &[u8],
    samples: &[impl AsRef<str>],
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
    let actual = fonts(before, after)?;
    let mut report = Review {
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
        actual,
        checked: samples.len(),
        incomplete_before: Vec::new(),
        incomplete_after: Vec::new(),
        shifted: Vec::new(),
    };
    text::walk(
        before,
        after,
        samples,
        label::Options::default(),
        |index, outcome| {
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
        },
    )?;
    report.matches = report.actual.changes == wanted
        && report.wrong_metrics.is_empty()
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
        let unedited = check(old, old, plan, &["0!"]).unwrap();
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
