use super::{Path, Value, fs, read, sample_bytes};
use glyphry::outline::sketch::{Options, is_sketch, review, review_font, sketch, sketch_font};
use std::io::Write;

pub(super) fn save(path: &Path, bytes: &[u8], refresh: bool) -> Result<(), String> {
    let parent = path
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let mut temp =
        tempfile::NamedTempFile::new_in(parent).map_err(|_| "cannot stage proof output")?;
    temp.write_all(bytes)
        .map_err(|_| "cannot write proof output")?;
    if refresh && path.symlink_metadata().is_ok() {
        if !path.symlink_metadata().is_ok_and(|m| m.is_file())
            || !fs::read(path).is_ok_and(|data| is_sketch(&data))
        {
            return Err("refresh only a PNG previously written by glyphry sketch".into());
        }
        temp.persist(path).map_err(|_| "cannot refresh sketch")?;
    } else {
        temp.persist_noclobber(path)
            .map_err(|_| "choose a new proof or patch path")?;
    }
    Ok(())
}

pub(super) fn run(dir: &Path, mut args: &[&str]) -> Result<Value, String> {
    let file = match args {
        [file, rest @ ..] if !file.starts_with("--") => {
            args = rest;
            Some(*file)
        }
        _ => None,
    };
    let mut proposed = None;
    let mut samples = None;
    let mut previous = None;
    let mut kerning = None;
    let mut tabular = None;
    let mut cutout = None;
    let mut hide = vec![];
    let mut sizes = vec![];
    let mut dest = None;
    let mut patch = None;
    let mut guard_outlines = false;
    let mut try_font = false;
    while !args.is_empty() {
        if let ["--strict" | "--guard-outlines", rest @ ..] = args
            && !guard_outlines
        {
            guard_outlines = true;
            args = rest;
            continue;
        }
        if let ["--try-font", rest @ ..] = args
            && !try_font
        {
            try_font = true;
            args = rest;
            continue;
        }
        let [flag, value, rest @ ..] = args else {
            return Err("invalid_arguments".into());
        };
        if value.starts_with("--") {
            return Err("invalid_arguments".into());
        }
        match *flag {
            "--review" if proposed.is_none() && file.is_none() => proposed = Some(read(value)?),
            "--samples" if samples.is_none() => samples = Some(sample_bytes(value)?),
            "--from" if previous.is_none() => previous = Some(read(value)?),
            "--kern" if kerning.is_none() => kerning = Some(read(value)?),
            "--tabular" if tabular.is_none() => tabular = Some(*value),
            "--cutout" if cutout.is_none() => cutout = Some(*value),
            "--hide" => hide.push(*value),
            "--sizes" if sizes.is_empty() => {
                sizes = value
                    .split(',')
                    .map(|s| {
                        s.parse::<u16>()
                            .map_err(|_| "choose comma-separated sizes in pixels")
                    })
                    .collect::<Result<_, _>>()?
            }
            "--proof" | "--refresh" if dest.is_none() => {
                dest = Some((Path::new(value), *flag == "--refresh"))
            }
            "--patch" if patch.is_none() && file.is_some() => patch = Some(Path::new(value)),
            _ => return Err("invalid_arguments".into()),
        }
        args = rest;
    }
    let (output, refresh) =
        dest.ok_or("choose --proof NEW.png, --proof NEW.html or --refresh PROOF.png")?;
    let interactive = match output.extension().and_then(|s| s.to_str()) {
        Some("png") => false,
        Some("html") if !refresh => true,
        _ => return Err("choose a new .png or .html proof. Refresh only supports .png".into()),
    };
    if try_font && !interactive {
        return Err("use --try-font with --proof NEW.html".into());
    }
    if let Some(path) = patch
        && (path == output || path.symlink_metadata().is_ok())
    {
        return Err("choose a new path for the conditional patch".into());
    }
    let options = Options {
        guard_outlines,
        interactive,
        previous: previous.as_deref(),
        cutout,
        tabular,
        kerning: kerning.as_deref(),
        samples: samples.as_deref(),
        sizes: &sizes,
        hide: &hide,
    };
    let result = if let Some(file) = file {
        let svg = String::from_utf8(read(file)?).map_err(|_| "expected UTF-8 SVG")?;
        let render = if try_font { sketch_font } else { sketch };
        render(dir, &svg, options)?
    } else {
        let render = if try_font { review_font } else { review };
        render(dir, proposed.as_deref(), options)?
    };
    save(
        output,
        result
            .html
            .as_ref()
            .map_or(result.png.as_slice(), |s| s.as_bytes()),
        refresh,
    )?;
    if let (Some(path), Some(bytes)) = (patch, result.patch) {
        save(path, &bytes, false)?;
    }
    Ok(result.report)
}

