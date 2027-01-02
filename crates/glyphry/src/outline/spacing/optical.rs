//! Reversible, sample-led spacing advice for standalone outline faces.
//! An optical target is a design preference. Exact clearance is a
//! separate constraint, checked on the actual TrueType contours.
mod inherit;
pub(in crate::outline) mod profile;
mod tuning;
use super::{Change, Proposal, Relation, distance, labels::Layout};
use crate::{
    digest,
    outline::{self, Drawing, Item, Source, edit, sketch},
    project,
};
use kurbo::Vec2;
use profile::Profile;
use serde::Serialize;
use serde_json::{Value, json};
use std::{collections::BTreeMap, path::Path};

type Check<T> = Result<T, String>;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Default)]
#[serde(rename_all = "snake_case")]
pub enum Method {
    #[default]
    Optical,
    /// Keep at least the target separation on the actual curves when
    /// tightening. Leave pairs already closer than the target alone.
    Restrained,
    /// Fit every eligible pair to its nearest curve distance.
    MinimumGap,
    /// Only widen gaps below the minimum. Include one-unit corrections.
    OpenTight,
}

impl Method {
    fn uses_target(self) -> bool {
        matches!(self, Self::Optical | Self::Restrained)
    }
}

/// All lengths are in font units. Supply a target, a two-letter reference,
/// or neither to use same-script control letters by case.
pub struct Options<'a> {
    pub samples: Option<&'a [u8]>,
    /// Optionally carry an unapproved outline proposal through the fit.
    pub review: Option<&'a [u8]>,
    pub all_pairs: bool,
    /// Version 1 sets sample and unseen percentages. Version 2 calibrates
    /// strengths from the accepted spacing of explicitly reviewed pairs.
    pub tuning: Option<&'a [u8]>,
    /// Expand accepted pairs by left and right side classes instead of fitting.
    pub inherit: Option<&'a [u8]>,
    /// Allow a smaller negative value when an accent needs room.
    pub adapt: bool,
    pub target: Option<u16>,
    pub reference: Option<&'a str>,
    pub min_gap: u16,
    pub threshold: u16,
    pub limit: usize,
    pub method: Method,
    /// An optional list of sizes for the before/after PNG.
    pub sizes: &'a [u16],
}
impl Default for Options<'_> {
    fn default() -> Self {
        Self {
            samples: None,
            review: None,
            all_pairs: false,
            tuning: None,
            inherit: None,
            adapt: false,
            target: None,
            reference: None,
            min_gap: 36,
            threshold: 22,
            limit: 64,
            method: Method::Optical,
            sizes: &[],
        }
    }
}

/// A spacing proposal can go directly to preview, spacing, or apply.
/// No patch is emitted when no safe edits remain.
pub struct Advice {
    pub report: Value,
    pub patch: Option<Vec<u8>>,
    pub png: Option<Vec<u8>>,
}

#[derive(Default, Clone)]
struct Use {
    occurrences: usize,
    min_gap: u16,
    join: bool,
    protected: bool,
}

fn uses(layout: &Layout, all: bool, opening: bool) -> Check<BTreeMap<String, Use>> {
    let mut use_map = BTreeMap::<String, Use>::new();
    for label in &layout.labels {
        for (a, b) in label.text.chars().zip(label.text.chars().skip(1)) {
            if a.is_whitespace() || b.is_whitespace() {
                continue;
            }
            let pair = format!("{a}{b}");
            let entry = use_map.entry(pair.clone()).or_default();
            entry.occurrences += 1;
            entry.min_gap = entry.min_gap.max(label.min_gap);
            entry.join |= label.joins.contains(&pair);
            entry.protected |= label.guard;
        }
    }
    if all {
        let alphabet: Vec<_> = layout
            .scripts
            .iter()
            .filter(|(c, _)| c.is_alphabetic() || opening && !c.is_whitespace())
            .collect();
        if alphabet.len() > 512 {
            return Err("choose a sample list above 512 spacing characters".into());
        }
        for &(a, left) in &alphabet {
            for &(b, right) in &alphabet {
                if left == right || opening && layout.comparable(*a, *b) {
                    use_map.entry(format!("{a}{b}")).or_default();
                }
            }
        }
    }
    Ok(use_map)
}

