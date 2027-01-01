//! Compare a series of numeric SVG edits to one accepted sheet. Reuse
//! unchanged expanded pages and keep every valid option independently
//! applicable. One collapsed contour should not discard the other proofs.
use super::{
    Check, PageCache, Path, Snapshot, Value, candidate, detail, digest, issues, json, label,
    print::{INK, MARGIN, MAX_HEIGHT, NOTE, PAPER, Paper, RED, RULE, WIDTH, color},
    sheet,
};
use crate::{start_project, write};
use std::{
    collections::{BTreeMap, BTreeSet},
    ops::Range,
};
use tiny_skia::Pixmap;
use ttf_parser::{Face, GlyphId};

pub enum Target<'a> {
    Part(&'a str),
    Group(&'a str),
}
pub struct Options<'a> {
    pub target: Target<'a>,
    pub attribute: &'a str,
    pub values: &'a [i32],
    pub samples: &'a [u8],
    pub sizes: &'a [u16],
    /// Optional artist-edited starting point and exact original for --from.
    pub template: Option<(&'a str, &'a [u8])>,
}

fn locate(svg: &str, target: &Target<'_>, field: &str) -> Check<Range<usize>> {
    if !matches!(
        field,
        "stroke-width"
            | "r"
            | "rx"
            | "ry"
            | "x"
            | "y"
            | "x1"
            | "x2"
            | "y1"
            | "y2"
            | "width"
            | "height"
            | "cx"
            | "cy"
    ) {
        return Err("choose a numeric drawing attribute such as stroke-width, r, x or y".into());
    }
    let doc = roxmltree::Document::parse(svg).map_err(|_| "expected an SVG sheet")?;
    let mut nodes = doc.descendants().filter(|node| {
        node.is_element()
            && match target {
                Target::Part(id) => node.attribute("id") == Some(id),
                Target::Group(group) => {
                    node.attribute("data-chars")
                        .or_else(|| node.attribute("data-char"))
                        == Some(group)
                }
            }
    });
    let node = nodes
        .next()
        .ok_or("no matching SVG id or exact character group")?;
    if nodes.next().is_some() {
        return Err("expected one matching SVG id or character group".into());
    }
    let mut attrs = node.descendants().filter_map(|n| n.attribute_node(field));
    let attr = attrs
        .next()
        .ok_or_else(|| format!("no explicit {field} in the selected element or its children"))?;
    if attrs.next().is_some() {
        return Err(format!(
            "multiple {field} values. Give the intended element its own id and use --part"
        ));
    }
    if !attr.value().trim().parse::<f64>().is_ok_and(f64::is_finite) {
        return Err("expected a plain numeric SVG value".into());
    }
    Ok(attr.range_value())
}

struct Page {
    title: String,
    font: Vec<u8>,
    report: Value,
}

fn compare(
    original: &Snapshot,
    proof: &super::Proof,
    sizes: &[u16],
    budget: &mut u64,
) -> Check<Value> {
    if original.glyphs.keys().ne(proof.art.keys())
        || original
            .glyphs
            .iter()
            .any(|(c, d)| d.width != proof.art[c].width)
    {
        return Err("keep mappings and advances fixed for a sweep".into());
    }
    let mut changed = String::new();
    let mut old = BTreeMap::<u16, usize>::new();
    let mut new = BTreeMap::<u16, usize>::new();
    let mut count = 0;
    let design = &original.source.design;
    let mut lost = Vec::new();
    for group in design.drawings.0.keys() {
        let c = group.chars().next().unwrap();
        let (a, b) = (&original.glyphs[&c], &proof.art[&c]);
        if group.chars().any(|x| proof.art[&x].paths != b.paths) {
            return Err("keep the existing groups together during a sweep".into());
        }
        if a.paths == b.paths {
            continue;
        }
        changed.push_str(group);
        count += 1;
        if a.paths.len() != b.paths.len() {
            lost.push(json!({"group":group,"before":a.paths.len(),"after":b.paths.len()}));
        }
        for (art, out) in [(a, &mut old), (b, &mut new)] {
            for (px, missed) in detail::misses(art, design.page.baseline, sizes, budget)? {
                *out.entry(px).or_default() += missed;
            }
        }
    }
    Ok(
        json!({"changed":changed,"groups":count,"contours_changed":lost,"missed_before":old,"missed_after":new}),
    )
}

