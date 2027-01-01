//! Reopen every exported contour. A title can still move even when every
//! advance is correct, so shape each declared pair with and without kerning.
use super::{geometry::Drawing, source::Design};
use crate::{Project, check_glyph};
use kurbo::{BezPath, Point};
use std::collections::BTreeMap;
use ttf_parser::{Face, OutlineBuilder};

#[derive(Default)]
struct Paths(Vec<BezPath>);

fn point(x: f32, y: f32) -> Point {
    Point::new(x.into(), y.into())
}
impl OutlineBuilder for Paths {
    fn move_to(&mut self, x: f32, y: f32) {
        let mut p = BezPath::new();
        p.move_to(point(x, y));
        self.0.push(p);
    }
    fn line_to(&mut self, x: f32, y: f32) {
        self.0.last_mut().unwrap().line_to(point(x, y));
    }
    fn quad_to(&mut self, a: f32, b: f32, x: f32, y: f32) {
        self.0.last_mut().unwrap().quad_to(point(a, b), point(x, y));
    }
    fn curve_to(&mut self, a: f32, b: f32, c: f32, d: f32, x: f32, y: f32) {
        self.0
            .last_mut()
            .unwrap()
            .curve_to(point(a, b), point(c, d), point(x, y));
    }
    fn close(&mut self) {
        self.0.last_mut().unwrap().close_path();
    }
}

pub(crate) fn paths(face: &Face<'_>, id: ttf_parser::GlyphId) -> Vec<BezPath> {
    let mut paths = Paths::default();
    face.outline_glyph(id, &mut paths);
    paths.0
}

pub(super) fn check(
    p: &Project,
    design: &Design,
    drawings: &BTreeMap<char, Drawing>,
    bytes: &[u8],
) -> Result<(), String> {
    p.check(bytes)?;
    let face = Face::parse(bytes, 0).map_err(|_| "invalid outline TTF")?;
    let os = face.tables().os2.ok_or("missing OS/2 in exported font")?;
    let header = face.tables().hhea;
    let bounds = face.global_bounding_box();
    if face.units_per_em() != 1000
        || crate::web::codes(&face)?.len() != drawings.len()
        || face.ascender() != design.ascent as i16
        || face.descender() != design.descent()
        || header.ascender != design.ascent as i16
        || header.descender != design.descent()
        || header.line_gap != 0
        || !os.use_typographic_metrics()
        || os.typographic_ascender() != header.ascender
        || os.typographic_descender() != header.descender
        || os.windows_descender() != bounds.y_min.min(header.descender)
        || os.windows_ascender() != bounds.y_max.max(header.ascender)
        || face.capital_height() != Some(design.cap_height as i16)
    {
        return Err("unexpected mapping count or vertical metrics in exported font".into());
    }
    for (&c, d) in drawings {
        let id = face
            .glyph_index(c)
            .ok_or_else(|| format!("missing U+{:04X} after export", c as u32))?;
        let advance = check_glyph(&face, c, id)?;
        if paths(&face, id) != d.paths
            || advance != if design.attached(c) { 0 } else { d.width }
            || face.glyph_hor_side_bearing(id) != Some(d.left)
        {
            return Err(format!(
                "outline or spacing changed after export for U+{:04X}",
                c as u32
            ));
        }
    }
    if let Some(kern) = &design.kern {
        let font = rustybuzz::Face::from_slice(bytes, 0).ok_or("cannot shape exported font")?;
        for (pair, &delta) in &kern.0 {
            let measure = |features: &[rustybuzz::Feature]| -> i32 {
                let mut input = rustybuzz::UnicodeBuffer::new();
                input.push_str(pair);
                input.guess_segment_properties();
                let shaped = rustybuzz::shape(&font, features, input);
                shaped.glyph_positions().iter().map(|p| p.x_advance).sum()
            };
            let off = rustybuzz::Feature::new(ttf_parser::Tag::from_bytes(b"kern"), 0, ..);
            let nominal: i32 = pair.chars().map(|c| i32::from(drawings[&c].width)).sum();
            if measure(&[off]) != nominal || measure(&[]) != nominal + i32::from(delta) {
                return Err(format!(
                    "kerning pair {pair} did not produce the requested adjustment"
                ));
            }
        }
    }
    super::attachment::verify(design, drawings, bytes)
}
