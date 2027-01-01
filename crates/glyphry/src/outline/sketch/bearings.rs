//! Fit the sides of an initial drawing sheet before pair work. The SVG is
//! still the artist's editable master. No extra file is needed at build time.
use super::{
    Check, PageCache, Source, Unique, Value, candidate, digest, json, label, print, project, sizes,
};
use crate::outline::{Drawing, spacing::optical::profile::Profile};
use kurbo::Affine;
use std::{collections::BTreeMap, path::Path};

/// Adjust both sides to half the desired gap. An explicit group uses
/// `[left,right]` in font units, where null retains that side as drawn.
#[derive(Default)]
pub struct Options<'a> {
    pub target: Option<u16>,
    pub exceptions: Option<&'a [u8]>,
    pub tabular: Option<&'a str>,
    pub cutout: Option<&'a str>,
    pub samples: Option<&'a [u8]>,
    pub sizes: &'a [u16],
}

pub struct Fit {
    pub report: Value,
    pub sheet: String,
    pub png: Vec<u8>,
    pub patch: Vec<u8>,
}

type Sides = [Option<u16>; 2];
struct Shift {
    left: i32,
    advance: u16,
}

fn adjust(profile: &Profile, target: Option<u16>, sides: Option<Sides>) -> Check<Shift> {
    let side = |ink: f64, optical: f64, index: usize| {
        if let Some(values) = sides {
            values[index].map_or(0, |v| (f64::from(v) - ink).round() as i32)
        } else if let Some(target) = target {
            // Never subtract so much from a recess that its outermost
            // point has less than 20 units of breathing room.
            let delta = (f64::from(target) / 2. - optical).max(20. - ink).round() as i32;
            if delta.abs() >= 4 { delta } else { 0 }
        } else {
            0
        }
    };
    let left = side(profile.left, profile.optical_left, 0);
    let right = side(profile.right, profile.optical_right, 1);
    let advance = i32::from(profile.advance) + left + right;
    if !(1..=4000).contains(&advance) {
        return Err("sidebearings leave an invalid advance".into());
    }
    Ok(Shift {
        left,
        advance: advance as u16,
    })
}

