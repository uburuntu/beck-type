use super::{Check, Master, Path, Project, label, write};
use base64::{Engine, engine::general_purpose::STANDARD};

pub(super) fn labels(master: &Master<'_>, samples: Option<&[u8]>) -> Check<Vec<String>> {
    let labels = if let Some(file) = samples {
        label::sample_texts(file)?
    } else {
        master
            .art
            .keys()
            .filter(|&&c| !c.is_whitespace())
            .copied()
            .collect::<Vec<_>>()
            .chunks(20)
            .take(32)
            .map(|s| s.iter().collect::<String>())
            .collect()
    };
    if !(1..=32).contains(&labels.len())
        || labels
            .iter()
            .any(|s| s.trim().is_empty() || s.chars().count() > 128)
    {
        return Err("choose 1 to 32 single-line samples of up to 128 characters".into());
    }
    Ok(labels)
}

// The actual shaped run can cover a spelling that needs a mark
// missing from the cmap. Keep the proof's input text intact.
pub(super) fn check_labels(instance: &label::Instance<'_, '_>, samples: &[String]) -> Check<()> {
    for (i, text) in samples.iter().enumerate() {
        let report = instance.shape(text)?;
        if report.shaped_missing
            || !report.unrendered.is_empty()
            || !report.covered_blanks.is_empty()
        {
            let codes = report.missing_direct;
            return Err(format!(
                "sample {} needs ink after shaping. Inspect the line and unmapped characters {codes:?}",
                i + 1
            ));
        }
    }
    Ok(())
}

pub(super) fn write_html(
    root: &Path,
    p: &Project,
    font: &[u8],
    labels: &[String],
    tnum: bool,
    range: super::Range,
) -> Check<&'static str> {
    let rows = labels
        .iter()
        .map(|s| {
            format!(
                "<div dir=auto>{}</div>",
                s.replace('&', "&amp;")
                    .replace('<', "&lt;")
                    .replace('>', "&gt;")
            )
        })
        .collect::<String>();
    let digits = if tnum {
        "<label><input id=digits type=checkbox> Tabular figures</label>"
    } else {
        ""
    };
    let mut faces = String::new();
    let optical = range.tag == super::OPTICAL.tag;
    for (w, style) in range.cuts {
        let data = crate::read(root, &format!("{style}.ttf"))?;
        let descriptor = if optical {
            format!("Static{w}")
        } else {
            format!("Static;font-weight:{w}")
        };
        faces.push_str(&format!(
            "@font-face{{font-family:{descriptor};src:url(data:font/ttf;base64,{})}}\n",
            STANDARD.encode(data)
        ));
    }
    let (name, template) = if optical {
        ("sizes.html", include_str!("sizes.html"))
    } else {
        ("weights.html", include_str!("proof.html"))
    };
    let html = template
        .replace("@STATIC@", &faces)
        .replace("@FONT@", &STANDARD.encode(font))
        .replace("@NAME@", &p.family)
        .replace("@NOTICE@", p.notice_name())
        .replace("@DIGITS@", digits)
        .replace("@ROWS@", &rows);
    write(root, name, html.as_bytes())?;
    Ok(name)
}
