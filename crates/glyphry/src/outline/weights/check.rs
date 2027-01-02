//! Sample the actual binary, including HVAR, gvar, GSUB and GPOS. End
//! points must match exactly. Allow one unit for intermediate rounding.
use super::Range;
use super::{BTreeMap, Check, DIGITS, Drawing, Master, contours, paths};
use crate::label;
use crate::outline::{attachment, geometry};
use kurbo::{BezPath, PathEl, Point};
use rustybuzz::{Face, Feature, UnicodeBuffer};
use ttf_parser::{GlyphId, Tag};

struct Location {
    t: f64,
    tolerance: f64,
}
impl Location {
    fn mix(&self, x: f64, y: f64) -> f64 {
        x + (y - x) * self.t
    }
    fn near(&self, x: f64, y: f64, z: f64) -> bool {
        (self.mix(x, y) - z).abs() <= self.tolerance
    }
    fn point(&self, x: Point, y: Point, z: Point) -> bool {
        self.near(x.x, y.x, z.x) && self.near(x.y, y.y, z.y)
    }
    fn matches(&self, x: &[BezPath], y: &[BezPath], z: &[BezPath]) -> bool {
        x.len() == z.len()
            && x.len() == y.len()
            && x.iter().zip(y).zip(z).all(|((a, b), c)| {
                let (a, b, c) = (a.elements(), b.elements(), c.elements());
                a.len() == b.len()
                    && a.len() == c.len()
                    && a.iter().zip(b).zip(c).all(|((a, b), c)| {
                        use PathEl::*;
                        match (*a, *b, *c) {
                            (ClosePath, ClosePath, ClosePath) => true,
                            (MoveTo(x), MoveTo(y), MoveTo(z))
                            | (LineTo(x), LineTo(y), LineTo(z)) => self.point(x, y, z),
                            (QuadTo(p, x), QuadTo(q, y), QuadTo(r, z)) => {
                                self.point(p, q, r) && self.point(x, y, z)
                            }
                            _ => false,
                        }
                    })
            })
    }
}

