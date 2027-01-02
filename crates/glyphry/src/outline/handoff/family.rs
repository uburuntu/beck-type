//! One editable pair plus a reproducibility check on every interpolated
//! export. Keep both captures private until the whole family verifies.
use super::{Archive, Check, FAMILY, LIMIT, Package, capture, files, prepare, proof, restore};
use crate::{
    label,
    outline::{composition, source::Design, weights},
    parse, read, start_project, write,
};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{collections::BTreeMap, path::Path};

#[derive(Clone, Copy, Serialize, Deserialize)]
pub enum Axis {
    #[serde(rename = "wght")]
    Weight,
    #[serde(rename = "opsz")]
    OpticalSize,
}

impl Axis {
    fn names(self) -> [&'static str; 2] {
        match self {
            Self::Weight => ["Regular", "Bold"],
            Self::OpticalSize => ["Text", "Display"],
        }
    }
    fn build(
        self,
        a: &Path,
        b: &Path,
        target: &Path,
        tnum: bool,
        strategy: weights::Strategy,
    ) -> Check<Value> {
        let range = match self {
            Self::Weight => weights::WEIGHT,
            Self::OpticalSize => weights::OPTICAL,
        };
        weights::interpolate(a, b, target, None, tnum, range, strategy)
    }
}

// The two entries must be single outlines. Nested family packages
// and caller-controlled output paths are intentionally impossible.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Pair {
    format: String,
    axis: Axis,
    tnum: bool,
    // Older kits used command order even if the corners corresponded
    // poorly. Always reproduce their saved fonts and original JSON.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    match_positions: bool,
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    shared_kerning: bool,
    masters: [Archive; 2],
    #[serde(deserialize_with = "files")]
    sha256: BTreeMap<String, String>,
}

fn archive(pair: &Pair) -> Check<String> {
    let contents = serde_json::to_string(pair).unwrap();
    if contents.len() > LIMIT {
        return Err("the two master sources exceed 16 MiB".into());
    }
    Ok(contents)
}

// Only promise a spelling when its actual shaped positions agree with
// the canonical drawing or declared mark chain throughout the proof.
fn spellings(dir: &Path, build: &Value, chars: &str, outline: &str) -> Check<composition::Forms> {
    let design: Design = parse(outline.as_bytes(), "master outline")?;
    let axis = build["axis"].as_str().ok_or("missing axis")?;
    let range = if axis == "wght" {
        weights::WEIGHT
    } else {
        weights::OPTICAL
    };
    let font = read(dir, "Variable.ttf")?;
    let mut common = composition::proof_forms(&font, chars.chars(), &design.attachments)?;
    let mut include = |bytes: &[u8], options: label::Options<'_>| -> Check<()> {
        if !common.is_empty() {
            let found =
                composition::proof_forms_at(bytes, chars.chars(), &design.attachments, options)?;
            common.retain(|raw, c| found.get(raw) == Some(c));
        }
        Ok(())
    };
    for coordinate in range.test.into_iter().skip(1) {
        include(
            &font,
            label::Options {
                axes: vec![(axis, coordinate.into())],
                ..Default::default()
            },
        )?;
    }
    for (_, style) in range.cuts {
        include(
            &read(dir, &format!("{style}.ttf"))?,
            label::Options::default(),
        )?;
    }
    Ok(common)
}

fn data(
    dir: &Path,
    source: &str,
    outline: &str,
    build: &Value,
    masters: &[Value; 2],
) -> Check<Value> {
    let mut fonts = BTreeMap::new();
    // Use only names reported by a fresh build.
    for file in build["sha256"].as_object().unwrap().keys() {
        fonts.insert(file, STANDARD.encode(read(dir, file)?));
    }
    let notice = String::from_utf8(read(dir, build["notice"].as_str().unwrap())?)
        .map_err(|_| "expected a UTF-8 notice")?;
    let variable = read(dir, "Variable.ttf")?;
    let face = ttf_parser::Face::parse(&variable, 0).map_err(|_| "invalid variable output")?;
    let chars = crate::web::codes(&face)?
        .into_iter()
        .filter_map(char::from_u32)
        .collect::<String>();
    let forms = spellings(dir, build, &chars, outline)?;
    Ok(
        json!({"forms":forms,"family":build["family"],"axis":build["axis"],"tnum":build["tnum"],
        "static":build["static"],"coverage":chars,"fonts":fonts,"archive":source,"notice":notice,
        "independent":[masters[0]["independent"],masters[1]["independent"]],
        "with_lint":masters[0].get("lint").is_some()}),
    )
}

fn report(build: &Value, masters: [Value; 2]) -> Value {
    json!({"format":FAMILY,"family":build["family"],"axis":build["axis"],
        "masters":masters,"sha256":build["sha256"],"tnum":build["tnum"],
        "notice":build["notice"],"draft":build["draft"]})
}

