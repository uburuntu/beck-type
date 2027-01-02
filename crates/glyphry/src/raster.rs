//! Paint an unhinted glyph in font space at a device origin.
use kurbo::{BezPath, PathEl};
use tiny_skia::{Color, FillRule, Paint, PathBuilder, Pixmap, Rect, Transform};

pub(crate) fn glyph(
    target: &mut Pixmap,
    paths: &[BezPath],
    x: f32,
    y: f32,
    scale: f32,
    color: Color,
) {
    let mut builder = PathBuilder::new();
    for path in paths {
        for el in path.iter() {
            match el {
                PathEl::MoveTo(p) => builder.move_to(p.x as f32, p.y as f32),
                PathEl::LineTo(p) => builder.line_to(p.x as f32, p.y as f32),
                PathEl::QuadTo(p, q) => {
                    builder.quad_to(p.x as f32, p.y as f32, q.x as f32, q.y as f32)
                }
                PathEl::CurveTo(p, q, r) => builder.cubic_to(
                    p.x as f32, p.y as f32, q.x as f32, q.y as f32, r.x as f32, r.y as f32,
                ),
                PathEl::ClosePath => builder.close(),
            }
        }
    }
    if let Some(path) = builder.finish() {
        let mut paint = Paint::default();
        paint.set_color(color);
        target.fill_path(
            &path,
            &paint,
            FillRule::Winding,
            Transform::from_row(scale, 0., 0., -scale, x, y),
            None,
        );
    }
}

// Tiny original five-column legends. The surrounding labels must remain
// readable even if every drawing on the sheet fails.
fn letter(c: char) -> [u8; 7] {
    match c.to_ascii_uppercase() {
        '0' => [14, 17, 19, 21, 25, 17, 14],
        '1' => [4, 12, 4, 4, 4, 4, 14],
        '2' => [14, 17, 1, 2, 4, 8, 31],
        '3' => [30, 1, 1, 14, 1, 1, 30],
        '4' => [2, 6, 10, 18, 31, 2, 2],
        '5' => [31, 16, 16, 30, 1, 1, 30],
        '6' => [6, 8, 16, 30, 17, 17, 14],
        '7' => [31, 1, 2, 4, 8, 8, 8],
        '8' => [14, 17, 17, 14, 17, 17, 14],
        '9' => [14, 17, 17, 15, 1, 2, 12],
        'A' => [14, 17, 17, 31, 17, 17, 17],
        'B' => [30, 17, 17, 30, 17, 17, 30],
        'C' => [15, 16, 16, 16, 16, 16, 15],
        'D' => [30, 17, 17, 17, 17, 17, 30],
        'E' => [31, 16, 16, 30, 16, 16, 31],
        'F' => [31, 16, 16, 30, 16, 16, 16],
        'G' => [15, 16, 16, 19, 17, 17, 15],
        'H' => [17, 17, 17, 31, 17, 17, 17],
        'I' => [14, 4, 4, 4, 4, 4, 14],
        'J' => [7, 2, 2, 2, 2, 18, 12],
        'K' => [17, 18, 20, 24, 20, 18, 17],
        'L' => [16, 16, 16, 16, 16, 16, 31],
        'M' => [17, 27, 21, 21, 17, 17, 17],
        'N' => [17, 17, 25, 21, 19, 17, 17],
        'O' => [14, 17, 17, 17, 17, 17, 14],
        'P' => [30, 17, 17, 30, 16, 16, 16],
        'Q' => [14, 17, 17, 17, 21, 18, 13],
        'R' => [30, 17, 17, 30, 20, 18, 17],
        'S' => [15, 16, 16, 14, 1, 1, 30],
        'T' => [31, 4, 4, 4, 4, 4, 4],
        'U' => [17, 17, 17, 17, 17, 17, 14],
        'V' => [17, 17, 17, 17, 17, 10, 4],
        'W' => [17, 17, 17, 21, 21, 27, 17],
        'X' => [17, 17, 10, 4, 10, 17, 17],
        'Y' => [17, 17, 10, 4, 4, 4, 4],
        'Z' => [31, 1, 2, 4, 8, 16, 31],
        '/' => [1, 1, 2, 4, 8, 16, 16],
        '+' => [0, 4, 4, 31, 4, 4, 0],
        '.' => [0, 0, 0, 0, 0, 6, 6],
        ',' => [0, 0, 0, 0, 6, 6, 4],
        '=' => [0, 0, 31, 0, 31, 0, 0],
        ':' => [0, 6, 6, 0, 6, 6, 0],
        '-' => [0, 0, 0, 31, 0, 0, 0],
        _ => [0; 7],
    }
}

pub(crate) fn color(rgb: u32) -> Color {
    Color::from_rgba8((rgb >> 16) as u8, (rgb >> 8) as u8, rgb as u8, 255)
}

pub(crate) struct Paper(pub(crate) Pixmap);

impl Paper {
    pub(crate) fn block(&mut self, x: u32, y: u32, w: u32, h: u32, rgb: u32) {
        let mut paint = Paint::default();
        paint.set_color(color(rgb));
        if let Some(rect) = Rect::from_xywh(x as f32, y as f32, w as f32, h as f32) {
            self.0.fill_rect(rect, &paint, Transform::identity(), None);
        }
    }
    pub(crate) fn legend(&mut self, x: u32, y: u32, text: &str, unit: u32, rgb: u32) {
        for (i, c) in text.chars().enumerate() {
            let x = x + i as u32 * 7 * unit;
            for (row, bits) in letter(c).iter().enumerate() {
                for col in 0..5 {
                    if bits & (16 >> col) != 0 {
                        self.block(x + col * unit, y + row as u32 * unit, unit, unit, rgb)
                    }
                }
            }
        }
    }
    pub(crate) fn glyph(&mut self, paths: &[BezPath], x: f32, y: f32, scale: f32, rgb: u32) {
        crate::raster::glyph(&mut self.0, paths, x, y, scale, color(rgb));
    }
    pub(crate) fn png(self) -> Result<Vec<u8>, String> {
        self.encode(true)
    }

    /// Only sketches carry the marker that permits --refresh.
    pub(crate) fn encode(self, sketch: bool) -> Result<Vec<u8>, String> {
        let mut bytes = vec![];
        {
            let mut encoder = png::Encoder::new(&mut bytes, self.0.width(), self.0.height());
            if sketch {
                encoder
                    .add_text_chunk("Software".into(), "Glyphry sketch".into())
                    .map_err(|_| "cannot label PNG")?;
            }
            encoder.set_color(png::ColorType::Rgba);
            encoder.set_depth(png::BitDepth::Eight);
            encoder.set_compression(png::Compression::Fast);
            let mut writer = encoder
                .write_header()
                .map_err(|_| "cannot write PNG header")?;
            writer
                .write_image_data(self.0.data())
                .map_err(|_| "cannot encode PNG")?;
            writer.finish().map_err(|_| "cannot finish PNG")?;
        }
        Ok(bytes)
    }
}
