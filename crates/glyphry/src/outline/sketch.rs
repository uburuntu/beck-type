//! A private PNG in one pass over a sheet. Only a checked, complete
//! proposal may leave this module as an edit. Scratch fonts stay in memory.
use super::{
    Drawing, Source, compile_drawings, composition, geometry,
    prepare::{self, PageCache, TrialPanel},
    proof::Snapshot,
    sheet,
    source::Design,
    spacing, svg,
};
use crate::{Project, digest, document::Unique, label, project};
use serde_json::{Value, json};
use std::{collections::BTreeMap, path::Path};

pub mod bearings;
mod desk;
mod detail;
pub use detail::detail;
mod joins;
mod print;
mod related;
pub mod sweep;

/// Recognize a previous private sketch for explicit refresh. This tag
/// identifies disposable images, not their authenticity or source.
pub fn is_sketch(data: &[u8]) -> bool {
    let tag = b"tEXtSoftware\0Glyphry sketch";
    data.starts_with(b"\x89PNG\r\n\x1a\n") && data.get(37..37 + tag.len()) == Some(tag)
}
type Check<T> = Result<T, String>;
type Art = BTreeMap<char, Drawing>;

/// The same artwork, cutout, fixed advances and absolute kerning edits
/// as [sheet::propose]. A hidden part only affects the comparison row.
#[derive(Default)]
pub struct Options<'a> {
    /// Withhold a patch when visual findings need a decision or review ran out of budget.
    pub guard_outlines: bool,
    /// Include an offline view of all diagnostic evidence alongside the PNG.
    pub interactive: bool,
    pub previous: Option<&'a [u8]>,
    pub cutout: Option<&'a str>,
    pub tabular: Option<&'a str>,
    pub kerning: Option<&'a [u8]>,
    pub samples: Option<&'a [u8]>,
    pub sizes: &'a [u16],
    pub hide: &'a [&'a str],
}

/// A report may contain multiple independent issues. Sample text stays in
/// the proof files. Coverage issues do not change the requested repertoire.
pub struct Sketch {
    pub report: Value,
    pub png: Vec<u8>,
    pub html: Option<String>,
    pub patch: Option<Vec<u8>>,
}

struct Proof {
    audit: joins::Audit,
    font: Vec<u8>,
    art: Art,
    pairs: BTreeMap<String, spacing::Change>,
    patch: Option<Vec<u8>>,
}

// Spacing edits preserve glyph IDs and outlines. Shape each version
// independently to show the actual change to each word.
pub(super) fn compare(
    before: &[u8],
    after: Option<&[u8]>,
    art: &Art,
    texts: &[String],
    sizes: &[u16],
    report: &mut Value,
) -> Check<Vec<u8>> {
    let proof = Proof {
        audit: Default::default(),
        font: after.unwrap_or(before).to_owned(),
        art: art.clone(),
        pairs: BTreeMap::new(),
        patch: None,
    };
    report["status"] = json!(if after.is_some() {
        "spacing"
    } else {
        "unchanged"
    });
    report["complete"] = json!(true);
    print::render(
        &proof,
        &[],
        texts,
        sizes,
        None,
        after.map(|_| before),
        report,
    )
}

fn issues(panels: &[TrialPanel], design: &Design) -> Vec<Value> {
    let mut problems = vec![];
    for panel in panels {
        if let Err(message) = &panel.page {
            let mut issue = json!({"stage":panel.stage,"group":panel.group,"line":panel.line,
                "parts":panel.parts,"advance":panel.width,"message":message});
            if let (Some(b), Some(width)) = (panel.bounds, panel.width) {
                issue["bounds"] = json!([b.x0, b.y0, b.x1, b.y1]);
                issue["excess"] = json!(
                    geometry::excess(design.page, width, b)
                        .into_iter()
                        .collect::<BTreeMap<_, _>>()
                );
            }
            problems.push(issue);
        }
    }
    problems
}

fn code(c: char) -> String {
    format!("U+{:04X}", c as u32)
}