fn render(
    family: &str,
    pages: &mut [Page],
    samples: &[String],
    sizes: &[u16],
    attribute: &str,
) -> Check<Vec<u8>> {
    let first = Face::parse(&pages[0].font, 0).map_err(|_| "invalid baseline")?;
    let ascent = f32::from(first.ascender());
    let depth = ascent - f32::from(first.descender());
    let line = |px: u16| (depth * f32::from(px) / 1000.).ceil() as u32 + 8;
    let height =
        (sizes.iter().copied().map(line).sum::<u32>() * samples.len() as u32 + 24).max(130);
    let mut y = 86;
    let total = y
        + pages
            .iter()
            .map(|p| if p.font.is_empty() { 62 } else { height })
            .sum::<u32>()
        + 24;
    if total > MAX_HEIGHT {
        return Err("use fewer samples, smaller sizes or fewer variants".into());
    }
    let mut paper = Paper(Pixmap::new(WIDTH, total).ok_or("cannot allocate comparison")?);
    paper.0.fill(color(PAPER));
    paper.block(0, 0, WIDTH, 6, INK);
    paper.legend(MARGIN, 26, family, 2, INK);
    paper.legend(WIDTH - 282, 26, "SWEEP / PRIVATE", 2, INK);
    paper.legend(MARGIN,59,&format!("{attribute}   /   MISSES BELOW HALF COVERAGE IN CHANGED GROUPS   /   PLUS MEANS CLIPPED"),1,NOTE);
    for page in pages {
        paper.block(MARGIN, y, WIDTH - 2 * MARGIN, 1, RULE);
        if page.font.is_empty() {
            paper.legend(MARGIN, y + 24, &page.title, 2, RED);
            let reason = page.report["issues"][0]["message"]
                .as_str()
                .unwrap_or("check report");
            let reason = reason.chars().take(106).collect::<String>();
            let code = page.report["issues"][0]["group"]
                .as_str()
                .and_then(|g| g.chars().next())
                .map(|c| format!(" U+{:04X}", c as u32))
                .unwrap_or_default();
            paper.legend(232, y + 27, &format!("REJECTED{code} / {reason}"), 1, RED);
            y += 62;
            continue;
        }
        paper.legend(MARGIN, y + 20, &page.title, 2, INK);
        if let Some(n) = page.report["groups"].as_u64() {
            paper.legend(MARGIN, y + 45, &format!("{n} GROUPS CHANGED"), 1, NOTE);
            for (i, &px) in sizes.iter().enumerate() {
                let v = page.report["missed_after"][px.to_string()]
                    .as_u64()
                    .unwrap_or(0);
                let old = page.report["missed_before"][px.to_string()]
                    .as_u64()
                    .unwrap_or(0);
                paper.legend(
                    MARGIN,
                    y + 60 + i as u32 * 12,
                    &format!("{px}PX   {old} TO {v}"),
                    1,
                    if v > old { RED } else { NOTE },
                );
            }
            if page.report["contours_changed"]
                .as_array()
                .is_some_and(|v| !v.is_empty())
            {
                paper.legend(
                    MARGIN,
                    y + 60 + sizes.len() as u32 * 12,
                    "CHECK CONTOUR COUNT",
                    1,
                    RED,
                );
            }
        }
        let face = Face::parse(&page.font, 0).map_err(|_| "invalid candidate")?;
        let mut cursor = y + 10;
        let mut clipped = vec![];
        for (i, text) in samples.iter().enumerate() {
            let row = label::inspect(&page.font, text, Default::default())?;
            if row.shaped_missing || !row.unrendered.is_empty() {
                return Err(format!("choose fully supported copy for sample {}", i + 1));
            }
            for &px in sizes {
                let s = f32::from(px) / 1000.;
                let base = cursor + 3 + (ascent * s).ceil() as u32;
                for (j, g) in row.glyphs.iter().enumerate() {
                    let x = 230. + g.x as f32 * s;
                    if 230. + g.ink.map_or(g.x, |b| b[2]) as f32 * s > (WIDTH - MARGIN) as f32 {
                        clipped.push(json!({"sample":i+1,"px":px,"shown":j}));
                        paper.legend(WIDTH - MARGIN - 5, cursor + 5, "+", 1, RED);
                        break;
                    }
                    paper.glyph(
                        &crate::outline::paths(&face, GlyphId(g.id)),
                        x,
                        base as f32 - g.y_offset as f32 * s,
                        s,
                        INK,
                    );
                }
                cursor += line(px);
            }
        }
        page.report["clipped"] = json!(clipped);
        y += height;
    }
    paper.png()
}

