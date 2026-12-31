//! Render a shaped run from real outlines without system fallback.
use std::fmt::Write;
use ttf_parser::{GlyphId, OutlineBuilder};

#[derive(Default)]
pub(crate) struct Path(pub(crate) String);
impl OutlineBuilder for Path {
    fn move_to(&mut self, x: f32, y: f32) {
        write!(self.0, "M{x} {y}").unwrap()
    }
    fn line_to(&mut self, x: f32, y: f32) {
        write!(self.0, "L{x} {y}").unwrap()
    }
    fn quad_to(&mut self, x1: f32, y1: f32, x: f32, y: f32) {
        write!(self.0, "Q{x1} {y1} {x} {y}").unwrap()
    }
    fn curve_to(&mut self, x1: f32, y1: f32, x2: f32, y2: f32, x: f32, y: f32) {
        write!(self.0, "C{x1} {y1} {x2} {y2} {x} {y}").unwrap()
    }
    fn close(&mut self) {
        self.0.push('Z')
    }
}

/// Draw three integer scales. Red boxes indicate .notdef. No text, script
/// or font data is embedded in the result, only shaped paths and geometry.
pub fn svg(bytes: &[u8], text: &str) -> Result<String, String> {
    if text.is_empty() || text.chars().count() > 256 || text.chars().any(char::is_control) {
        return Err("expected a single run of 1–256 printable characters".into());
    }
    let bytes = super::sfnt(bytes)?;
    let face = rustybuzz::Face::from_slice(&bytes, 0).ok_or("invalid font")?;
    let run = super::shape(&face, text);
    let em = face.units_per_em() as f64;
    let mut ink = String::new();
    let mut x = 0i64;
    let mut left = 0;
    let mut right = 0;
    let mut top = em as i64;
    let mut bottom = -(em as i64) / 2;
    for (g, p) in run.glyph_infos().iter().zip(run.glyph_positions()) {
        let mut path = Path::default();
        let origin = x + i64::from(p.x_offset);
        let y = i64::from(p.y_offset);
        if let Some(b) = face.outline_glyph(GlyphId(g.glyph_id as u16), &mut path) {
            left = left.min(origin + i64::from(b.x_min));
            right = right.max(origin + i64::from(b.x_max));
            top = top.max(y + i64::from(b.y_max));
            bottom = bottom.min(y + i64::from(b.y_min));
        }
        if g.glyph_id == 0 {
            write!(
                ink,
                r##"<rect x="{origin}" y="0" width="{}" height="{}" fill="#fa583e"/>"##,
                p.x_advance.max(face.units_per_em() / 2),
                em * 0.75
            )
            .unwrap();
        } else {
            write!(
                ink,
                r#"<path transform="translate({origin} {y})" d="{}"/>"#,
                path.0
            )
            .unwrap();
        }
        x += i64::from(p.x_advance);
        left = left.min(x);
        right = right.max(x);
    }
    // Distinct drawings can sit inline on one page. The fragment ID is
    // scoped to geometry, so equivalent shaped runs still compare equally.
    let id = format!("glyphry-{}", &super::digest(ink.as_bytes())[..24]);
    let width = 32 + ((right - left) as f64 * 64. / em).ceil() as i64;
    let mut height = 0;
    let mut rows = String::new();
    for (size, bg, fg) in [
        (16, "#fff7df", "#13343b"),
        (32, "#13343b", "#ffda70"),
        (64, "#d2f2dd", "#13343b"),
    ] {
        let scale = size as f64 / em;
        let h = 32 + ((top - bottom) as f64 * scale).ceil() as i64;
        let base = height + 16 + (top as f64 * scale).ceil() as i64;
        let start = 16 + (-left as f64 * scale).ceil() as i64;
        write!(rows,r##"<rect y="{height}" width="{width}" height="{h}" fill="{bg}"/><use xlink:href="#{id}" fill="{fg}" transform="translate({start} {base}) scale({scale} -{scale})"/>"##).unwrap();
        height += h;
    }
    Ok(format!(
        r#"<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><defs><g id="{id}">{ink}</g></defs>{rows}</svg>"#
    ))
}