// Keep valid controls in a scratch proof even when a different requested
// adjustment is invalid. Strict project validation still gates the patch.
fn scratch_pairs(
    source: &Source,
    art: &Art,
    fixed: &str,
    input: Option<&[u8]>,
    problems: &mut Vec<Value>,
) -> Check<BTreeMap<String, spacing::Change>> {
    let mut changes = BTreeMap::new();
    let Some(data) = input else {
        return Ok(changes);
    };
    let patch = spacing::capture(source, data)?;
    for (pair, change) in patch.edits {
        let mut chars = pair.chars();
        let reason = match (chars.next(), chars.next(), chars.next()) {
            (Some(a), Some(b), None) if !a.is_whitespace() && !b.is_whitespace() => {
                if !art.contains_key(&a) || !art.contains_key(&b) {
                    Some("both drawings must be present")
                } else if change.before == change.after {
                    Some("omit unchanged pairs")
                } else if fixed.contains(a) || fixed.contains(b) {
                    Some("keep fixed-width figures out of kerning pairs")
                } else if let Some(value) = change.after
                    && (value == 0
                        || !(-1000..=1000).contains(&value)
                        || i32::from(art[&a].width) + i32::from(value) <= 0)
                {
                    Some("choose a nonzero adjustment within one em that leaves a positive advance")
                } else {
                    None
                }
            }
            _ => Some("use two mapped characters without spaces"),
        };
        if let Some(reason) = reason {
            problems.push(json!({"stage":"pair","pair":pair,"codes":pair.chars().map(code).collect::<Vec<_>>(),"message":reason}));
        } else {
            changes.insert(pair, change);
        }
    }
    Ok(changes)
}

fn scratch(
    source: &Source,
    project: &Project,
    panels: &[TrialPanel],
    options: &Options<'_>,
    problems: &mut Vec<Value>,
    cache: &mut PageCache,
) -> Check<Proof> {
    // Work only from the successful panels. In particular, never disguise a
    // failed redraw by silently substituting its last accepted shape.
    let mut design = Design::load(&source.manifest, project)?;
    let mut art = design.blanks();
    let old = match &design.sheet {
        Some(master) => cache.sheet(
            design.page,
            &source.files[sheet::FILE],
            master.cutout.as_deref(),
        )?,
        None => BTreeMap::new(),
    };
    let local: std::collections::BTreeSet<_> = design
        .drawings
        .0
        .iter()
        .filter(|(group, file)| {
            old.get(*group)
                .is_none_or(|p| p.page.svg != source.files[*file])
        })
        .flat_map(|(group, _)| group.chars())
        .collect();
    for panel in panels {
        if let Ok(page) = &panel.page {
            let group = &panel.group;
            let reviewed = if group.chars().any(|c| local.contains(&c)) {
                match (old.get(group), design.drawings.0.get(group)) {
                    (Some(before), Some(file)) => sheet::merge_page(&design.page, group, file, &before.page.svg, &source.files[file], &page.svg),
                    (_, Some(file)) if source.files[file] == page.svg => Ok(page.svg.clone()),
                    _ => Err("reconcile this panel with the accepted independent drawings before previewing it".into()),
                }
            } else {
                Ok(page.svg.clone())
            };
            let drawing = match reviewed.and_then(|svg| svg::parse(&design.page, &svg)) {
                Ok(drawing) => drawing,
                Err(message) => {
                    problems.push(json!({"stage":"local","group":group,"message":message}));
                    continue;
                }
            };
            for c in panel.group.chars() {
                art.insert(c, drawing.clone());
            }
        }
    }
    let fixed = format!("{}{}", project.tabular, options.tabular.unwrap_or_default());
    let pairs = scratch_pairs(source, &art, &fixed, options.kerning, problems)?;
    let mut adjusted = design.kern.take().map(|k| k.0).unwrap_or_default();
    let saved_pairs = adjusted.len();
    adjusted.retain(|pair, delta| {
        pair.chars().all(|c| art.contains_key(&c))
            && i32::from(art[&pair.chars().next().unwrap()].width) + i32::from(*delta) > 0
    });
    if saved_pairs > adjusted.len() {
        problems.push(json!({"stage":"pair","message":format!("{} accepted pair adjustments are unavailable on this incomplete sheet", saved_pairs - adjusted.len())}));
    }
    for (pair, change) in &pairs {
        if let Some(value) = change.after {
            adjusted.insert(pair.clone(), value);
        } else {
            adjusted.remove(pair);
        }
    }
    design.kern = Some(Unique(adjusted));
    // A failed drawing can also be the host of a mark. Incomplete
    // pictures remain useful without trying to attach to omitted ink.
    if !design.attachments.is_empty() || !design.compositions.is_empty() {
        design.compositions.clear();
        design.attachments.clear();
        problems.push(json!({"stage":"attachment","message":"mark positions and compositions are unavailable on this incomplete sheet"}));
    }
    if design.repeats.take().is_some_and(|r| !r.0.is_empty()) {
        problems.push(json!({"stage":"repeat","message":"contextual alternates are unavailable on this incomplete sheet"}));
    }
    let mut disposable = project.clone();
    disposable.required = art.keys().collect();
    disposable.tabular.clear();
    let font = compile_drawings(&disposable, &design, &art)?;
    Ok(Proof {
        audit: Default::default(),
        font,
        art,
        pairs,
        patch: None,
    })
}