fn two(pair: &str) -> Check<(char, char)> {
    let mut chars = pair.chars();
    match (chars.next(), chars.next(), chars.next()) {
        (Some(a), Some(b), None) => Ok((a, b)),
        _ => Err("choose a reference containing exactly two mapped letters".into()),
    }
}

struct Model<'a> {
    profiles: BTreeMap<char, Profile>,
    cap: f64,
    layout: &'a Layout,
}

impl Model<'_> {
    fn reference(&self, pair: &str) -> Option<f64> {
        let (a, b) = two(pair).ok()?;
        if self.layout.scripts.get(&a)? != self.layout.scripts.get(&b)? {
            return None;
        }
        let (measure, _) = self
            .profiles
            .get(&a)?
            .separation(self.profiles.get(&b)?, self.cap)?;
        Some(measure + f64::from(*self.layout.pairs.get(pair).unwrap_or(&0)))
    }

    fn target(&self, c: char, explicit: Option<f64>) -> (f64, &'static str) {
        if let Some(value) = explicit {
            return (value, "chosen");
        }
        let key = match (self.layout.scripts[&c], c.is_lowercase()) {
            ("Latin", false) => "HH",
            ("Latin", true) => "nn",
            ("Cyrillic", false) => "НН",
            ("Cyrillic", true) => "пп",
            ("Greek", false) => "ΗΗ",
            ("Greek", true) => "ηη",
            _ => "",
        };
        if let Some(value) = self.reference(key)
            && (20.0..=300.).contains(&value)
        {
            (value, key)
        } else {
            ((self.cap * 0.14).round(), "cap_height")
        }
    }
}

#[derive(Serialize)]
struct Suggestion {
    #[serde(skip_serializing_if = "Option::is_none")]
    donor: Option<String>,
    pair: String,
    occurrences: usize,
    reference: &'static str,
    target: f64,
    optical_before: Option<f64>,
    optical_after: Option<f64>,
    gap_before: f64,
    gap_after: f64,
    minimum: u16,
    adjustment: i16,
    #[serde(skip_serializing_if = "Option::is_none")]
    full_adjustment: Option<i16>,
    limited: bool,
}

fn clearance(left: &Drawing, right: &Drawing, adjustment: i16) -> Check<Option<f64>> {
    let origin = f64::from(left.width) + f64::from(adjustment);
    let (relation, gap) = distance::measure(&left.paths, &right.paths, Vec2::new(origin, 0.))
        .ok_or("could not resolve optical clearance on these curves")?;
    Ok((relation == Relation::Separate).then_some(gap.distance))
}

// The closest points can lie on different rows. Use the sampled profile
// for a preference only. Every accepted endpoint must pass the curve test.
fn safe_delta(
    left: &Drawing,
    right: &Drawing,
    want: i16,
    minimum: u16,
) -> Check<Option<(i16, f64)>> {
    let mut low = want;
    let mut high = low;
    let safe = |d| -> Check<Option<f64>> {
        Ok(clearance(left, right, d)?.filter(|g| *g + distance::TOUCH >= f64::from(minimum)))
    };
    // Moving outward by less than the shortfall cannot be sufficient.
    // If there is contact, try progressively larger steps, then bisect.
    let mut last = loop {
        let gap = clearance(left, right, high)?;
        if let Some(g) = gap
            && g + distance::TOUCH >= f64::from(minimum)
        {
            break g;
        }
        if high >= 260 {
            return Ok(None);
        }
        low = high;
        let step = (f64::from(minimum) - gap.unwrap_or(0.))
            .ceil()
            .clamp(1., 520.) as i16;
        high = (high + step).min(260);
    };
    while high - low > 1 {
        let mid = low + (high - low) / 2;
        if let Some(g) = safe(mid)? {
            high = mid;
            last = g;
        } else {
            low = mid;
        }
    }
    Ok(Some((high, last)))
}

fn round(gap: f64) -> f64 {
    (gap * 100.).round() / 100.
}

