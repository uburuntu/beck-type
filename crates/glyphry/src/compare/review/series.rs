//! One approval file for a set of agreed locations on a variable axis.
//! Reuse exact single-location plans. A good default must never mask a
//! missing redraw at another weight, or a change to an untouched control.
use super::{Review, check_at, proof};
use crate::{document::Unique, label, parse};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json, value::RawValue};
use std::collections::BTreeSet;

#[derive(Deserialize)]
struct Header {
    version: u8,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    version: u8,
    axis: String,
    language: Option<String>,
    features: Option<Unique<String, u32>>,
    cases: Vec<Case>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Case {
    at: Vec<f32>,
    // Reuse the strict version 1 parser, including duplicate metric keys.
    expect: Box<RawValue>,
}

/// All locations are checked even after a mismatch. Reports contain sample
/// indices only. The optional HTML page includes private words and artwork.
#[derive(Debug, Serialize)]
pub struct Series {
    pub matches: bool,
    pub axis: String,
    pub locations: Vec<Review>,
}

#[derive(Debug, Serialize)]
#[serde(untagged)]
pub enum ResultSet {
    One(Box<Review>),
    Several(Series),
}

type Check<T> = Result<T, String>;

/// Version 1 checks one location with the supplied label options. Version 2
/// captures all settings in the plan for a repeatable multi-location check.
pub fn run(
    before: &[u8],
    after: &[u8],
    plan: &[u8],
    samples: &[impl AsRef<str>],
    options: label::Options<'_>,
    html: bool,
) -> Check<(ResultSet, Option<String>)> {
    let header: Header = parse(plan, "revision expectations")?;
    if header.version == 1 {
        let result = check_at(before, after, plan, samples, options.clone())?;
        let page = html
            .then(|| proof::payload(before, after, samples, options, &result).map(proof::page))
            .transpose()?;
        return Ok((ResultSet::One(Box::new(result)), page));
    }
    if header.version != 2 {
        return Err("expected revision plan version 1 or 2".into());
    }
    if !options.axes.is_empty()
        || !options.features.is_empty()
        || options.language.is_some()
        || options.direction.is_some()
    {
        return Err("put all settings in the version 2 revision plan".into());
    }
    let plan: Plan = parse(plan, "family revision plan")?;
    let mut count = 0;
    let mut seen = Vec::new();
    for case in &plan.cases {
        if case.at.is_empty() {
            return Err("each revision case needs at least one coordinate".into());
        }
        count += case.at.len();
        if count > 32 {
            return Err("choose up to 32 locations in a revision plan".into());
        }
        for &at in &case.at {
            if !at.is_finite() || seen.contains(&at) {
                return Err("choose distinct finite coordinates for the revision".into());
            }
            seen.push(at);
        }
    }
    if plan.version != 2 || count == 0 {
        return Err("expected at least one case in a version 2 revision plan".into());
    }
    let settings = label::Options {
        language: plan.language.as_deref(),
        features: plan
            .features
            .iter()
            .flat_map(|map| map.0.iter().map(|(tag, v)| (tag.as_str(), *v)))
            .collect(),
        ..Default::default()
    };
    let mut locations = Vec::with_capacity(count);
    let mut pages = Vec::new();
    let mut budget = 48 * 1024 * 1024_usize;
    let mut resolved = BTreeSet::new();
    for case in &plan.cases {
        for &at in &case.at {
            let mut choice = settings.clone();
            choice.axes.push((&plan.axis, at));
            let index = locations.len() + 1;
            let report = check_at(
                before,
                after,
                case.expect.get().as_bytes(),
                samples,
                choice.clone(),
            )
            .map_err(|e| format!("location {index}: {e}"))?;
            let axes = &report
                .settings
                .as_ref()
                .ok_or("missing revision settings")?
                .axes;
            // Different requests can round to exactly the same F2DOT14
            // setting. Do not count one comparison twice.
            let key = axes.each_ref().map(|a| a[&plan.axis].normalized);
            if !resolved.insert(key) {
                return Err(format!(
                    "location {index} repeats an earlier normalized coordinate in both fonts"
                ));
            }
            if html {
                let data = proof::payload(before, after, samples, choice, &report)?;
                budget = budget
                    .checked_sub(data.to_string().len())
                    .ok_or("choose fewer locations or omit --proof above 48 MiB of proof data")?;
                pages.push(data);
            }
            locations.push(report);
        }
    }
    let matches = locations.iter().all(|r| r.matches);
    let page = html.then(|| {
        let mut data = json!({"axis":plan.axis,"matches":matches});
        data["locations"] = Value::Array(pages);
        proof::page(data)
    });
    Ok((
        ResultSet::Several(Series {
            matches,
            axis: plan.axis,
            locations,
        }),
        page,
    ))
}