pub(super) fn cut(
    [a, b]: [&Master<'_>; 2],
    data: &[u8],
    samples: &[String],
    coordinate: u16,
    tnum: bool,
    variable: bool,
    range: Range,
) -> Check<()> {
    let mut face = Face::from_slice(data, 0).ok_or("cannot reopen exported cut")?;
    if face.is_variable() != variable
        || face.units_per_em() != 1000
        || face.ascender() != a.design().ascent as i16
        || face.descender() != a.design().descent()
    {
        return Err("wrong font kind or vertical metrics".into());
    }
    let tag = Tag::from_bytes(&range.tag);
    let (lo, hi) = (range.cuts[0].0, range.cuts[3].0);
    let expected = if range.tag == *b"opsz" {
        400
    } else {
        coordinate
    };
    let mut settings = label::Options::default();
    let name = tag.to_string();
    if variable {
        let axes = face.variation_axes();
        let axis = axes.get(0).ok_or("missing variation axis")?;
        if axes.len() != 1
            || axis.tag != tag
            || (axis.min_value, axis.def_value, axis.max_value) != (lo.into(), lo.into(), hi.into())
        {
            return Err("wrong axis range".into());
        }
        settings.axes.push((&name, f32::from(coordinate)));
    } else if face.weight().to_number() != expected {
        return Err("wrong static weight".into());
    }
    let instance = label::Instance::new(&mut face, data, settings)?;
    a.design().verify_compositions(&instance)?;
    super::proof::check_labels(&instance, samples)?;
    let loc = Location {
        t: f64::from(coordinate - lo) / f64::from(hi - lo),
        tolerance: if coordinate == lo || coordinate == hi {
            0.
        } else {
            1.01
        },
    };
    let mut art = BTreeMap::new();
    for (&c, l) in &a.art {
        let r = &b.art[&c];
        let id = face.glyph_index(c).ok_or_else(|| format!("missing {c}"))?;
        let ink = paths(&face, id);
        let width = face.glyph_hor_advance(id).ok_or("missing advance")?;
        let attached = a.design().attached(c);
        if (if attached {
            width != 0
        } else {
            !loc.near(l.width.into(), r.width.into(), width.into())
        }) || !loc.matches(&l.paths, &r.paths, &ink)
        {
            return Err(format!(
                "{c} U+{:04X} did not interpolate its drawing or advance ({width}). Check point correspondence",
                c as u32
            ));
        }
        if !c.is_whitespace() {
            let page = a.design().page;
            let orientation = contours::validate(&ink, false).map_err(|e| {
                format!(
                    "{c} {}. Check contour starts and point order",
                    e.svg(page.baseline)
                )
            })?;
            if orientation != contours::validate(&l.paths, false).unwrap() {
                return Err(format!(
                    "{c} changed contour nesting or direction. Align contour order and starts"
                ));
            }
            if !attached {
                geometry::check_bounds(page, width, &ink).map_err(|e| format!("{c} {e}"))?;
            }
        }
        art.insert(
            c,
            Drawing {
                width,
                paths: ink,
                ..Default::default()
            },
        );
    }
    let right = b.pairs();
    for (pair, l) in a.pairs() {
        let mut buf = UnicodeBuffer::new();
        buf.push_str(pair);
        buf.guess_segment_properties();
        let shaped = rustybuzz::shape(&face, &[], buf);
        let nominal: i32 = pair.chars().map(|c| i32::from(art[&c].width)).sum();
        let advance: i32 = shaped.glyph_positions().iter().map(|g| g.x_advance).sum();
        if shaped.len() != 2 || !loc.near(l.into(), right[pair].into(), (advance - nominal).into())
        {
            return Err(format!(
                "{pair} adjustment {} does not interpolate {l} to {}",
                advance - nominal,
                right[pair]
            ));
        }
    }
    let mut anchors = a.design().attachments.clone();
    for (x, y) in anchors.iter_mut().zip(&b.design().attachments) {
        for (v, w) in
            x.at.iter_mut()
                .chain(&mut x.anchor)
                .zip(y.at.iter().chain(&y.anchor))
        {
            *v = loc.mix((*v).into(), (*w).into()).round() as i16;
        }
    }
    attachment::verify_positions(a.design(), &art, &face, &anchors, loc.tolerance * 2.)?;
    if tnum {
        figures(&face, &art)?;
    }
    Ok(())
}

fn figures(face: &Face<'_>, art: &BTreeMap<char, Drawing>) -> Check<()> {
    let mut buf = UnicodeBuffer::new();
    buf.push_str(DIGITS);
    buf.guess_segment_properties();
    let feature = Feature::new(Tag::from_bytes(b"tnum"), 1, ..);
    let run = rustybuzz::shape(face, &[feature], buf);
    let mut cell = None;
    if run.len() != 10 {
        return Err("expected ten tabular figures".into());
    }
    for (i, c) in DIGITS.chars().enumerate() {
        let id = GlyphId(run.glyph_infos()[i].glyph_id as u16);
        let width = run.glyph_positions()[i].x_advance;
        let ink = paths(face, id);
        let dx = (f64::from(width) - f64::from(art[&c].width)) * 0.5;
        let expected = art[&c]
            .paths
            .iter()
            .map(|p| kurbo::Affine::translate((dx, 0.)) * p)
            .collect::<Vec<_>>();
        let loc = Location {
            t: 0.,
            tolerance: 1.51,
        };
        if Some(id) == face.glyph_index(c)
            || width != *cell.get_or_insert(width)
            || dx < -0.5
            || !loc.matches(&expected, &expected, &ink)
        {
            return Err(format!("check tabular advance or centering for {c}"));
        }
    }
    Ok(())
}