fn candidate(dir: &Path, svg: &str, options: &Options<'_>, cache: &mut PageCache) -> Check<Proof> {
    let (items, plan) = sheet::propose_cached(
        dir,
        svg,
        options.previous,
        options.cutout,
        options.tabular,
        options.kerning,
        cache,
    )?;
    let art = plan.source.drawings()?;
    let font = compile_drawings(&plan.project, &plan.source.design, &art)?;
    Ok(Proof {
        audit: Default::default(),
        font,
        art,
        pairs: plan.pairs,
        patch: Some(serde_json::to_vec(&items).unwrap()),
    })
}

/// Inspect a generated or revised sheet. Malformed XML and ambiguous
/// ownership fail the whole inspection. Local failures still produce a
/// marked, un-installable proof. This call never writes to the project.
pub fn sketch(dir: &Path, svg: &str, options: Options<'_>) -> Check<Sketch> {
    render_sheet(dir, svg, options, false)
}

/// Include the in-memory font in a private browser specimen of a new sheet.
pub fn sketch_font(dir: &Path, svg: &str, options: Options<'_>) -> Check<Sketch> {
    render_sheet(dir, svg, options, true)
}

fn render_sheet(dir: &Path, svg: &str, options: Options<'_>, try_font: bool) -> Check<Sketch> {
    let project = project(dir)?;
    let source = Source::load(dir, &project)?;
    let design = &source.design;
    let cutout = options
        .cutout
        .map(prepare::color)
        .transpose()?
        .or_else(|| design.sheet.as_ref().and_then(|s| s.cutout.clone()));
    let samples = options
        .samples
        .map(label::sample_texts)
        .transpose()?
        .unwrap_or_default();
    let sizes = sizes(options.sizes);
    sheet::preflight(&source, svg, options.previous)?;
    let mut cache = PageCache::default();
    let panels = cache.trial(design.page, svg, cutout.as_deref())?;
    let mut problems = issues(&panels, design);
    let mut proof = if problems.is_empty() {
        match candidate(dir, svg, &options, &mut cache) {
            Ok(proof) => proof,
            Err(message) => {
                problems.push(json!({"stage":"proposal","message":message}));
                scratch(
                    &source,
                    &project,
                    &panels,
                    &options,
                    &mut problems,
                    &mut cache,
                )?
            }
        }
    } else {
        scratch(
            &source,
            &project,
            &panels,
            &options,
            &mut problems,
            &mut cache,
        )?
    };
    let omitted: Vec<_> = panels
        .iter()
        .filter(|p| p.group.chars().any(|c| !proof.art.contains_key(&c)))
        .map(|p| &p.group)
        .collect();
    proof.audit = joins::inspect(
        dir,
        &proof.art,
        &panels,
        design.page,
        design.cap_height,
        options.guard_outlines,
    )?;
    let mut verified_pairs = proof.pairs.len();
    for issue in spacing::pair_failures(&proof.font, &proof.pairs)? {
        verified_pairs -= 1;
        problems.push(json!({"stage":"shape","pair":issue.pair,"codes":issue.pair.chars().map(code).collect::<Vec<_>>(),
            "runs":issue.runs,"glyphs":issue.glyphs,"message":issue.message()}));
        proof.patch = None;
    }
    let forms = composition::proof_forms(
        &proof.font,
        proof.art.keys().copied(),
        if proof.patch.is_some() {
            &design.attachments
        } else {
            &[]
        },
    )?;
    let sample_report =
        sheet::samples::check(&proof.font, proof.art.keys().copied(), &forms, &samples)?;
    let plain = if options.hide.is_empty() {
        None
    } else {
        Some(undecorated(
            svg,
            &options,
            &panels,
            design,
            cutout.as_deref(),
            &proof.art,
            &mut cache,
        )?)
    };
    let mut report = json!({
        "family":project.family, "source_sha256":source.fingerprint, "sheet_sha256":digest(svg.as_bytes()),
        "status":if proof.patch.is_some() {"candidate"} else {"incomplete"}, "complete":proof.patch.is_some(),"candidate_sha256":proof.patch.as_ref().map(|_|digest(&proof.font)),
        "panels":panels.len(),"usable":panels.len()-omitted.len(),"omitted":omitted,
        "verified_pairs":verified_pairs,"issues":problems,"samples":sample_report,
        "settings":{"cutout":cutout,"cutout_source":if options.cutout.is_some() {"argument"} else if design.sheet.is_some() {"project"} else {"default"},
            "page":[design.page.top,i32::from(design.page.top)+i32::from(design.page.height)],"baseline":design.page.baseline,
            "cap_height":design.cap_height,"space":design.space,"sizes":sizes,"hide":options.hide}
    });
    if try_font {
        report["trial_sha256"] = json!(digest(&proof.font));
        let absent: Vec<String> = source
            .design
            .drawings
            .0
            .keys()
            .filter_map(|group| {
                let chars: String = group
                    .chars()
                    .filter(|&c| {
                        !proof.art.contains_key(&c) && !omitted.iter().any(|g| g.contains(c))
                    })
                    .collect();
                (!chars.is_empty()).then_some(chars)
            })
            .collect();
        if !absent.is_empty() {
            report["omitted"]
                .as_array_mut()
                .unwrap()
                .extend(absent.into_iter().map(Value::String));
        }
    }
    let png = print::render(
        &proof,
        &panels,
        &samples,
        sizes,
        plain.as_ref(),
        None,
        &mut report,
    )?;
    source.confirm(dir, &project)?;
    let html = if try_font {
        let notice = super::proof::notice(dir, &project)?;
        Some(desk::specimen(
            &proof,
            &report,
            &panels,
            &samples,
            forms,
            &notice,
            &design.page,
        ))
    } else {
        options
            .interactive
            .then(|| desk::page(&proof, &report, &png))
    };
    Ok(Sketch {
        html,
        report,
        png,
        patch: if proof.audit.blocked {
            None
        } else {
            proof.patch
        },
    })
}