fn controls(options: &Options<'_>, model: &Model<'_>) -> Check<Option<f64>> {
    if !(1..=8192).contains(&options.limit)
        || !(1..=250).contains(&options.threshold)
        || !(1..=250).contains(&options.min_gap)
    {
        return Err("choose 1 to 8192 edits and a minimum gap and threshold from 1 to 250".into());
    }
    match (options.target, options.reference) {
        (None, None) => Ok(None),
        _ if !options.method.uses_target() => Err("clearance methods use --min-gap alone".into()),
        (Some(value), None) if (1..=500).contains(&value) => Ok(Some(f64::from(value))),
        (None, Some(pair)) => model
            .reference(pair)
            .filter(|v| *v > 0.)
            .map(Some)
            .ok_or("use a measurable same-script pair as the reference".into()),
        _ => Err("choose either a target from 1 to 500 or one reference pair".into()),
    }
}

// Keep the untruncated pair measurements separate from proposal selection.
// Every mode still checks the final set against adjacent reductions.
fn measure_pairs(
    model: &Model<'_>,
    art: &BTreeMap<char, Drawing>,
    options: &Options<'_>,
    mut uses: BTreeMap<String, Use>,
    pass: tuning::Pass<'_>,
    report: &mut Value,
) -> Check<Vec<Suggestion>> {
    let chosen = controls(options, model)?;
    let tuning = match pass {
        tuning::Pass::Measure => None,
        tuning::Pass::Propose(t) => t,
    };
    let layout = model.layout;
    let opening = options.method == Method::OpenTight;
    let mut inherited = BTreeMap::new();
    if let Some(bytes) = options.inherit {
        inherited = inherit::expand(layout, bytes)?;
        uses = inherited
            .keys()
            .map(|key| (key.clone(), uses.remove(key).unwrap_or_default()))
            .collect();
        report["method"] = json!("inherit");
    }
    let mut blocked = vec![];
    let mut alternatives = vec![];
    let mut skipped = BTreeMap::new();
    let mut skip = |reason: &'static str| *skipped.entry(reason).or_insert(0usize) += 1;
    // Control points bound a quadratic, including its off-curve extrema.
    // Skip only openings already certain to clear the requested floor.
    let mut right_bounds = BTreeMap::new();
    if opening {
        for (&c, d) in art {
            let edge = d
                .contours
                .iter()
                .flatten()
                .flatten()
                .map(|p| p[0])
                .max()
                .unwrap_or(0);
            right_bounds.insert(c, i32::from(d.width) - i32::from(edge));
        }
    }
    let mut candidates = vec![];
    for (pair, item) in &uses {
        let (a, b) = two(pair)?;
        if item.join {
            skip("intentional_join");
            continue;
        }
        if item.protected {
            skip("guarded_label");
            continue;
        }
        if layout.scores.contains(a) || layout.scores.contains(b) {
            skip("figures");
            continue;
        }
        if tuning.is_some_and(|t| t.reviewed(pair)) {
            skip("reviewed");
            continue;
        }
        if matches!(pass, tuning::Pass::Propose(_)) && layout.pairs.contains_key(pair) {
            skip("existing");
            continue;
        }
        let eligible = if opening {
            layout.comparable(a, b)
        } else {
            a.is_alphabetic() && b.is_alphabetic() && layout.scripts[&a] == layout.scripts[&b]
        };
        if !eligible {
            skip("outside_scope");
            continue;
        }
        if let Some(t @ tuning::Tuning::Manual(_)) = tuning
            && t.strength(item, a, b, 0) == 0
        {
            skip("tuning_excluded");
            continue;
        }
        let minimum = options.min_gap.max(item.min_gap);
        let (left, right) = (&art[&a], &art[&b]);
        if opening && right_bounds[&a] + i32::from(right.left) >= i32::from(minimum) {
            skip("already_clear");
            continue;
        }
        let separation = model
            .profiles
            .get(&a)
            .and_then(|p| p.separation(model.profiles.get(&b)?, model.cap));
        let donor = inherited.get(pair);
        // Punctuation can sit entirely below the baseline. Opening uses
        // actual curves even when there are no rows to compare.
        let (desired, target, reference) = if opening {
            (0, f64::from(minimum), "minimum_gap")
        } else if let Some((optical, _)) = separation {
            let (target, reference) = match donor {
                Some(key) => (optical + f64::from(layout.pairs[key]), "inherited"),
                None => model.target(a, chosen),
            };
            ((target - optical).round() as i16, target, reference)
        } else {
            skip("insufficient_rows");
            continue;
        };
        if options.method.uses_target() && desired.unsigned_abs() < options.threshold {
            skip("within_threshold");
            continue;
        }
        let Some(before) = clearance(left, right, 0)? else {
            skip("contact");
            continue;
        };
        let desired = match options.method {
            Method::Optical | Method::Restrained => desired,
            Method::MinimumGap => -260,
            Method::OpenTight if before + distance::TOUCH >= f64::from(minimum) => {
                skip("already_clear");
                continue;
            }
            Method::OpenTight => 0,
        };
        // A deep recess can make the optical gap look generous even
        // when the nearest strokes are already close. Apply the target
        // as a second floor only on reductions. Using a larger global
        // min_gap instead would also spread ordinary short pairs apart.
        let minimum = if options.method == Method::Restrained && desired < 0 {
            let floor = minimum.max(target.ceil() as u16);
            if before <= f64::from(floor) + distance::TOUCH {
                skip("already_close");
                continue;
            }
            floor
        } else {
            minimum
        };
        let bound = (i32::from(left.width) * 45 / 100).min(260) as i16;
        // Do not tuck a disconnected detail through its neighbour.
        // On every observed row leave room for the full clearance.
        let floor = separation.map_or(0, |(_, horizontal)| {
            (f64::from(minimum) - horizontal - 1e-8).ceil() as i16
        });
        if floor > 260 {
            skip("no_safe_fit");
            continue;
        }
        let want = if donor.is_some() {
            desired
                .max(floor)
                .max(1_i16.saturating_sub(left.width as i16))
        } else {
            desired.clamp(floor.max(-bound), 260)
        };
        let Some((delta, after)) = safe_delta(left, right, want, minimum)? else {
            skip("no_safe_fit");
            continue;
        };
        if let Some(key) = donor
            && delta != desired
        {
            let (relation, gap) = distance::measure(
                &left.paths,
                &right.paths,
                Vec2::new(f64::from(left.width) + f64::from(desired), 0.),
            )
            .ok_or("could not resolve inherited clearance")?;
            let eligible = desired < delta && delta < 0;
            let finding = json!({"pair":pair,"donor":key,"adjustment":desired,"minimum":minimum,
                "relation":relation,"gap":round(gap.distance),"left":[round(gap.left.x),round(gap.left.y)],
                "right":[round(gap.right.x),round(gap.right.y)],"alternative":eligible.then_some(delta)});
            if !options.adapt || !eligible {
                blocked.push(finding);
                skip("clearance_conflict");
                continue;
            }
            alternatives.push(finding);
        }
        if delta.unsigned_abs() < options.threshold {
            skip("within_threshold");
            continue;
        }
        // Scale the safe adjustment, not the unconstrained target. The
        // requested floor still applies, including to partial openings.
        let full = delta;
        let percent = tuning.map_or(100, |t| t.strength(item, a, b, full));
        if percent == 0 {
            skip("tuning_excluded");
            continue;
        }
        let (delta, after) = if percent == 100 {
            (delta, after)
        } else {
            let scaled = tuning::scaled(full, percent);
            if scaled.unsigned_abs() < options.threshold {
                skip("below_tuned_threshold");
                continue;
            }
            let Some((part, gap)) = safe_delta(left, right, scaled.max(floor), minimum)? else {
                skip("no_safe_fit");
                continue;
            };
            if part.unsigned_abs() < options.threshold
                || part.signum() != full.signum()
                || part.unsigned_abs() > full.unsigned_abs()
            {
                skip("clearance_conflict");
                continue;
            }
            (part, gap)
        };
        let optical = separation.map(|(gap, _)| gap);
        let after_optical = optical.map(|gap| gap + f64::from(delta));
        if options.method.uses_target()
            && let Some((start, end)) = optical.zip(after_optical)
            && (end - target).abs() >= (start - target).abs()
        {
            skip("clearance_conflict");
            continue;
        }
        candidates.push(Suggestion {
            donor: donor.cloned(),
            pair: pair.clone(),
            occurrences: item.occurrences,
            reference: if !options.method.uses_target() {
                "minimum_gap"
            } else {
                reference
            },
            target: if !options.method.uses_target() {
                f64::from(minimum)
            } else {
                target
            },
            optical_before: optical,
            optical_after: after_optical.map(round),
            gap_before: round(before),
            gap_after: round(after),
            minimum,
            adjustment: delta,
            full_adjustment: tuning.map(|_| full),
            limited: if !options.method.uses_target() {
                delta == -bound
            } else {
                full != desired
            },
        });
    }
    report["blocked"] = json!(blocked);
    report["alternatives"] = json!(alternatives);
    report["checked"] = json!(uses.len());
    report["skipped"] = json!(skipped);
    Ok(candidates)
}

