use super::{Check, Master, Path, Project, label, write};
use base64::{Engine, engine::general_purpose::STANDARD};

pub(super) fn labels(master: &Master<'_>, samples: Option<&[u8]>) -> Check<Vec<String>> {
    let labels = if let Some(file) = samples {
        label::sample_texts(file)?
    } else {
        master
            .art
            .keys()
            .filter(|&&c| c != ' ')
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
) -> Check<()> {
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
    for (w, style) in super::CUTS {
        let data = crate::read(root, &format!("{style}.ttf"))?;
        faces.push_str(&format!(
            "@font-face{{font-family:Static;src:url(data:font/ttf;base64,{});font-weight:{w}}}\n",
            STANDARD.encode(data)
        ));
    }
    let html = include_str!("proof.html")
        .replace("@STATIC@", &faces)
        .replace("@FONT@", &STANDARD.encode(font))
        .replace("@NAME@", &p.family)
        .replace("@NOTICE@", p.notice_name())
        .replace("@DIGITS@", digits)
        .replace("@ROWS@", &rows);
    write(root, "weights.html", html.as_bytes())
}
