//! Measure isolated, ordered pairs in the exported variable font. A
//! nominally linear advance can hide a tight gap between moving curves.
mod page;
use super::{Reading, distance};
use crate::{digest, label, outline};
use kurbo::{BezPath, PathSeg, Rect, Shape, Vec2};
use rustybuzz::Face;
use serde::Serialize;
use std::collections::{BTreeMap, BTreeSet};
use ttf_parser::GlyphId;

type Check<T> = Result<T, String>;

#[derive(Serialize)]
pub struct Report {
    pub font_sha256: String,
    pub axis: String,
    pub locations: Vec<f32>,
    pub units_per_em: u16,
    pub min_gap: u16,
    pub characters: usize,
    pub samples_sha256: Option<String>,
    pub checked: usize,
    pub clear_by_bounds: usize,
    pub interior_only: usize,
    pub within_one_unit: usize,
    pub concerns: Vec<Pair>,
    /// Explicitly requested pairs that pass at every sampled location.
    pub controls: Vec<Pair>,
}

/// Triage only. A smaller shortfall remains a concern, even when
/// coordinate rounding alone could account for the difference.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Priority {
    ContactRisk,
    Tight,
    WithinOneUnit,
    Clear,
}

#[derive(Serialize)]
pub struct Pair {
    pub priority: Priority,
    pub minimum: f64,
    pub pair: String,
    pub interior_only: bool,
    pub tightest: f32,
    /// How far the tightest observation falls below the tighter endpoint.
    pub drop_from_ends: f64,
    pub readings: Vec<Sample>,
}

#[derive(Serialize)]
pub struct Sample {
    pub coordinate: f32,
    pub glyphs: [u16; 2],
    pub vertical_delta: i64,
    #[serde(flatten)]
    pub reading: Reading,
}

#[derive(Clone, Copy)]
struct Placement {
    ids: [u16; 2],
    dx: i64,
    dy: i64,
}

struct Ink {
    paths: Vec<BezPath>,
    bounds: Rect,
}

struct Cut<'a> {
    face: Face<'a>,
    ink: BTreeMap<u16, Ink>,
    coordinate: f32,
}

impl Cut<'_> {
    fn place(&mut self, text: &str) -> Check<Placement> {
        let mut buf = rustybuzz::UnicodeBuffer::new();
        buf.push_str(text);
        buf.guess_segment_properties();
        buf.set_direction(rustybuzz::Direction::LeftToRight);
        let shaped = rustybuzz::shape(&self.face, &[], buf);
        let ([a, b], [p, q]) = (shaped.glyph_infos(), shaped.glyph_positions()) else {
            return Err(format!(
                "{text:?} does not shape as two glyphs at {}",
                self.coordinate
            ));
        };
        if a.cluster != 0 || b.cluster == 0 || a.glyph_id == 0 || b.glyph_id == 0 {
            return Err(format!(
                "cannot measure separate glyphs for {text:?} at {}",
                self.coordinate
            ));
        }
        let ids = [a.glyph_id as u16, b.glyph_id as u16];
        for id in ids {
            if let std::collections::btree_map::Entry::Vacant(e) = self.ink.entry(id) {
                let paths = outline::paths(&self.face, GlyphId(id));
                if paths
                    .iter()
                    .flat_map(BezPath::segments)
                    .any(|s| matches!(s, PathSeg::Cubic(_)))
                {
                    return Err("choose quadratic outlines for axis clearance".into());
                }
                let bounds = paths
                    .iter()
                    .map(Shape::bounding_box)
                    .reduce(|a, b| a.union(b))
                    .ok_or_else(|| format!("missing ink for {text:?} at {}", self.coordinate))?;
                e.insert(Ink { paths, bounds });
            }
        }
        Ok(Placement {
            ids,
            dx: i64::from(p.x_advance) + i64::from(q.x_offset) - i64::from(p.x_offset),
            dy: i64::from(q.y_offset) - i64::from(p.y_offset),
        })
    }
    fn clear(&self, place: Placement, min_gap: u16) -> bool {
        let [a, b] = place.ids;
        self.ink[&b].bounds.x0 + place.dx as f64 - self.ink[&a].bounds.x1
            >= f64::from(min_gap.max(1))
    }
    fn measure(&self, place: Placement, min_gap: u16) -> Check<Sample> {
        let [a, b] = place.ids;
        let offset = Vec2::new(place.dx as f64, place.dy as f64);
        let (relation, g) = distance::measure(&self.ink[&a].paths, &self.ink[&b].paths, offset)
            .ok_or("curve search reached its limit")?;
        let reading = Reading {
            origin_delta: place.dx,
            relation,
            gap: g.distance,
            left: [g.left.x, g.left.y],
            right: [g.right.x, g.right.y],
            concern: None,
        }
        .assess(min_gap, false);
        Ok(Sample {
            coordinate: self.coordinate,
            glyphs: place.ids,
            vertical_delta: place.dy,
            reading,
        })
    }
}

