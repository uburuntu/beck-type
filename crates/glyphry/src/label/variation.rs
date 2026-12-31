//! Normalize in the same order as HarfBuzz. Applying avar to F2DOT14
//! values directly can skip coordinates on steep segments of a width axis.
use rustybuzz::Face;
use ttf_parser::{RawFaceTables, Tag, VariationAxis};

pub(super) fn normalized(
    face: &Face<'_>,
    axis: VariationAxis,
    index: usize,
    value: f32,
) -> Result<i16, String> {
    let min = axis.min_value;
    let max = axis.max_value;
    let default = axis.def_value;
    if !(min..=max).contains(&value) {
        return Err(format!(
            "axis {} needs a value from {min} to {max}",
            axis.tag
        ));
    }
    if value == default {
        return Ok(0);
    }
    let extent = if value < default {
        default - min
    } else {
        max - default
    };
    // Map the request in signed 16.16. Axis breakpoints are always 2.14.
    let normalized = (value - default) / extent;
    let input = (normalized * 65536. + 0.5).floor() as i32;
    let mapped = if let Some(avar) = face.tables().avar {
        let invalid = "invalid avar segments for variation axis";
        if avar.segment_maps.len() != face.variation_axes().len() {
            return Err(invalid.into());
        }
        let points = avar.segment_maps.into_iter().nth(index).ok_or(invalid)?;
        let mut previous = None;
        let mut output = None;
        for point in points {
            let from = i32::from(point.from_coordinate) * 4;
            let to = i32::from(point.to_coordinate) * 4;
            if !(-65536..=65536).contains(&to) {
                return Err(invalid.into());
            }
            if let Some((x, y)) = previous {
                if from <= x {
                    return Err(invalid.into());
                }
                if (x..=from).contains(&input) {
                    let numerator = (input - x) as f32 * (to - y) as f32;
                    let interpolated = y as f32 + numerator / (from - x) as f32;
                    output = Some((interpolated + 0.5).floor() as i32);
                }
            }
            previous = Some((from, to));
        }
        if points.is_empty() {
            input
        } else {
            output.ok_or(invalid)?
        }
    } else if face.raw_face().table(Tag::from_bytes(b"avar")).is_some() {
        return Err("unsupported axis mapping table".into());
    } else {
        input
    };
    Ok(((mapped + 2) >> 2) as i16)
}

// ttf-parser 0.25 exposes only a design-space setter. Build a borrowing
// view over the original tables, omitting just the already-applied avar.
// No output font, directory bytes or checksums are changed.
fn linear_view<'a>(face: &Face<'a>) -> Result<Face<'a>, String> {
    let table = |name| face.raw_face().table(Tag::from_bytes(name));
    let raw = RawFaceTables {
        head: table(b"head").ok_or("no head")?,
        hhea: table(b"hhea").ok_or("no hhea")?,
        maxp: table(b"maxp").ok_or("no maxp")?,
        avar: None,
        bdat: table(b"bdat"),
        bloc: table(b"bloc"),
        cbdt: table(b"CBDT"),
        cblc: table(b"CBLC"),
        cff: table(b"CFF "),
        cmap: table(b"cmap"),
        colr: table(b"COLR"),
        cpal: table(b"CPAL"),
        ebdt: table(b"EBDT"),
        eblc: table(b"EBLC"),
        glyf: table(b"glyf"),
        hmtx: table(b"hmtx"),
        kern: table(b"kern"),
        loca: table(b"loca"),
        name: table(b"name"),
        os2: table(b"OS/2"),
        post: table(b"post"),
        sbix: table(b"sbix"),
        stat: table(b"STAT"),
        svg: table(b"SVG "),
        vhea: table(b"vhea"),
        vmtx: table(b"vmtx"),
        vorg: table(b"VORG"),
        gdef: table(b"GDEF"),
        gpos: table(b"GPOS"),
        gsub: table(b"GSUB"),
        math: table(b"MATH"),
        ankr: table(b"ankr"),
        feat: table(b"feat"),
        kerx: table(b"kerx"),
        morx: table(b"morx"),
        trak: table(b"trak"),
        cff2: table(b"CFF2"),
        fvar: table(b"fvar"),
        gvar: table(b"gvar"),
        hvar: table(b"HVAR"),
        mvar: table(b"MVAR"),
        vvar: table(b"VVAR"),
    };
    let view = ttf_parser::Face::from_raw_tables(raw).map_err(|_| "invalid variation tables")?;
    Ok(Face::from_face(view))
}

pub(super) fn apply(face: &mut Face<'_>, coordinates: &[i16]) -> Result<(), String> {
    if coordinates.iter().all(|&v| v == 0) {
        return Ok(());
    }
    if face.tables().avar.is_some() {
        *face = linear_view(face)?;
    }
    for (index, (axis, &value)) in face
        .variation_axes()
        .into_iter()
        .zip(coordinates)
        .enumerate()
    {
        if value == 0 {
            continue;
        }
        let extent = if value < 0 {
            axis.def_value - axis.min_value
        } else {
            axis.max_value - axis.def_value
        };
        // Target the center of the setter's truncation interval to avoid
        // crossing a 2.14 boundary in the design-space round trip.
        let center = f32::from(value) + 0.5 * f32::from(value.signum());
        let design = axis.def_value + center * extent / 16384.;
        face.set_variation(axis.tag, design)
            .ok_or("could not select font variation")?;
        if face.variation_coordinates().get(index).map(|c| c.get()) != Some(value) {
            return Err(format!(
                "could not represent axis {} at the requested precision",
                axis.tag
            ));
        }
    }
    Ok(())
}
