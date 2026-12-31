//! Start from the actual glyph slot. Contextual advances from a shaped run
//! would change the page width, for instance in Port Picnic's 01 pair.
use super::{adapter, page, source_face, target};
use crate::{
    outline, parse, project, read,
    repair::{self, Recipe},
};
use std::path::Path;

/// Editable page coordinates. Guides are optional Inkscape metadata and
/// are removed when saving a Plain SVG copy. SVG y increases downwards.
pub struct Sheet {
    pub svg: String,
    pub width: u16,
    pub height: u16,
    pub baseline: i16,
    /// Original control bounds in TrueType coordinates, y upwards.
    pub bounds: [i16; 4],
}

/// Extract the current accepted drawing. For a previously redrawn letter
/// the regular export preserves the submitted SVG bytes. An Inkscape
/// master always shows the compiled contours with locked guides.
pub fn export(dir: &Path, character: char, inkscape: bool) -> Result<Sheet, String> {
    let p = project(dir)?;
    if p.kind != "repair" {
        return Err("redraw expects a repair project".into());
    }
    let source = read(dir, "base.ttf")?;
    target(&source_face(&source)?, character)?;
    let snapshot = read(dir, "additions.json")?;
    let recipe: Recipe = parse(&snapshot, "additions.json")?;
    let font = repair::build(
        &source,
        &p.family,
        std::str::from_utf8(&snapshot).map_err(|_| "invalid additions.json")?,
    )?;
    p.check(&font)?;
    adapter(&font, &serde_json::json!({(character.to_string()):null}))?;
    let face = source_face(&font)?;
    let id = target(&face, character)?;
    let page = page(&face)?;
    let width = face.glyph_hor_advance(id).ok_or("missing advance")?;
    let height = page.height;
    let baseline = page.baseline;
    let rect = face.glyph_bounding_box(id).ok_or("glyph has no bounds")?;
    let bounds = [rect.x_min, rect.y_min, rect.x_max, rect.y_max];
    let paths = outline::paths(&face, id);
    let flip = kurbo::Affine::new([1., 0., 0., -1., 0., f64::from(baseline)]);
    let d = paths
        .iter()
        .map(|path| (flip * path).to_svg())
        .collect::<Vec<_>>()
        .join(" ");
    let plain = format!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <title>{} · U+{:04X}</title>
  <!-- Baseline y={baseline}. Preserve the page and the four outer control bounds. -->
  <path id="art" fill="#122e40" fill-rule="evenodd" d="{d}"/>
</svg>
"##,
        p.family, character as u32
    );
    let saved = recipe
        .redraws
        .into_iter()
        .find(|edit| edit.character == character);
    let svg = if !inkscape && let Some(edit) = saved {
        edit.svg
    } else {
        // Reject an extraction that the SVG editor profile cannot round-trip.
        if outline::parse_svg(&page, &plain)?.paths != paths {
            return Err("cannot represent this outline exactly on a Plain SVG page".into());
        }
        if inkscape {
            guided(plain, i32::from(height) - i32::from(baseline), bounds)
        } else {
            plain
        }
    };
    repair::confirm(dir, &p, &snapshot)?;
    Ok(Sheet {
        svg,
        width,
        height,
        baseline,
        bounds,
    })
}

fn guided(svg: String, bottom: i32, [left, foot, right, top]: [i16; 4]) -> String {
    // Inkscape measures guide positions upwards from the bottom of the page.
    let guides = format!(
        r#"  <sodipodi:namedview xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" id="guides" showguides="true" inkscape:lockguides="true" inkscape:document-units="px">
    <sodipodi:guide position="0,{bottom}" orientation="0,1" inkscape:label="Baseline"/>
    <sodipodi:guide position="0,{}" orientation="0,1" inkscape:label="Top {top}"/>
    <sodipodi:guide position="0,{}" orientation="0,1" inkscape:label="Foot {foot}"/>
    <sodipodi:guide position="{left},0" orientation="1,0" inkscape:label="Left {left}"/>
    <sodipodi:guide position="{right},0" orientation="1,0" inkscape:label="Right {right}"/>
  </sodipodi:namedview>
  <path"#,
        bottom + i32::from(top),
        bottom + i32::from(foot)
    );
    svg.replacen("  <path", &guides, 1)
}