/// Check both ends, the default, quartiles and the standard static cuts of
/// a single-axis TrueType family. Each reading uses the real shaped origin.
/// For JSON samples, include every integer location and keep passing pairs.
pub fn scan(bytes: &[u8], min_gap: u16, samples: Option<&[u8]>) -> Check<Report> {
    Ok(review(bytes, min_gap, samples, false)?.0)
}

/// A local inspection page with positioned outlines and witness points.
pub fn proof(bytes: &[u8], min_gap: u16, samples: Option<&[u8]>) -> Check<(Report, String)> {
    let (report, html) = review(bytes, min_gap, samples, true)?;
    Ok((report, html.ok_or("missing axis proof")?))
}

fn review(
    bytes: &[u8],
    min_gap: u16,
    samples: Option<&[u8]>,
    page: bool,
) -> Check<(Report, Option<String>)> {
    let data = crate::sfnt(bytes)?;
    let face = Face::from_slice(&data, 0).ok_or("invalid variable font")?;
    let axes = face.variation_axes();
    if axes.len() != 1 || face.tables().glyf.is_none() {
        return Err("choose a single-axis variable TrueType font".into());
    }
    let axis = axes.get(0).ok_or("invalid variation axis")?;
    let tag = axis.tag.to_string();
    let (lo, hi) = (axis.min_value, axis.max_value);
    if hi <= lo {
        return Err("choose a nonempty variation range".into());
    }
    let mut locations = vec![lo, hi, axis.def_value];
    let requested = if let Some(data) = samples {
        if hi - lo > 1024. {
            return Err("choose an axis spanning at most 1024 units for integer sampling".into());
        }
        let samples: Vec<String> = crate::parse(data, "axis samples (strings only)")?;
        let mut selected = BTreeSet::new();
        for (i, text) in samples.iter().enumerate() {
            let line = text.chars().collect::<Vec<_>>();
            for part in line.windows(2) {
                let (a, b) = (part[0], part[1]);
                if a.is_whitespace() || b.is_whitespace() {
                    continue;
                }
                let supported = |c| {
                    super::super::labels::script(c).is_some()
                        && label::visible(c)
                        && face.glyph_index(c).is_some()
                };
                if !supported(a) || !supported(b) {
                    return Err(format!(
                        "sample {} needs directly mapped spacing characters",
                        i + 1
                    ));
                }
                selected.insert((a, b));
                if selected.len() > 16 {
                    return Err("focus on at most 16 distinct adjacent pairs per axis study".into());
                }
            }
        }
        if selected.is_empty() {
            return Err("supply a sample with two adjacent spacing characters".into());
        }
        locations.extend((lo.ceil() as i32..=hi.floor() as i32).map(|v| v as f32));
        Some(selected)
    } else {
        None
    };
    for t in [0.25, 0.5, 0.75] {
        locations.push(lo + t * (hi - lo));
    }
    let cuts: &[f32] = match tag.as_str() {
        "wght" => &[400., 500., 600., 700.],
        "opsz" => &[12., 24., 48., 72.],
        _ => &[],
    };
    locations.extend(cuts.iter().filter(|v| (lo..=hi).contains(v)));
    locations.sort_by(f32::total_cmp);
    locations.dedup();
    let letters: Vec<_> = crate::web::codes(&face)?
        .into_iter()
        .filter_map(char::from_u32)
        .filter(|&c| !c.is_whitespace() && label::visible(c))
        .filter(|&c| {
            requested
                .as_ref()
                .is_none_or(|pairs| pairs.iter().any(|&(a, b)| c == a || c == b))
        })
        .filter_map(|c| super::super::labels::script(c).map(|s| (c, s)))
        .collect();
    if letters.is_empty() || letters.len() > 512 {
        return Err("choose a family with 1 to 512 spacing characters".into());
    }
    let mut cuts = vec![];
    for &coordinate in &locations {
        let mut face = Face::from_slice(&data, 0).ok_or("invalid variable font")?;
        // Use the same avar mapping and coordinate rounding as label
        // inspection. A single truncation can move the shaped origin.
        label::settings::resolve(
            &mut face,
            &label::Options {
                axes: vec![(&tag, coordinate)],
                ..Default::default()
            },
        )?;
        cuts.push(Cut {
            face,
            ink: BTreeMap::new(),
            coordinate,
        });
    }
    let mut report = Report {
        font_sha256: digest(bytes),
        axis: tag,
        locations,
        units_per_em: face.units_per_em() as u16,
        min_gap,
        characters: letters.len(),
        samples_sha256: samples.map(digest),
        checked: 0,
        clear_by_bounds: 0,
        interior_only: 0,
        within_one_unit: 0,
        concerns: vec![],
        controls: vec![],
    };
    let mut placements = vec![];
    for &(a, sa) in &letters {
        for &(b, sb) in &letters {
            if let Some(selected) = &requested {
                if !selected.contains(&(a, b)) {
                    continue;
                }
                if sa != sb && sa != "Symbols" && sb != "Symbols" {
                    return Err("choose adjacent characters from one script or symbols".into());
                }
            } else if sa != sb && sa != "Symbols" && sb != "Symbols" {
                continue;
            }
            let pair = format!("{a}{b}");
            report.checked += 1;
            placements.clear();
            let mut clear = true;
            for cut in &mut cuts {
                let placement = cut.place(&pair)?;
                clear &= cut.clear(placement, min_gap);
                placements.push(placement);
            }
            if clear && requested.is_none() {
                report.clear_by_bounds += 1;
                continue;
            }
            let readings = cuts
                .iter()
                .zip(&placements)
                .map(|(cut, &p)| cut.measure(p, min_gap))
                .collect::<Check<Vec<_>>>()?;
            let flagged = readings.iter().any(|s| s.reading.concern.is_some());
            if !flagged && requested.is_none() {
                continue;
            }
            let worst = readings
                .iter()
                .min_by(|a, b| a.reading.gap.total_cmp(&b.reading.gap))
                .ok_or("missing axis measurements")?;
            let interior_only = flagged
                && readings[0].reading.concern.is_none()
                && readings[readings.len() - 1].reading.concern.is_none();
            report.interior_only += usize::from(interior_only);
            if report.concerns.len() >= 32768 {
                return Err("over 32,768 pairs need review. Try a smaller minimum gap".into());
            }
            let ends = readings[0]
                .reading
                .gap
                .min(readings[readings.len() - 1].reading.gap);
            let priority = if !flagged {
                Priority::Clear
            } else if readings
                .iter()
                .any(|s| s.reading.relation != distance::Relation::Separate)
            {
                Priority::ContactRisk
            } else if f64::from(min_gap) - worst.reading.gap <= 1. + distance::TOUCH {
                report.within_one_unit += 1;
                Priority::WithinOneUnit
            } else {
                Priority::Tight
            };
            let output = if flagged {
                &mut report.concerns
            } else {
                &mut report.controls
            };
            output.push(Pair {
                priority,
                minimum: worst.reading.gap,
                drop_from_ends: (ends - worst.reading.gap).max(0.),
                pair,
                interior_only,
                tightest: worst.coordinate,
                readings,
            });
        }
    }
    report.concerns.sort_by(|a, b| {
        a.priority
            .cmp(&b.priority)
            .then_with(|| b.interior_only.cmp(&a.interior_only))
            .then_with(|| a.minimum.total_cmp(&b.minimum))
            .then_with(|| b.drop_from_ends.total_cmp(&a.drop_from_ends))
    });
    let html = page.then(|| page::render(&report, &cuts)).transpose()?;
    Ok((report, html))
}
