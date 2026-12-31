//! Render a single-line label from real outlines without system fallback.
use super::label::{self, Options, Report};
use std::fmt::Write;

/// Draw three integer scales with automatic paragraph direction. The
/// result contains only shaped paths and geometry. Use [render] to specify
/// language or direction and get the corresponding glyph measurements.
pub fn svg(bytes: &[u8], text: &str) -> Result<String, String> {
    render(bytes, text, Options::default()).map(|(svg, _)| svg)
}

/// Return the proof and its exact layout. Red frames indicate missing
/// glyphs. Orange frames show visible glyphs without drawable outlines.
pub fn render(bytes: &[u8], text: &str, options: Options<'_>) -> Result<(String, Report), String> {
    let (svg, report, _, _) = panel(bytes, text, options, "")?;
    Ok((svg, report))
}

pub(crate) fn panel(
    bytes: &[u8],
    text: &str,
    options: Options<'_>,
    scope: &str,
) -> Result<(String, Report, i64, i64), String> {
    let label::Drawing { report, paths } = label::Drawing::for_proof(bytes, text, options)?;
    let em = f64::from(report.upem);
    let mut ink = String::new();
    let mut left = 0;
    let mut right = 0;
    let mut top = em as i64;
    let mut bottom = -(em as i64) / 2;
    for (index, g) in report.glyphs.iter().enumerate() {
        let origin = g.x;
        let y = g.y_offset;
        let pen = origin - i64::from(g.x_offset) + i64::from(g.advance);
        left = left.min(pen);
        right = right.max(pen);
        if g.id == 0 || report.unrendered.binary_search(&index).is_ok() {
            // A missing mark can have no advance. Keep the underlying
            // letter visible and reserve canvas space for the warning.
            let color = if g.id == 0 { "#fa583e" } else { "#ed8810" };
            let w = i64::from(g.advance.max(report.upem / 2));
            let x = if g.advance == 0 {
                origin - w / 2
            } else {
                origin
            };
            let stroke = (report.upem / 24).max(1);
            let h = em * 0.75;
            left = left.min(x - i64::from(stroke));
            right = right.max(x + w + i64::from(stroke));
            write!(ink, r#"<rect x="{x}" y="0" width="{w}" height="{h}" fill="none" stroke="{color}" stroke-width="{stroke}"/>"#).unwrap();
        } else {
            if let Some([l, b, r, t]) = g.ink {
                left = left.min(l);
                right = right.max(r);
                top = top.max(t);
                bottom = bottom.min(b);
            }
            write!(
                ink,
                r#"<path transform="translate({origin} {y})" d="{}"/>"#,
                paths[&g.id].as_deref().unwrap_or_default()
            )
            .unwrap();
        }
    }
    // Distinct drawings can sit inline on one page. The fragment ID is
    // scoped to geometry, so equivalent shaped runs still compare equally.
    let id = format!("glyphry-{scope}{}", &super::digest(ink.as_bytes())[..24]);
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
    let svg = format!(
        r#"<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><defs><g id="{id}">{ink}</g></defs>{rows}</svg>"#
    );
    Ok((svg, report, width, height))
}
