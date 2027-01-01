//! Paint an unhinted glyph in font space at a device origin.
use kurbo::{BezPath, PathEl};
use tiny_skia::{Color, FillRule, Paint, PathBuilder, Pixmap, Transform};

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