fn sizes(requested: &[u16]) -> &[u16] {
    if requested.is_empty() {
        &[24, 64]
    } else {
        requested
    }
}

/// Use the same rendering for an accepted project or an existing conditional
/// proposal. This route includes loose pages, local exceptions and pair edits.
pub fn review(dir: &Path, patch: Option<&[u8]>, options: Options<'_>) -> Check<Sketch> {
    render_review(dir, patch, options, false)
}

/// Include the accepted or proposed font in a private browser specimen.
pub fn review_font(dir: &Path, patch: Option<&[u8]>, options: Options<'_>) -> Check<Sketch> {
    render_review(dir, patch, options, true)
}

fn render_review(
    dir: &Path,
    patch: Option<&[u8]>,
    options: Options<'_>,
    try_font: bool,
) -> Check<Sketch> {
    if options.previous.is_some()
        || options.kerning.is_some()
        || options.tabular.is_some()
        || options.cutout.is_some()
    {
        return Err("use sheet options only with a new SVG".into());
    }
    let mut cache = PageCache::default();
    let snapshot = Snapshot::load(dir, patch, &mut cache)?;
    let samples = options
        .samples
        .map(label::sample_texts)
        .transpose()?
        .unwrap_or_default();
    let sizes = sizes(options.sizes);
    let design = &snapshot.source.design;
    let forms = composition::proof_forms(
        &snapshot.font,
        snapshot.glyphs.keys().copied(),
        &design.attachments,
    )?;
    let sample_report = sheet::samples::check(
        &snapshot.font,
        snapshot.glyphs.keys().copied(),
        &forms,
        &samples,
    )?;
    let cutout = design.sheet.as_ref().and_then(|s| s.cutout.as_deref());
    let panels = if design.sheet.is_some() {
        cache.trial(design.page, &snapshot.source.files[sheet::FILE], cutout)?
    } else {
        vec![]
    };
    let plain = if options.hide.is_empty() {
        None
    } else {
        let svg = snapshot
            .source
            .files
            .get(sheet::FILE)
            .ok_or("hiding a part requires a sheet")?;
        Some(undecorated(
            svg,
            &options,
            &panels,
            design,
            cutout,
            &snapshot.glyphs,
            &mut cache,
        )?)
    };
    let mut report = json!({
        "family":snapshot.family(),"status":if patch.is_some() {"preview"} else {"accepted"},
        "complete":true,"sha256":digest(&snapshot.font),"samples":sample_report,
        "settings":{"sizes":sizes,"hide":options.hide,"cutout":cutout},
        "groups":sheet::groups(&snapshot,&mut cache)?
    });
    snapshot.confirm(dir)?;
    let proof = Proof {
        audit: joins::inspect(
            dir,
            &snapshot.glyphs,
            &panels,
            design.page,
            design.cap_height,
            options.guard_outlines,
        )?,
        font: snapshot.font,
        art: snapshot.glyphs,
        pairs: BTreeMap::new(),
        patch: None,
    };
    if try_font {
        report["trial_sha256"] = report["sha256"].clone();
    }
    let png = print::render(
        &proof,
        &panels,
        &samples,
        sizes,
        plain.as_ref(),
        None,
        &mut report,
    )?;
    let html = if try_font {
        Some(desk::specimen(
            &proof,
            &report,
            &panels,
            &samples,
            forms,
            &snapshot.notice,
            &design.page,
        ))
    } else {
        options
            .interactive
            .then(|| desk::page(&proof, &report, &png))
    };
    Ok(Sketch {
        html,
        report,
        png,
        patch: None,
    })
}

