use super::{Path, Value, sample_bytes, sketch::save};
use glyphry::outline::spacing::optical::{Method, Options, advise};
use std::collections::BTreeSet;

pub(super) fn run(dir: &Path, mut args: &[&str]) -> Result<Value, String> {
    let mut options = Options::default();
    let mut inheritance = None;
    let mut tuning = None;
    let mut pending = None;
    let mut seen = BTreeSet::new();
    let mut proof = None;
    let mut patch = None;
    let mut samples = None;
    let mut sizes = vec![];
    while let [flag, rest @ ..] = args {
        let key = match *flag {
            "--minimum-only" | "--open-tight" => "--method",
            _ => flag,
        };
        if !seen.insert(key) {
            return Err("invalid_arguments".into());
        }
        args = rest;
        match *flag {
            "--all-pairs" => options.all_pairs = true,
            "--adapt" => options.adapt = true,
            "--minimum-only" if options.method == Method::Optical => {
                options.method = Method::MinimumGap
            }
            "--open-tight" if options.method == Method::Optical => {
                options.method = Method::OpenTight
            }
            _ => {
                let [value, rest @ ..] = args else {
                    return Err("invalid_arguments".into());
                };
                if value.starts_with("--") {
                    return Err("invalid_arguments".into());
                }
                args = rest;
                let number = || {
                    value
                        .parse::<u16>()
                        .map_err(|_| format!("choose a whole number for {flag}"))
                };
                match *flag {
                    "--method" => {
                        options.method = match *value {
                            "optical" => Method::Optical,
                            "restrained" => Method::Restrained,
                            "minimum-gap" => Method::MinimumGap,
                            "open-tight" => Method::OpenTight,
                            _ => {
                                return Err(
                                    "choose optical, restrained, minimum-gap or open-tight".into(),
                                );
                            }
                        }
                    }
                    "--samples" => samples = Some(sample_bytes(value)?),
                    "--target" => options.target = Some(number()?),
                    "--review" => pending = Some(super::read(value)?),
                    "--tuning" => tuning = Some(super::read(value)?),
                    "--inherit" => inheritance = Some(super::read(value)?),
                    "--min-gap" => options.min_gap = number()?,
                    "--threshold" => options.threshold = number()?,
                    "--limit" => options.limit = usize::from(number()?),
                    "--reference" => options.reference = Some(*value),
                    "--proof" => proof = Some(Path::new(value)),
                    "--patch" => patch = Some(Path::new(value)),
                    "--sizes" => {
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
            }
        }
    }
    options.review = pending.as_deref();
    options.inherit = inheritance.as_deref();
    options.tuning = tuning.as_deref();
    if options.inherit.is_some() && seen.contains(&"--threshold") {
        return Err("inheritance copies exact values. Omit --threshold".into());
    }
    if options.method == Method::OpenTight && seen.contains(&"--threshold") {
        return Err("opening tight pairs includes single units. Omit --threshold".into());
    }
    if let Some(path) = proof {
        if path.extension().and_then(|s| s.to_str()) != Some("png") {
            return Err("choose a .png proof".into());
        }
        options.sizes = if sizes.is_empty() { &[24, 64] } else { &sizes };
    } else if !sizes.is_empty() {
        return Err("give --sizes a --proof output".into());
    }
    if patch.is_some() && patch == proof
        || [patch, proof]
            .into_iter()
            .flatten()
            .any(|path| path.symlink_metadata().is_ok())
    {
        return Err("choose new paths for the proof and patch".into());
    }
    options.samples = samples.as_deref();
    let result = advise(dir, options)?;
    if let (Some(path), Some(png)) = (proof, result.png) {
        save(path, &png, false)?;
    }
    if let (Some(path), Some(edits)) = (patch, result.patch) {
        save(path, &edits, false)?;
    }
    Ok(result.report)
}

pub(super) fn fit(dir: &Path, input: &str, args: &[&str]) -> Result<Value, String> {
    use super::read;
    use glyphry::outline::sketch::bearings;
    let mut options = bearings::Options::default();
    let mut seen = BTreeSet::new();
    let mut proof = None;
    let mut sheet = None;
    let mut patch = None;
    let mut samples = None;
    let mut exceptions = None;
    let mut sizes = vec![];
    let (args, left) = args.as_chunks::<2>();
    if !left.is_empty() {
        return Err("invalid_arguments".into());
    }
    for &[flag, value] in args {
        if value.starts_with("--") || !seen.insert(flag) {
            return Err("invalid_arguments".into());
        }
        match flag {
            "--samples" => samples = Some(sample_bytes(value)?),
            "--target" => {
                options.target = Some(
                    value
                        .parse::<u16>()
                        .map_err(|_| "choose a whole number for --target")?,
                )
            }
            "--min-gap" => {
                options.min_gap = Some(
                    value
                        .parse::<u16>()
                        .map_err(|_| "choose a whole number for --min-gap")?,
                )
            }
            "--set" => exceptions = Some(read(value)?),
            "--tabular" => options.tabular = Some(value),
            "--cutout" => options.cutout = Some(value),
            "--proof" => proof = Some(Path::new(value)),
            "--sheet" => sheet = Some(Path::new(value)),
            "--patch" => patch = Some(Path::new(value)),
            "--sizes" => {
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
    }
    let sheet = sheet
        .filter(|s| s.extension().is_some_and(|ext| ext == "svg"))
        .ok_or("choose --sheet NEW.svg")?;
    let proof = proof
        .filter(|s| s.extension().is_some_and(|ext| ext == "png"))
        .ok_or("choose --proof NEW.png")?;
    if patch == Some(proof)
        || patch == Some(sheet)
        || [Some(sheet), Some(proof), patch]
            .into_iter()
            .flatten()
            .any(|p| p.symlink_metadata().is_ok())
    {
        return Err("choose new sheet, proof and patch paths".into());
    }
    options.samples = samples.as_deref();
    options.sizes = &sizes;
    options.exceptions = exceptions.as_deref();
    let svg = String::from_utf8(read(input)?).map_err(|_| "expected UTF-8 SVG")?;
    let result = bearings::fit(dir, &svg, options)?;
    save(proof, &result.png, false)?;
    save(sheet, result.sheet.as_bytes(), false)?;
    if let Some(path) = patch {
        save(path, &result.patch, false)?;
    }
    Ok(result.report)
}
