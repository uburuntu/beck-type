//! A contour can be correct and still disappear. Test the actual rounded
//! ink at four horizontal phases. No hinting, font fallback or scaling by
//! a viewer. This is a diagnostic, not a legibility or rasterizer guarantee.
use super::{
    Check, Drawing, PageCache, Path, Sketch, Snapshot, digest, json,
    print::{INK, MARGIN, MAX_HEIGHT, NOTE, PAPER, Paper, RED, RULE, WIDTH, color},
};
use kurbo::{BezPath, Rect, Shape};
use serde::Serialize;
use std::collections::{BTreeMap, BTreeSet};
use tiny_skia::Pixmap;

const ROW: u32 = 226;
const TOP: u32 = 116;
const LEFT: u32 = 314;

#[derive(Serialize, Default, Clone, Copy)]
struct Reading {
    // Peak coverage in alpha units. Keep the raw samples to make the
    // choice of threshold inspectable and useful for future comparisons.
    peak: [u8; 4],
    pixels: [u32; 4],
}
impl Reading {
    fn worst(&self) -> usize {
        (0..4)
            .min_by_key(|&i| (self.peak[i], self.pixels[i]))
            .unwrap()
    }
    fn misses(&self) -> usize {
        self.pixels.iter().filter(|&&n| n == 0).count()
    }
}

#[derive(Serialize)]
struct Detail {
    contour: usize,
    kind: &'static str,
    svg_bounds: [f64; 4],
    area: f64,
    sizes: BTreeMap<u16, Reading>,
}

#[derive(Serialize)]
struct Row<'a> {
    group: &'a str,
    alternate: bool,
    weakest: usize,
    review: bool,
    details: Vec<Detail>,
    #[serde(skip)]
    ink: &'a Drawing,
    #[serde(skip)]
    bounds: Rect,
}

fn scale(px: u16) -> f32 {
    f32::from(px) / 1000.
}

struct Raster {
    w: u32,
    h: u32,
    x: f32,
    y: f32,
    s: f32,
}
impl Raster {
    fn new(bounds: Rect, px: u16, phase: usize) -> Self {
        let s = scale(px);
        let left = (bounds.x0 as f32 * s).floor() - 2.;
        let top = (bounds.y1 as f32 * s).ceil() + 2.;
        Self {
            w: (bounds.x1 as f32 * s - left).ceil() as u32 + 3,
            h: (top - bounds.y0 as f32 * s).ceil() as u32 + 2,
            x: -left + phase as f32 / 4.,
            y: top,
            s,
        }
    }
    fn draw(&self, paths: &[BezPath]) -> Check<Pixmap> {
        let mut paper = Paper(Pixmap::new(self.w, self.h).ok_or("cannot allocate detail raster")?);
        paper.glyph(paths, self.x, self.y, self.s, 0);
        Ok(paper.0)
    }
}

fn round(v: f64) -> f64 {
    (v * 100.).round() / 100.
}

fn analyze<'a>(
    group: &'a str,
    alternate: bool,
    ink: &'a Drawing,
    baseline: i16,
    sizes: &[u16],
    budget: &mut u64,
) -> Check<Row<'a>> {
    let y = f64::from(baseline);
    let mut details = Vec::new();
    let mut bounds = Rect::ZERO;
    for (i, path) in ink.paths.iter().enumerate() {
        let b = path.bounding_box();
        bounds = if i == 0 { b } else { bounds.union(b) };
        details.push(Detail {
            contour: i + 1,
            kind: if path.area() > 0. { "counter" } else { "ink" },
            svg_bounds: [b.x0, y - b.y1, b.x1, y - b.y0].map(round),
            area: round(path.area().abs()),
            sizes: BTreeMap::new(),
        });
    }
    if details.is_empty() {
        return Err(format!("expected visible drawing for {group}"));
    }
    for &px in sizes {
        for phase in 0..4 {
            let raster = Raster::new(bounds, px, phase);
            *budget = budget
                .checked_sub(u64::from(raster.w) * u64::from(raster.h) * (1 + details.len() as u64))
                .ok_or("choose fewer sizes or a smaller group with --letters")?;
            let full = raster.draw(&ink.paths)?;
            for (path, d) in ink.paths.iter().zip(&mut details) {
                // A white counter and its surrounding background have the
                // same color. Intersect the available tone with a separately
                // painted contour to exclude the exterior and nested islands.
                let mask = raster.draw(std::slice::from_ref(path))?;
                let reading = d.sizes.entry(px).or_default();
                for (a, b) in full.pixels().iter().zip(mask.pixels()) {
                    let tone = if d.kind == "ink" {
                        a.alpha()
                    } else {
                        255 - a.alpha()
                    };
                    let strength = tone.min(b.alpha());
                    reading.peak[phase] = reading.peak[phase].max(strength);
                    reading.pixels[phase] += u32::from(strength >= 128);
                }
            }
        }
    }
    let weakest = details
        .iter()
        .min_by_key(|d| {
            let missed: usize = d.sizes.values().map(Reading::misses).sum();
            (
                usize::MAX - missed,
                d.sizes.values().flat_map(|r| r.peak).min(),
                d.sizes.values().flat_map(|r| r.pixels).min(),
            )
        })
        .unwrap();
    let review = weakest.sizes.values().any(|r| r.misses() != 0);
    Ok(Row {
        group,
        alternate,
        weakest: weakest.contour,
        review,
        details,
        ink,
        bounds,
    })
}