// Remove selected local instances only in an in-memory copy. The actual
// shaped run supplies glyph origins for both versions. A local exception
// that no longer matches the master does not participate in the comparison.
fn undecorated(
    svg: &str,
    options: &Options<'_>,
    panels: &[TrialPanel],
    design: &Design,
    cutout: Option<&str>,
    art: &Art,
    cache: &mut PageCache,
) -> Check<Art> {
    for id in options.hide {
        if !panels.iter().any(|p| p.parts.iter().any(|part| part == id)) {
            return Err(format!("no used SVG part #{id} on the sheet"));
        }
    }
    let doc = roxmltree::Document::parse(svg).map_err(|_| "invalid SVG")?;
    let mut copy = svg.to_owned();
    let uses: Vec<_> = doc
        .descendants()
        .filter(|n| n.tag_name().name() == "use")
        .filter(|n| {
            n.attributes().any(|a| {
                a.name() == "href"
                    && a.value()
                        .strip_prefix('#')
                        .is_some_and(|id| options.hide.contains(&id))
            })
        })
        .map(|n| n.range())
        .collect();
    // An invalid panel might contain nested uses. Do not splice overlapping
    // byte ranges even when another panel is perfectly valid.
    if uses.windows(2).any(|w| w[0].end > w[1].start) {
        return Err("use empty SVG instances for a part comparison".into());
    }
    for range in uses.into_iter().rev() {
        copy.replace_range(range, "");
    }
    let mut plain = Art::new();
    let stripped = cache.trial(design.page, &copy, cutout)?;
    for (panel, other) in panels.iter().zip(stripped) {
        let Ok(page) = &panel.page else { continue };
        if !panel
            .parts
            .iter()
            .any(|part| options.hide.contains(&part.as_str()))
        {
            continue;
        }
        let original = svg::parse(&design.page, &page.svg)?;
        // A shared dot can be both an accent and the entire period.
        // Hiding that instance leaves a blank *comparison* at the same
        // advance. Never permit this placeholder into a font or proposal.
        let drawing = match other.page {
            Ok(clean) => svg::parse(&design.page, &clean.svg)?,
            Err(e) if e == "empty drawing" => Drawing {
                width: original.width,
                ..Default::default()
            },
            Err(e) => return Err(format!("cannot hide parts in {:?}: {e}", panel.group)),
        };
        for c in panel.group.chars() {
            if art
                .get(&c)
                .is_some_and(|d| d.paths == original.paths && d.width == original.width)
            {
                plain.insert(c, drawing.clone());
            }
        }
    }
    Ok(plain)
}
