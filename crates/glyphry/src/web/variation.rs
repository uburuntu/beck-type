//! Describe a single CSS face from the font the browser will actually load.
use crate::label::settings::{hidden, tag};
use serde::Serialize;
use std::collections::BTreeMap;
use ttf_parser::{Face, Tag};

#[derive(Debug, Serialize)]
pub(super) struct Range {
    min: f32,
    default: f32,
    max: f32,
    hidden: bool,
}

pub(super) struct Delivery {
    pub(super) axes: BTreeMap<String, Range>,
    pub(super) css: String,
}

fn describe(face: &Face<'_>) -> Result<Delivery, String> {
    if face.tables().os2.is_none() {
        return Err("expected OS/2 weight and style metadata in base.ttf".into());
    }
    let mut axes = BTreeMap::new();
    for (index, axis) in face.variation_axes().into_iter().enumerate() {
        let name = axis.tag.to_string();
        tag(&name)?;
        let range = Range {
            min: axis.min_value,
            default: axis.def_value,
            max: axis.max_value,
            hidden: hidden(face, index)?,
        };
        if range.min >= range.max || axes.insert(name, range).is_some() {
            return Err("invalid or duplicate variation axis".into());
        }
    }
    if axes.is_empty() && face.raw_face().table(Tag::from_bytes(b"fvar")).is_some() {
        return Err("unsupported fvar table".into());
    }
    let weight = if let Some(w) = axes.get("wght") {
        if w.min < 1.0 || w.max > 1000.0 {
            return Err("CSS weight range must fit 1 to 1000".into());
        }
        format!("{} {}", w.min, w.max)
    } else {
        let value = face.weight().to_number();
        if !(1..=1000).contains(&value) {
            return Err("CSS weight must fit 1 to 1000".into());
        }
        value.to_string()
    };
    let mut css = format!("  font-weight: {weight};\n");
    if let Some(w) = axes.get("wdth") {
        if w.min <= 0.0 {
            return Err("expected positive width percentages".into());
        }
        css.push_str(&format!("  font-stretch: {}% {}%;\n", w.min, w.max));
    } else {
        // CSS Fonts maps each OS/2 usWidthClass (1 to 9) to a percentage.
        let widths = [
            "50", "62.5", "75", "87.5", "100", "112.5", "125", "150", "200",
        ];
        let width = widths[usize::from(face.width().to_number() - 1)];
        if width != "100" {
            css.push_str(&format!("  font-stretch: {width}%;\n"));
        }
    }
    if axes.contains_key("ital") || axes.contains_key("slnt") {
        return Err("variable ital and slnt are not supported in a single web face".into());
    }
    if face.is_oblique() {
        css.push_str("  font-style: oblique;\n");
    } else if face.is_italic() {
        css.push_str("  font-style: italic;\n");
    }
    Ok(Delivery { axes, css })
}

pub(super) fn validate(face: &Face<'_>, mode: Option<&str>) -> Result<(), String> {
    let design = describe(face)?;
    match mode {
        Some("preserve") => Ok(()),
        Some(_) => Err("expected variations preserve or omit the field".into()),
        None if design.axes.is_empty() && face.weight().to_number() == 400 => Ok(()),
        None if design.axes.len() == 1 && design.axes.get("wght").is_some_and(|w| w.min <= 400. && w.max >= 600.) => Ok(()),
        None => Err("default web profile needs static 400 or a single wght axis spanning 400 to 600. Set variations to preserve for the source design".into()),
    }
}

pub(super) fn verify(
    source: &Face<'_>,
    font: &Face<'_>,
    preserve: bool,
) -> Result<Delivery, String> {
    let delivery = describe(font)?;
    if preserve {
        // A different order changes the meaning of the variation deltas.
        // Compare the complete axis, instance and mapping records, including
        // flags and fixed-point values that a float comparison could miss.
        for name in [b"fvar", b"avar"] {
            let table = Tag::from_bytes(name);
            if source.raw_face().table(table) != font.raw_face().table(table) {
                return Err(format!("web font changed {table} variation metadata"));
            }
        }
        if describe(source)?.css != delivery.css {
            return Err("web font changed CSS face properties".into());
        }
    } else if source.is_variable()
        && !delivery
            .axes
            .get("wght")
            .is_some_and(|w| w.min == 400. && w.max == 600.)
    {
        return Err("web font lost the expected 400 to 600 weight range".into());
    }
    Ok(delivery)
}
