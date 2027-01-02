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
    for c in labels.iter().flat_map(|s| s.chars()) {
        if !master.art.contains_key(&c) {
            return Err(format!("unmapped sample U+{:04X}", c as u32));
        }
    }
    Ok(labels)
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