/// Write a private comparison and a conditional patch for each successful
/// edit in a fresh directory. No choice is applied automatically.
pub fn sweep(dir: &Path, dest: &Path, options: Options<'_>) -> Check<Value> {
    let values = options.values;
    if !(1..=12).contains(&values.len())
        || values.iter().any(|n| n.unsigned_abs() > 32767)
        || values.iter().collect::<BTreeSet<_>>().len() != values.len()
    {
        return Err("choose 1 to 12 distinct whole SVG values from -32767 to 32767".into());
    }
    let sizes = if options.sizes.is_empty() {
        &[24, 64][..]
    } else {
        options.sizes
    };
    if sizes.len() > 4
        || sizes.iter().any(|n| !(8..=128).contains(n))
        || sizes.iter().collect::<BTreeSet<_>>().len() != sizes.len()
    {
        return Err("choose 1 to 4 distinct sizes from 8 to 128 px".into());
    }
    let labels = label::sample_texts(options.samples)?;
    if !(1..=6).contains(&labels.len())
        || labels.iter().any(|s| {
            s.trim().is_empty() || s.chars().count() > 128 || s.chars().any(char::is_control)
        })
    {
        return Err("choose 1 to 6 nonblank samples of up to 128 characters".into());
    }
    let mut cache = PageCache::default();
    let current = Snapshot::load(dir, None, &mut cache)?;
    let original = current
        .source
        .files
        .get(sheet::FILE)
        .ok_or("start with an accepted SVG sheet")?;
    let svg = if let Some((draft, from)) = options.template {
        if from != original.as_bytes() {
            return Err("conflict: --from must match the accepted sheet".into());
        }
        draft
    } else {
        original
    };
    let span = locate(svg, &options.target, options.attribute)?;
    let mut result = Value::Null;
    let cutout = current
        .source
        .design
        .sheet
        .as_ref()
        .and_then(|s| s.cutout.as_deref());
    let opts = super::Options {
        previous: Some(original.as_bytes()),
        ..Default::default()
    };
    let mut budget = 150_000_000;
    start_project(dest, current.family(), |stage| {
        let mut pages = vec![Page {
            title: "CURRENT".into(),
            font: current.font.clone(),
            report: json!({"status":"accepted","sha256":digest(&current.font)}),
        }];
        let mut available = 0;
        for (i, &value) in values.iter().enumerate() {
            let key = format!("{:02}", i + 1);
            let title = format!("{key} / {value}");
            let mut trial = svg.to_owned();
            trial.replace_range(span.clone(), &value.to_string());
            if trial == *original {
                pages.push(Page{title,font:current.font.clone(),report:json!({"value":value,"status":"unchanged","sha256":digest(&current.font)})});
                continue;
            }
            let mut errors = match cache.trial(current.source.design.page, &trial, cutout) {
                Ok(panels) => issues(&panels, &current.source.design),
                Err(message) => vec![json!({"stage":"sheet","message":message})],
            };
            let attempt = if errors.is_empty() {
                candidate(dir, &trial, &opts, &mut cache)
                    .and_then(|proof| {
                        let report = compare(&current, &proof, sizes, &mut budget)?;
                        Ok((proof, report))
                    })
                    .map_err(|message| errors.push(json!({"stage":"candidate","message":message})))
                    .ok()
            } else {
                None
            };
            if let Some((proof, mut report)) = attempt {
                let patch = proof.patch.ok_or("missing conditional proposal")?;
                if !crate::outline::edit::items(&patch)?.iter().any(|item|matches!(item,crate::outline::Item::Sheet(s) if s.source_sha256==current.source.fingerprint)){
                    return Err("conflict: sweep sources changed during comparison".into());
                }
                let name = format!("{key}.json");
                write(stage, &name, &patch)?;
                write(stage, &format!("{key}.svg"), trial.as_bytes())?;
                report["patch"] = json!(name);
                report["value"] = json!(value);
                report["sha256"] = json!(digest(&proof.font));
                report["status"] = json!("candidate");
                pages.push(Page {
                    title,
                    font: proof.font,
                    report,
                });
                available += 1;
            } else {
                pages.push(Page {
                    title,
                    font: vec![],
                    report: json!({"value":value,"status":"rejected","issues":errors}),
                });
            }
        }
        let image = render(
            current.family(),
            &mut pages,
            &labels,
            sizes,
            options.attribute,
        )?;
        let target = match options.target {
            Target::Part(id) => json!({"part":id}),
            Target::Group(g) => json!({"group":g}),
        };
        result = json!({"family":current.family(),"source_sha256":current.source.fingerprint,"template_sha256":digest(svg.as_bytes()),
            "attribute":options.attribute,"target":target,"sizes":sizes,"available":available,"proof":"choices.png",
            "choices":pages.into_iter().map(|p|p.report).collect::<Vec<_>>()});
        write(stage, "choices.png", &image)?;
        write(
            stage,
            "report.json",
            &serde_json::to_vec_pretty(&result).unwrap(),
        )?;
        current.confirm(dir)?;
        Ok("Inspect choices.png, then preview the corresponding numbered patch")
    })?;
    Ok(result)
}