// Replace only width values and wrap each shifted glyph's children. Preserve
// comments, shared definitions, styling, local transforms and board layout.
fn rewrite(svg: &str, shifts: &BTreeMap<String, Shift>) -> Check<String> {
    let doc = roxmltree::Document::parse(svg).map_err(|_| "expected a validated SVG")?;
    let root = doc.root_element();
    let em = root
        .attribute("data-em")
        .unwrap_or("1000")
        .parse::<f64>()
        .map_err(|_| "invalid data-em")?;
    let mut edits = vec![];
    for group in root.descendants().filter(|n| n.is_element()) {
        let Some(name) = group
            .attribute("data-chars")
            .or_else(|| group.attribute("data-char"))
        else {
            continue;
        };
        let Some(change) = shifts.get(name) else {
            continue;
        };
        let width = group
            .attribute_node("data-width")
            .or_else(|| group.attribute_node("data-advance"))
            .ok_or("missing original advance")?;
        let value = f64::from(change.advance) * em / 1000.;
        edits.push((width.range_value(), value.to_string()));
        if change.left != 0 {
            let start = group.first_child().ok_or("empty drawing")?.range().start;
            let end = group.last_child().unwrap().range().end;
            let shift = f64::from(change.left) * em / 1000.;
            let prefix = if group.default_namespace() == Some("http://www.w3.org/2000/svg") {
                ""
            } else {
                r#" xmlns="http://www.w3.org/2000/svg""#
            };
            edits.push((
                start..start,
                format!(r#"<g{prefix} transform="translate({shift} 0)">"#),
            ));
            edits.push((end..end, "</g>".into()));
        }
    }
    edits.sort_by_key(|(range, _)| range.start);
    let mut output = svg.to_owned();
    for (span, content) in edits.into_iter().rev() {
        output.replace_range(span, &content)
    }
    Ok(output)
}

fn same(old: &Drawing, new: &Drawing, shift: Option<&Shift>) -> bool {
    let (left, advance) = shift.map_or((0, old.width), |s| (s.left, s.advance));
    let transform = Affine::translate((f64::from(left), 0.));
    new.width == advance
        && old
            .paths
            .iter()
            .map(|path| transform * path)
            .eq(new.paths.iter().cloned())
}

/// Create an independent SVG, comparison proof and conditional first proposal.
/// Already accepted advances stay locked. Both versions must compile. Even
/// an incidental rounding change in a contour prevents a silent refit.
pub fn fit(dir: &Path, svg: &str, options: Options<'_>) -> Check<Fit> {
    let p = project(dir)?;
    let source = Source::load(dir, &p)?;
    if !source.design.drawings.0.is_empty() {
        return Err(
            "fit the first sheet in an empty outline project before accepting advances".into(),
        );
    }
    if !matches!(options.target, None | Some(40..=500))
        || options.target.is_none() && options.exceptions.is_none()
    {
        return Err("choose a target gap from 40 to 500 or specify individual bearings".into());
    }
    let mut overrides: BTreeMap<String, Sides> = match options.exceptions {
        Some(bytes) => crate::parse::<Unique<String, Sides>>(bytes, "sidebearing choices")?.0,
        None => BTreeMap::new(),
    };
    let opts = super::Options {
        cutout: options.cutout,
        tabular: options.tabular,
        ..Default::default()
    };
    let mut cache = PageCache::default();
    let before = candidate(dir, svg, &opts, &mut cache)?;
    let mut shifts = BTreeMap::new();
    let mut rows = vec![];
    let panels = cache.trial(source.design.page, svg, options.cutout)?;
    let mut held = vec![];
    for panel in &panels {
        let group = panel.group.as_str();
        let value = overrides.remove(group);
        if !group.chars().all(char::is_alphabetic)
            || group
                .chars()
                .any(|c| options.tabular.unwrap_or_default().contains(c))
        {
            if value.is_some() {
                return Err(format!(
                    "keep figures, symbols and tabular groups fixed ({group})"
                ));
            }
            held.push(group);
            continue;
        }
        let first = group.chars().next().unwrap();
        let d = &before.art[&first];
        let Some(profile) = Profile::measure(d, f64::from(source.design.cap_height)) else {
            if value.is_some() {
                return Err(format!("no visible body for {group}"));
            }
            held.push(group);
            continue;
        };
        let shift = adjust(&profile, options.target, value).map_err(|e| format!("{group}: {e}"))?;
        let right = i32::from(shift.advance) - i32::from(d.width) - shift.left;
        let after = [
            profile.left + f64::from(shift.left),
            profile.right + f64::from(right),
        ];
        rows.push(json!({"group":group,"before":profile,"manual":value.is_some(),"shift":shift.left,"advance":shift.advance,"after":after}));
        if shift.left != 0 || right != 0 {
            shifts.insert(group.to_owned(), shift);
        }
    }
    if let Some((key, _)) = overrides.first_key_value() {
        return Err(format!(
            "name the whole drawing group in bearing choices, check {key:?}"
        ));
    }
    let sheet = rewrite(svg, &shifts)?;
    let after = candidate(dir, &sheet, &opts, &mut cache)?;
    let changed: Vec<_> = panels
        .iter()
        .filter_map(|panel| {
            let c = panel.group.chars().next().unwrap();
            (!same(&before.art[&c], &after.art[&c], shifts.get(&panel.group)))
                .then_some(&panel.group)
        })
        .collect();
    if !changed.is_empty() {
        return Err(format!(
            "refit would change contours in {changed:?}. Keep these groups fixed with [null,null] or adjust the artwork"
        ));
    }
    let samples = options
        .samples
        .map(label::sample_texts)
        .transpose()?
        .unwrap_or_default();
    let mut report = json!({"family":p.family,"status":"bearings","complete":true,"groups":rows,
        "fixed":held,"adjusted":shifts.len(),"target":options.target,"original_sha256":digest(&before.font),
        "sheet_sha256":digest(sheet.as_bytes()),"candidate_sha256":digest(&after.font)});
    let png = print::render(
        &after,
        &[],
        &samples,
        sizes(options.sizes),
        None,
        Some(&before.font),
        &mut report,
    )?;
    source.confirm(dir, &p)?;
    Ok(Fit {
        report,
        sheet,
        png,
        patch: after.patch.unwrap(),
    })
}