fn enlarged(paper: &mut Paper, center: u32, y: u32, wide: u32, image: &Pixmap) {
    let (w, h) = (image.width(), image.height());
    let zoom = (wide as f32 / w as f32).min(154. / h as f32).min(10.);
    let width = (w as f32 * zoom) as u32;
    let height = (h as f32 * zoom) as u32;
    let left = center - width / 2;
    let top = y + (154 - height) / 2;
    // Nearest-neighbor enlargement preserves the exact pixel levels.
    for j in 0..height {
        for i in 0..width {
            let pixel = image
                .pixel((i as f32 / zoom) as u32, (j as f32 / zoom) as u32)
                .unwrap();
            let alpha = u32::from(pixel.alpha());
            let channel =
                |s: u32| (((PAPER >> s) & 255) * (255 - alpha) + ((INK >> s) & 255) * alpha) / 255;
            let offset = (((top + j) * WIDTH + left + i) * 4) as usize;
            paper.0.data_mut()[offset..offset + 3].copy_from_slice(&[
                channel(16) as u8,
                channel(8) as u8,
                channel(0) as u8,
            ]);
        }
    }
}

fn render(family: &str, rows: &[Row<'_>], sizes: &[u16], baseline: i16) -> Check<Vec<u8>> {
    let height = TOP + ROW * rows.len() as u32 + 28;
    let mut paper = Paper(Pixmap::new(WIDTH, height).ok_or("cannot allocate detail proof")?);
    paper.0.fill(color(PAPER));
    paper.block(0, 0, WIDTH, 6, INK);
    paper.legend(MARGIN, 26, family, 2, INK);
    paper.legend(WIDTH - 268, 26, "DETAIL / PRIVATE", 2, INK);
    paper.legend(MARGIN,56,"OUTLINE / WEAKEST CONTOUR     PIXELS ENLARGED AT WEAKEST X POSITION     RED / BELOW HALF COVERAGE     4 POSITIONS PER SIZE",1,NOTE);
    let col = (WIDTH - MARGIN - LEFT) / sizes.len() as u32;
    paper.legend(MARGIN, 90, "SVG / FONT UNITS", 1, NOTE);
    for (i, px) in sizes.iter().enumerate() {
        paper.legend(
            LEFT + col * i as u32 + col / 2 - 32,
            84,
            &format!("{px} PX"),
            2,
            INK,
        );
    }
    for (n, row) in rows.iter().enumerate() {
        let top = TOP + ROW * n as u32;
        let detail = &row.details[row.weakest - 1];
        let mark = if row.review { RED } else { NOTE };
        let letter = row.group.chars().next().unwrap() as u32;
        let label = if row.alternate { "REPEAT" } else { "BASE" };
        paper.block(MARGIN, top, WIDTH - 2 * MARGIN, 1, RULE);
        paper.legend(
            MARGIN,
            top + 12,
            &format!("U+{letter:04X} / {label} / {} {}", detail.kind, row.weakest),
            1,
            mark,
        );
        let s = (152. / row.bounds.height()).min(218. / row.bounds.width()) as f32;
        let x = 159. - s * row.bounds.center().x as f32;
        let y = top as f32 + 110. + s * row.bounds.center().y as f32;
        paper.glyph(&row.ink.paths, x, y, s, INK);
        let [l, t, r, b] = detail.svg_bounds;
        let ax = (x + l as f32 * s) as u32 - 3;
        let ay = (y + (t as f32 - f32::from(baseline)) * s) as u32 - 3;
        let w = ((r - l) as f32 * s).ceil() as u32 + 6;
        let h = ((b - t) as f32 * s).ceil() as u32 + 6;
        for a in [ax, ax + w] {
            paper.block(a, ay, 1, h + 1, mark);
        }
        for b in [ay, ay + h] {
            paper.block(ax, b, w, 1, mark);
        }
        paper.legend(
            MARGIN,
            top + 202,
            &format!("X {l:.0} TO {r:.0}   Y {t:.0} TO {b:.0}"),
            1,
            mark,
        );
        for (i, &px) in sizes.iter().enumerate() {
            let reading = detail.sizes[&px];
            let phase = reading.worst();
            let image = Raster::new(row.bounds, px, phase).draw(&row.ink.paths)?;
            let center = LEFT + col * i as u32 + col / 2;
            enlarged(&mut paper, center, top + 30, col - 14, &image);
            let misses = reading.misses();
            let peak = (100. * f64::from(reading.peak[phase]) / 255.).round() as u32;
            paper.legend(
                center - 83,
                top + 202,
                &format!("PEAK {peak} PCT   MISS {misses}/4"),
                1,
                if misses > 0 { RED } else { NOTE },
            );
        }
    }
    paper.png()
}

/// Check every filled island and counter in the accepted or proposed
/// drawings. The PNG shows the weakest contour of up to 48 groups. The
/// JSON keeps all readings, even when the PNG is truncated.
pub fn detail(
    dir: &Path,
    patch: Option<&[u8]>,
    letters: Option<&str>,
    sizes: &[u16],
) -> Check<Sketch> {
    let sizes = if sizes.is_empty() {
        &[16, 32, 64][..]
    } else {
        sizes
    };
    if sizes.len() > 4
        || sizes.iter().any(|px| !(8..=128).contains(px))
        || sizes.iter().collect::<BTreeSet<_>>().len() != sizes.len()
    {
        return Err("choose one to four distinct sizes from 8 to 128 px".into());
    }
    let snapshot = Snapshot::load(dir, patch, &mut PageCache::default())?;
    let design = &snapshot.source.design;
    let baseline = design.page.baseline;
    if let Some(filter) = letters {
        for c in filter.chars() {
            if !snapshot.glyphs.contains_key(&c) {
                return Err(format!("no drawing for U+{:04X}", c as u32));
            }
        }
    }
    let selected = |c: char| letters.is_none_or(|s| s.contains(c));
    let mut rows = Vec::new();
    let mut budget = 150_000_000;
    for group in design.drawings.0.keys() {
        if let Some(c) = group.chars().find(|&c| selected(c)) {
            rows.push(analyze(
                group,
                false,
                &snapshot.glyphs[&c],
                baseline,
                sizes,
                &mut budget,
            )?);
        }
    }
    let alts = crate::outline::repeat::drawings(design, &snapshot.glyphs)?;
    let labels: Vec<_> = alts.keys().map(char::to_string).collect();
    for ((&c, d), name) in alts.iter().zip(&labels) {
        if selected(c) {
            rows.push(analyze(name, true, d, baseline, sizes, &mut budget)?);
        }
    }
    if rows.is_empty() {
        return Err("choose at least one drawn character".into());
    }
    rows.sort_by_key(|row| {
        std::cmp::Reverse(
            row.details[row.weakest - 1]
                .sizes
                .values()
                .map(Reading::misses)
                .sum::<usize>(),
        )
    });
    let shown = rows
        .len()
        .min(48)
        .min(((MAX_HEIGHT - TOP - 28) / ROW) as usize);
    let png = render(snapshot.family(), &rows[..shown], sizes, baseline)?;
    let report = json!({"family":snapshot.family(),"sha256":digest(&snapshot.font),"sizes":sizes,"groups":rows.len(),
        "review":rows.iter().filter(|r|r.review).count(),"shown":shown,"rows":rows,
        "threshold":128,"x_phases":[0,0.25,0.5,0.75],"baseline":baseline,
        "method":"tiny-skia unhinted coverage","scope":"advisory"});
    snapshot.confirm(dir)?;
    Ok(Sketch {
        html: None,
        png,
        report,
        patch: None,
    })
}

pub(super) fn misses(
    ink: &Drawing,
    baseline: i16,
    sizes: &[u16],
    budget: &mut u64,
) -> Check<BTreeMap<u16, usize>> {
    let row = analyze("", false, ink, baseline, sizes, budget)?;
    Ok(sizes
        .iter()
        .map(|&px| (px, row.details.iter().map(|d| d.sizes[&px].misses()).sum()))
        .collect())
}
