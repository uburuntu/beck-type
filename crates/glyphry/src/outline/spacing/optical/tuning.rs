//! Use percentages directly, or estimate them from the current spacing
//! of explicitly reviewed pairs. A reviewed zero is a real decision.
use super::{Check, Drawing, Method, Model, Options, Use, measure_pairs, two};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Deserialize)]
#[serde(untagged)]
enum Config {
    Manual(Manual),
    Reviewed(Reviewed),
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Manual {
    version: u8,
    sampled_percent: u8,
    unseen_percent: u8,
    #[serde(default)]
    skip_unseen_lower_to_upper: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Reviewed {
    version: u8,
    reviewed_pairs: Vec<String>,
    expected: Option<Vec<i16>>,
    #[serde(default)]
    skip_unseen_lower_to_upper: bool,
}

pub(super) enum Tuning {
    Manual(Manual),
    Calibrated {
        pairs: BTreeSet<String>,
        skip_unseen_lower_to_upper: bool,
        strengths: [u8; 4],
    },
}

pub(super) enum Pass<'a> {
    Measure,
    Propose(Option<&'a Tuning>),
}

const GROUPS: [&str; 4] = [
    "capital_tighten",
    "capital_open",
    "lowercase_tighten",
    "lowercase_open",
];
fn group(first: char, amount: i16) -> usize {
    2 * usize::from(first.is_lowercase()) + usize::from(amount > 0)
}

pub(super) fn scaled(full: i16, percent: u8) -> i16 {
    (f64::from(full) * f64::from(percent) / 100.).round() as i16
}

// One vote per distinct pair. The threshold matters: an artist who
// leaves small suggestions alone can still prefer large adjustments.
// Choose the least intervention among equally close settings.
fn fit(rows: &[(i16, i16)], threshold: u16) -> (u8, Value) {
    let error = |percent: u8| -> u64 {
        rows.iter()
            .map(|&(full, accepted)| {
                let predicted = scaled(full, percent);
                let value = if predicted.unsigned_abs() >= threshold {
                    predicted
                } else {
                    0
                };
                u64::from(accepted.abs_diff(value))
            })
            .sum()
    };
    let enough = rows.len() >= 3;
    let percent = if enough {
        (0..=100).min_by_key(|&p| error(p)).unwrap()
    } else {
        0
    };
    (
        percent,
        json!({"examples":rows.len(),"percent":percent,"insufficient":!enough,
        "absolute_error":{"plain":error(0),"full":error(100),"fitted":error(percent)}}),
    )
}

impl Tuning {
    pub fn load(
        options: &Options<'_>,
        model: &Model<'_>,
        art: &BTreeMap<char, Drawing>,
        uses: &BTreeMap<String, Use>,
        report: &mut Value,
    ) -> Check<Option<Self>> {
        let Some(data) = options.tuning else {
            return Ok(None);
        };
        if options.inherit.is_some()
            || !matches!(options.method, Method::Optical | Method::Restrained)
        {
            return Err("use --tuning with optical or restrained fitting only".into());
        }
        let config: Config = crate::parse(data, "optical tuning")?;
        let settings = match config {
            Config::Manual(m) => {
                if m.version != 1 || m.sampled_percent > 100 || m.unseen_percent > 100 {
                    return Err("choose tuning version 1 and percentages from 0 to 100".into());
                }
                report["tuning"] = json!(m);
                Self::Manual(m)
            }
            Config::Reviewed(r) => {
                if r.version != 2 || !(3..=2048).contains(&r.reviewed_pairs.len()) {
                    return Err("choose tuning version 2 and 3 to 2048 reviewed pairs".into());
                }
                if r.expected
                    .as_ref()
                    .is_some_and(|v| v.len() != r.reviewed_pairs.len())
                {
                    return Err(
                        "expected needs one kerning value per reviewed pair, in order".into(),
                    );
                }
                let mut controls = BTreeMap::new();
                for (index, pair) in r.reviewed_pairs.iter().enumerate() {
                    let invalid = || {
                        format!(
                            "reviewed_pairs[{index}] needs a distinct mapped pair of same-script letters"
                        )
                    };
                    let (a, b) = two(pair).map_err(|_| invalid())?;
                    if !(a.is_alphabetic()
                        && b.is_alphabetic()
                        && art.contains_key(&a)
                        && art.contains_key(&b))
                        || model.layout.scripts.get(&a) != model.layout.scripts.get(&b)
                        || controls.contains_key(pair)
                    {
                        return Err(invalid());
                    }
                    if let Some(expected) = &r.expected
                        && expected[index]
                            != model.layout.pairs.get(pair).copied().unwrap_or_default()
                    {
                        return Err(format!(
                            "reviewed_pairs[{index}] differs from the pinned value. Include the spacing patch with --review or verify current kerning"
                        ));
                    }
                    controls.insert(pair.clone(), uses.get(pair).cloned().unwrap_or_default());
                }
                let pairs = controls.keys().cloned().collect();
                let mut scan = json!({});
                let candidates =
                    measure_pairs(model, art, options, controls, Pass::Measure, &mut scan)?;
                let mut examples: [Vec<_>; 4] = Default::default();
                for s in &candidates {
                    let first = two(&s.pair)?.0;
                    let accepted = model.layout.pairs.get(&s.pair).copied().unwrap_or_default();
                    examples[group(first, s.adjustment)].push((s.adjustment, accepted));
                }
                if examples.iter().all(|set| set.len() < 3) {
                    return Err("no direction and case has three measurable reviewed suggestions. Add more reviewed pairs or check the threshold".into());
                }
                let mut groups = json!({});
                let strengths = std::array::from_fn(|i| {
                    let (percent, stats) = fit(&examples[i], options.threshold);
                    groups[GROUPS[i]] = stats;
                    percent
                });
                report["tuning"] = json!({
                    "version":2,"reviewed":r.reviewed_pairs.len(),"measured":candidates.len(),
                    "skipped":scan["skipped"],"groups":groups,
                    "skip_unseen_lower_to_upper":r.skip_unseen_lower_to_upper
                });
                Self::Calibrated {
                    pairs,
                    strengths,
                    skip_unseen_lower_to_upper: r.skip_unseen_lower_to_upper,
                }
            }
        };
        Ok(Some(settings))
    }

    pub fn reviewed(&self, pair: &str) -> bool {
        matches!(self,Self::Calibrated{pairs,..} if pairs.contains(pair))
    }

    pub fn strength(&self, item: &Use, a: char, b: char, full: i16) -> u8 {
        let unseen = item.occurrences == 0;
        let lower_to_upper = unseen && a.is_lowercase() && b.is_uppercase();
        match self {
            Self::Manual(m) if lower_to_upper && m.skip_unseen_lower_to_upper => 0,
            Self::Manual(m) if unseen => m.unseen_percent,
            Self::Manual(m) => m.sampled_percent,
            Self::Calibrated {
                skip_unseen_lower_to_upper: true,
                ..
            } if lower_to_upper => 0,
            Self::Calibrated { strengths, .. } => strengths[group(a, full)],
        }
    }
}