fn suggestions(
    model: &Model<'_>,
    art: &BTreeMap<char, Drawing>,
    options: &Options<'_>,
    report: &mut Value,
) -> Check<BTreeMap<String, Change>> {
    let layout = model.layout;
    let uses = uses(
        layout,
        options.all_pairs,
        options.method == Method::OpenTight,
    )?;
    let tuning = tuning::Tuning::load(options, model, art, &uses, report)?;
    let mut candidates = measure_pairs(
        model,
        art,
        options,
        uses,
        tuning::Pass::Propose(tuning.as_ref()),
        report,
    )?;
    // Check the narrowest possible next step, including adjustments
    // already made by the artist. A third letter must never start inside
    // the advance of the first on account of one of these reductions.
    let mut incoming = BTreeMap::<char, i32>::new();
    let mut outgoing = BTreeMap::<char, i32>::new();
    let all = layout
        .pairs
        .iter()
        .map(|(pair, &d)| (pair, d))
        .chain(candidates.iter().map(|s| (&s.pair, s.adjustment)));
    for (pair, d) in all.filter(|(_, d)| *d < 0) {
        let (a, b) = two(pair)?;
        let overrun = -i32::from(d);
        let prior = incoming.entry(b).or_default();
        *prior = (*prior).max(overrun);
        let later = outgoing.entry(a).or_default();
        *later = (*later).max(overrun);
    }
    let before_neighbors = candidates.len();
    candidates.retain(|s| {
        if s.adjustment >= 0 {
            return true;
        }
        let (a, b) = two(&s.pair).unwrap();
        let reduction = -i32::from(s.adjustment);
        incoming.get(&a).copied().unwrap_or_default() + reduction < i32::from(art[&a].width)
            && outgoing.get(&b).copied().unwrap_or_default() + reduction < i32::from(art[&b].width)
    });
    if candidates.len() != before_neighbors {
        report["skipped"]["narrow_neighbor"] = json!(before_neighbors - candidates.len());
    }
    // Sampled pairs first, then largest change and frequency. BTreeMap
    // traversal supplies a stable tie break and deterministic cut-off.
    candidates.sort_by_key(|s| {
        std::cmp::Reverse((
            s.occurrences > 0,
            s.adjustment.unsigned_abs(),
            s.occurrences,
        ))
    });
    let count = candidates.len();
    let sampled = candidates.iter().take_while(|s| s.occurrences > 0).count();
    candidates.truncate(options.limit);
    let selected = sampled.min(candidates.len());
    report["selection"] = json!({
        "sampled":{"eligible":sampled,"selected":selected},
        "unseen":{"eligible":count-sampled,"selected":candidates.len()-selected}
    });
    let edits = candidates
        .iter()
        .map(|s| {
            (
                s.pair.clone(),
                Change {
                    before: None,
                    after: Some(s.adjustment),
                },
            )
        })
        .collect();
    report["eligible"] = json!(count);
    report["deferred"] = json!(count - candidates.len());
    report["suggestions"] = json!(candidates);
    Ok(edits)
}