pub(super) fn detail(dir: &Path, mut flags: &[&str]) -> Result<Value, String> {
    let mut sizes = Vec::new();
    let mut review = None;
    let mut letters = None;
    let mut proof = None;
    while let [flag, value, tail @ ..] = flags {
        match *flag {
            "--review" if review.is_none() => review = Some(read(value)?),
            "--letters" if letters.is_none() => letters = Some(*value),
            "--sizes" if sizes.is_empty() => {
                sizes = value
                    .split(',')
                    .map(|s| {
                        s.parse::<u16>()
                            .map_err(|_| "choose comma-separated sizes in pixels")
                    })
                    .collect::<Result<_, _>>()?
            }
            "--proof" | "--refresh" if proof.is_none() && value.ends_with(".png") => {
                proof = Some((Path::new(value), *flag == "--refresh"))
            }
            _ => return Err("invalid_arguments".into()),
        }
        flags = tail;
    }
    if !flags.is_empty() {
        return Err("invalid_arguments".into());
    }
    let result = glyphry::outline::sketch::detail(dir, review.as_deref(), letters, &sizes)?;
    if let Some((path, refresh)) = proof {
        save(path, &result.png, refresh)?;
    }
    Ok(result.report)
}

pub(super) fn sweep(dir: &Path, dest: &Path, mut flags: &[&str]) -> Result<Value, String> {
    use glyphry::outline::sketch::sweep::{Options, Target, sweep};
    let mut samples = None;
    let mut target = None;
    let mut attribute = None;
    let mut values = vec![];
    let mut sizes = vec![];
    let (mut sheet, mut from) = (None, None);
    while let [flag, value, rest @ ..] = flags {
        match *flag {
            "--part" if target.is_none() => target = Some(Target::Part(value)),
            "--group" if target.is_none() => target = Some(Target::Group(value)),
            "--samples" if samples.is_none() => samples = Some(sample_bytes(value)?),
            "--sheet" if sheet.is_none() => {
                sheet = Some(String::from_utf8(read(value)?).map_err(|_| "expected UTF-8 SVG")?)
            }
            "--from" if from.is_none() => from = Some(read(value)?),
            "--attribute" if attribute.is_none() => attribute = Some(*value),
            "--values" if values.is_empty() => {
                values = value
                    .split(',')
                    .map(|s| {
                        s.parse::<i32>()
                            .map_err(|_| "choose comma-separated whole values")
                    })
                    .collect::<Result<_, _>>()?
            }
            "--sizes" if sizes.is_empty() => {
                sizes = value
                    .split(',')
                    .map(|s| {
                        s.parse::<u16>()
                            .map_err(|_| "choose comma-separated sizes in pixels")
                    })
                    .collect::<Result<_, _>>()?
            }
            _ => return Err("invalid_arguments".into()),
        }
        flags = rest;
    }
    if !flags.is_empty() || sheet.is_some() != from.is_some() {
        return Err("use --sheet and --from together with paired options".into());
    }
    sweep(
        dir,
        dest,
        Options {
            target: target.ok_or("choose --part ID or --group CHARS")?,
            attribute: attribute.ok_or("choose --attribute NAME")?,
            values: &values,
            samples: samples.as_deref().ok_or("choose --samples FILE")?,
            sizes: &sizes,
            template: sheet.as_deref().zip(from.as_deref()),
        },
    )
}