/// Pack a complete private weight or optical-size family. With
/// with_lint, both projects must have a validated review policy.
pub fn pack_family(
    start: &Path,
    end: &Path,
    axis: Axis,
    tnum: bool,
    with_lint: bool,
) -> Check<Package> {
    let [first, last] = axis.names();
    let take = |dir: &Path, name: &str| {
        let c = capture(
            dir,
            &mut prepare::PageCache::default(),
            with_lint.then_some("lint.json"),
        )
        .map_err(|e| format!("{name}: {e}"))?;
        let a: Archive = parse(
            c.data["archive"].as_str().unwrap().as_bytes(),
            "master source",
        )?;
        Ok::<_, String>((a, c.report))
    };
    let (a, x) = take(start, first)?;
    let (b, y) = take(end, last)?;
    let tmp = tempfile::tempdir().map_err(|_| "cannot stage family preview")?;
    let cuts = tmp.path().join("Cuts");
    let build = axis.build(start, end, &cuts, tnum, weights::CURRENT)?;
    for (name, item) in [(first, &a), (last, &b)] {
        let key = format!("{}_sha256", name.to_lowercase());
        if build[key] != item.source_sha256 {
            return Err(format!("conflict: {name} changed while packing the family"));
        }
    }
    let pair = Pair {
        format: FAMILY.into(),
        axis,
        tnum,
        match_positions: build["alignment"].as_array().is_some_and(|items| {
            items.iter().any(|row| {
                matches!(
                    row["reason"].as_str(),
                    Some("point_travel" | "isolated_contour")
                )
            })
        }),
        shared_kerning: build.get("kerning_classes").is_some(),
        masters: [a, b],
        sha256: serde_json::from_value(build["sha256"].clone()).unwrap(),
    };
    let json = archive(&pair)?;
    let masters = [x, y];
    let payload = data(&cuts, &json, &pair.masters[0].outline, &build, &masters)?;
    let html = proof::html(include_str!("family.html"), &payload);
    if html.len() > 4 * LIMIT {
        return Err("the master handoff exceeds 64 MiB".into());
    }
    Ok(Package {
        report: report(&build, masters),
        html,
        json,
    })
}

pub(super) fn restore(
    pair: Pair,
    embedded: Option<Value>,
    dest: &Path,
    activate: bool,
) -> Check<Value> {
    let source = archive(&pair)?;
    let axis = pair.axis;
    let [first, last] = axis.names();
    let [a, b] = pair.masters;
    let first_outline = a.outline.clone();
    if a.lint.is_some() != b.lint.is_some() {
        return Err("expected review policies on both masters or neither".into());
    }
    let project: crate::Project = parse(a.project.as_bytes(), "project.json")?;
    let mut result = Value::Null;
    start_project(dest, &project.family, |stage| {
        let start = stage.join(first);
        let end = stage.join(last);
        let masters = [
            restore::single(a, None, &start, activate).map_err(|e| format!("{first}: {e}"))?,
            restore::single(b, None, &end, activate).map_err(|e| format!("{last}: {e}"))?,
        ];
        let cuts = stage.join("Cuts");
        let build = axis.build(
            &start,
            &end,
            &cuts,
            pair.tnum,
            weights::Strategy {
                // Still let a recipient recover the original drawings from
                // an older archive. All new exports and packs check motion.
                recovering: true,
                geometric: pair.match_positions,
                shared_kerning: pair.shared_kerning,
            },
        )?;
        if build["sha256"] != json!(pair.sha256) {
            return Err(
                "the rebuilt family differs from the handoff. Check the original compiler versions"
                    .into(),
            );
        }
        if let Some(mut embedded) = embedded {
            let current = data(&cuts, &source, &first_outline, &build, &masters)?;
            // Older family pages had direct coverage only. Require all
            // previously advertised spellings to agree with the new build.
            if embedded.get("forms").is_some_and(|old| {
                old.as_object().is_none_or(|before| {
                    before
                        .iter()
                        .any(|(raw, c)| current["forms"].get(raw) != Some(c))
                })
            }) {
                return Err("embedded family spellings differ from the rebuilt handoff".into());
            }
            embedded["forms"] = current["forms"].clone();
            if embedded != current {
                return Err("embedded family proof differs from the rebuilt handoff".into());
            }
        }
        let command = match axis {
            Axis::Weight => "weights",
            Axis::OpticalSize => "sizes",
        };
        let tnum = if pair.tnum { " --tnum" } else { "" };
        let warning = if build.get("interpolation_warning").is_some() {
            "**Review the recovered drawings before use.** The saved cuts reproduce, but their interpolation failed a newer check. See Cuts/report.json.\n\n"
        } else {
            ""
        };
        let guide = format!(
            "# {}\n\n{warning}Keep the notices with both masters and exports. Edit the drawings in `{first}` and `{last}`. Each directory has its own README and standalone font. Check both revised masters together before export.\n\n```sh\nglyphry masters {first} {last} --proof Review.html\nglyphry {command} {first} {last} Revised{tnum}\nglyphry pack {first} --{command} {last}{tnum} Revised.html\n```\n\nInspect the original axis in `Cuts/{command}.html`. The Designspace under `Cuts/Sources` is a separate fork. Changes made there do not update the Glyphry projects. Review decisions stay private unless you explicitly pack both policies with `--with-lint`.\n",
            project.family
        );
        write(stage, "README.md", guide.as_bytes())?;
        result = report(&build, masters);
        if let Some(message) = build.get("interpolation_warning") {
            result["interpolation_warning"] = message.clone();
        }
        Ok("Read README.md to revise both masters")
    })?;
    Ok(result)
}