/// Fit the requested words. Existing pairs, deliberate joins, tabular
/// characters, decimal scores and every pair in a guarded label stay put.
pub fn advise(dir: &Path, mut options: Options<'_>) -> Check<Advice> {
    if options.method == Method::OpenTight {
        options.threshold = 1;
    }
    if options.adapt && options.inherit.is_none() {
        return Err("use --adapt with --inherit".into());
    }
    if options.inherit.is_some() {
        if options.method != Method::Optical
            || options.all_pairs
            || options.target.is_some()
            || options.reference.is_some()
        {
            return Err("use --inherit separately from optical or all-pair fitting".into());
        }
        options.threshold = 1;
    } else if !options.all_pairs && options.samples.is_none() {
        return Err("give optical spacing a sample list or choose --all-pairs".into());
    }
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    let mut items = options
        .review
        .map(edit::items)
        .transpose()?
        .unwrap_or_default();
    let (source, version, pending) = if options.review.is_some() {
        if items.is_empty() {
            return Err("review a nonempty outline proposal".into());
        }
        let plan = edit::Plan::new(dir, &p, source, &items)?;
        (plan.source, plan.project, plan.pairs)
    } else {
        (source, p.clone(), BTreeMap::new())
    };
    let art = source.drawings()?;
    let font = outline::compile_drawings(&version, &source.design, &art)?;
    if !pending.is_empty() {
        super::verify(&font, &pending)?;
    }
    let mut layout = Layout::load(
        &source,
        &version,
        &font,
        super::labels::Input::Editor(options.samples),
    )?;
    // A pending deletion is just as intentional as a value. Keep it
    // protected, but never propagate a zero to a recipient.
    for key in pending.keys() {
        layout.pairs.entry(key.clone()).or_insert(0);
    }
    if options.samples.is_none() {
        layout.labels.clear();
        layout.origins.clear();
    }
    let cap = f64::from(source.design.cap_height);
    if layout.labels.iter().any(|s| s.min_gap > 1000) {
        return Err("choose sample minimums from 0 to 1000 font units".into());
    }
    let profiles = art
        .iter()
        .filter_map(|(&c, d)| Profile::measure(d, cap).map(|s| (c, s)))
        .collect();
    let model = Model {
        profiles,
        cap,
        layout: &layout,
    };
    let mut report = json!({
        "family":p.family,"source_sha256":source.fingerprint,"font_sha256":digest(&font),
        "method":options.method,"pending":items.len(),
        "profiles":model.profiles,"threshold":options.threshold,"limit":options.limit,"min_gap":options.min_gap,
        "reference":options.reference,"target":options.target,"all_pairs":options.all_pairs
    });
    let edits = suggestions(&model, &art, &options, &mut report)?;
    report["proposed"] = json!(edits.len());
    let mut patch = None;
    let mut next = None;
    if !edits.is_empty() {
        let proposal = Proposal {
            source_sha256: source.fingerprint.clone(),
            edits,
            recipe: None,
        };
        let data = if items.is_empty() {
            serde_json::to_vec_pretty(&proposal).unwrap()
        } else {
            match items.iter_mut().find_map(|item| match item {
                Item::Spacing(old) => Some(old),
                _ => None,
            }) {
                Some(old) => {
                    if let Some(recipe) = &old.recipe {
                        let values = proposal
                            .edits
                            .iter()
                            .map(|(key, value)| (key.clone(), value.after))
                            .collect();
                        old.recipe = Some(super::groups::manual(recipe, &values)?);
                    }
                    old.edits.extend(proposal.edits);
                }
                None => items.push(Item::Spacing(proposal)),
            }
            serde_json::to_vec(&items).unwrap()
        };
        let candidate = outline::preview(dir, &p, &data)?;
        let positions = layout.revised(&candidate)?;
        for (i, item) in layout.labels.iter().enumerate() {
            if item.guard && positions[i] != layout.origins[i] {
                return Err(format!("guarded sample {} moved", i + 1));
            }
        }
        report["candidate_sha256"] = json!(digest(&candidate.font));
        next = Some(candidate.font);
        patch = Some(data);
    }
    let png = if options.sizes.is_empty() {
        None
    } else {
        let mut texts: Vec<_> = layout
            .labels
            .iter()
            .map(|label| label.typed.clone().unwrap_or_else(|| label.text.clone()))
            .collect();
        if texts.is_empty() {
            texts.extend(
                report["suggestions"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .take(12)
                    .map(|s| s["pair"].as_str().unwrap().repeat(3)),
            );
        }
        Some(sketch::compare(
            &font,
            next.as_deref(),
            &art,
            &texts,
            options.sizes,
            &mut report,
        )?)
    };
    source.confirm(dir, &p)?;
    Ok(Advice { report, patch, png })
}
