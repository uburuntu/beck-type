//! A private visual review of every finding in a sketch. The HTML
//! contains the proof image and numeric contour paths, never the original
//! SVG or the reasons in a local policy.
use super::{Proof, Value, json};
use crate::outline::proof::html;
use crate::outline::{Page, composition::Forms, prepare::TrialPanel, sheet, svg};
use base64::{Engine, engine::general_purpose::STANDARD};
use kurbo::{BezPath, Rect, Shape};
use std::collections::{BTreeMap, BTreeSet};

fn area(r: Rect) -> [f64; 4] {
    [r.x0, -r.y1, r.width(), r.height()]
}

pub(super) fn page(proof: &Proof, report: &Value, png: &[u8]) -> String {
    let mut codes = BTreeSet::new();
    let mut marks = vec![];
    for f in &proof.audit.findings {
        codes.extend(f.group.chars().take(1));
        codes.extend(f.peers.iter().copied());
        marks.push(
            json!({"region":area(f.bounds),"overlay":f.overlay.as_ref().map(BezPath::to_svg)}),
        );
    }
    for row in &proof.audit.bars {
        codes.extend(row.bars.iter().map(|b| b.character));
    }
    let mut art = BTreeMap::new();
    for c in codes {
        if let Some(d) = proof.art.get(&c)
            && let Some(bounds) = d
                .paths
                .iter()
                .map(Shape::bounding_box)
                .reduce(|a, b| a.union(b))
        {
            art.insert(c,json!({"box":area(bounds),"d":d.paths.iter().map(BezPath::to_svg).collect::<String>()}));
        }
    }
    html(
        include_str!("desk.html"),
        &json!({
            "family":report["family"],"status":report["status"], "issues":report["issues"],
            "complete":report["complete"], "samples":report["samples"],
            "lint":report["lint"], "policy":proof.audit.lint.policy_sha256,
            "marks":marks, "art":art,"outline_review":report["outline_review"],
            "lower_bars":report["lower_bars"], "png":STANDARD.encode(png)
        }),
    )
}

fn visible_groups(proof: &Proof, panels: &[TrialPanel], page: &Page) -> Vec<Value> {
    let mut covered = BTreeSet::new();
    let mut groups = vec![];
    for panel in panels {
        let Ok(prepared) = &panel.page else { continue };
        let prepared = svg::parse(page, &prepared.svg).ok();
        let mut chars: Vec<_> = panel
            .group
            .chars()
            .filter(|c| proof.art.contains_key(c))
            .collect();
        while let Some(&first) = chars.first() {
            let art = &proof.art[&first];
            let mut mappings = String::new();
            chars.retain(|c| {
                let d = &proof.art[c];
                if d.width == art.width && d.contours == art.contours {
                    covered.insert(*c);
                    mappings.push(*c);
                    false
                } else {
                    true
                }
            });
            let shared = prepared
                .as_ref()
                .is_some_and(|p| p.contours == art.contours);
            let change = if shared && panel.width == Some(art.width) {
                "kept"
            } else {
                "independent"
            };
            let parts = if shared { panel.parts.as_slice() } else { &[] };
            groups.push(json!({"group":mappings,"change":change,"parts":parts,
                "advance":art.width,"left":art.left}));
        }
    }
    for (c, d) in &proof.art {
        if !covered.contains(c) && !d.paths.is_empty() {
            groups.push(json!({"group":c,"change":"independent","parts":[],
                "advance":d.width,"left":d.left}));
        }
    }
    groups
}

pub(super) fn specimen(
    proof: &Proof,
    report: &Value,
    panels: &[TrialPanel],
    samples: &[String],
    mut forms: Forms,
    notice: &str,
    page: &Page,
) -> String {
    // A browser may substitute a face for a spelling with a missing direct
    // mapping, even though it passed native shaping with this exact font.
    forms.retain(|raw, _| raw.chars().all(|c| proof.art.contains_key(&c)));
    let groups = report
        .get("groups")
        .cloned()
        .unwrap_or_else(|| json!(visible_groups(proof, panels, page)));
    sheet::browser(&json!({
        "family":report["family"], "font":STANDARD.encode(&proof.font),
        "original":null, "forms":forms, "coverage":proof.art.keys().collect::<String>(),
        "groups":groups, "notice":notice.trim(), "samples":samples,
        "trial":{"complete":report["complete"], "sha256":report["trial_sha256"],
            "omitted":report["omitted"].as_array().map(Vec::as_slice).unwrap_or_default(),
            "issues":report["issues"].as_array().map(Vec::as_slice).unwrap_or_default(),
            "samples":report["samples"]},
    }))
}
