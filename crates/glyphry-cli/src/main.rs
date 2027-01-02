//! Glyphry process interface.
mod optical;
mod sketch;
use serde_json::{Value, json};
use std::{env, fs, path::Path, process::ExitCode};

const VERSION: &str = env!("CARGO_PKG_VERSION");
const HELP: &str = "Usage: glyphry COMMAND

  describe                         Discover the SDK and commands
  doctor                           Check Python and compiler dependencies
  skill SKILLS_DIR                 Write glyphry/SKILL.md inside an existing skills directory
  guide                            Read the drawing and web walkthroughs
  init NEW_DIR FAMILY              Start a private grid project
  init NEW_DIR FAMILY --outline    Start with editable SVG lettering
  init NEW_DIR FAMILY --outline --empty [--page TOP BOTTOM] [--ascent HEIGHT] [--cap-height HEIGHT] [--space WIDTH]
  init NEW_DIR FAMILY --from FONT.ttf OFL.txt  Start from a static Regular
  redraw DIR --repeat CHAR NEW.svg  Copy an accepted repeat drawing
  redraw DIR --sheet NEW.svg        Copy the accepted master artwork
  redraw DIR CHAR NEW.svg [--inkscape]  Open an outline or licensed drawing for revision
  init NEW_DIR FAMILY --styles Regular,Bold  Start a linked family
  show DIR TEXT                    Preview source tiles in the terminal
  studio DIR [PATCH.json] NEW.html Draw grid or family tiles offline
  studio DIR --cuts CUTS.json NEW.html Draw with live relationships between styles
  proof FONT TEXT NEW.svg          Show shaped outlines at 16, 32 and 64 px
  paths FONT TEXT                  Get reusable SVG paths at shaped positions
  build DIR                        Validate and export TTFs
  pack DIR [--with-lint] NEW.html  Keep editable outline sources with an offline type tester
  pack DIR --source [--with-lint] NEW.json  Save just the editable outline handoff
  pack REGULAR --weights BOLD [--tnum] [--with-lint] [--source] NEW.html
  pack TEXT --sizes DISPLAY [--tnum] [--with-lint] [--source] NEW.html
  unpack HANDOFF NEW_DIR [--with-lint]  Restore from pack HTML or JSON and verify the rebuilt TTF
  web-review DIR TERMS.json [--bold DIR] [--tnum]  Prepare unapproved original web terms
  web-original DIR APPROVAL.json NEW_DIR [--bold DIR]  Build an owner-approved local kit
  web-check KIT [--approval FILE]  Reopen an original web kit and check its contents
  web-plan RECIPE.json             Measure coverage, features and byte budgets
  web RECIPE.json NEW_DIR          Export a self-contained WOFF2 kit
  web-update KIT/recipe.json DIR CHARS NEW_DIR  Carry accepted redraws to the web
  sizes TEXT_DIR DISPLAY_DIR NEW_DIR [--samples FILE] [--tnum]  Interpolate optical sizes from 12 to 72 pt
  masters FIRST_DIR SECOND_DIR [--proof NEW.html]  Check correspondence before family export
  masters DIR --sheets FIRST.svg SECOND.svg [--cutout COLOR] [--proof NEW.html]
  ufo DIR NEW_DIR  Open a static outline master in a conventional editor
  weights REGULAR_DIR BOLD_DIR NEW_DIR [--samples FILE] [--tnum]  Export four cuts, variable font and editable UFOs
  repeat DIR CHAR ALT.svg [CHAR ALT.svg ...] [--remove CHAR] [--review PATCH]  Alternate repeated letters
  sweep DIR NEW_DIR --part ID|--group CHARS --attribute NAME --values N,N --samples FILE [--sizes 24,64] [--sheet ART.svg --from BEFORE.svg]
  detail DIR [--review PATCH] [--letters TEXT] [--sizes 16,32,64] [--proof NEW.png]  Find faint details
  attach DIR --samples FILE [--review PATCH.json]  Group suspect mark placements by drawing
  attach DIR POSITIONS.json [--review PATCH.json]  Place drawn combining marks on letters and marks
  strokes FONT [FONT ...] --letters SDOH [--proof NEW.html]
  distinguish FONT --samples PAIRS.json [--sizes 16,24,44] [--language TAG] [--direction auto|ltr|rtl] [--axis TAG=VALUE] [--feature TAG=N] [--proof NEW.html]
  tally REPORT.json REVIEW.json [REVIEW.json ...] [--samples FILE]
  audition FONT [FONT ...] --samples FILE [--language TAG] [--sizes 22,54] [--match-height CHAR] [--measure PX] [--proof NEW.html]
  audition FONT [FONT ...] --samples FILE --proof NEW.png [--sizes 17] [--rotate N] [--match-height CHAR] [--language TAG]
  check OLD NEW PLAN.json --samples FILE [label options] [--proof NEW.html]  Verify planned edits and protected labels
  compare OLD NEW [EXPECTED.json]  Check exact drawing and metric changes
  compare-text OLD NEW TEXT         Compare shaped spacing and line metrics
  compare-text OLD NEW --samples FILE.json  Check labels in a JSON array
  inspect FONT TEXT                Report direct gaps and shaped glyphs
  inspect FONT --samples FILE [--proof NEW.html]  Check input, NFC and NFD across a set of labels
  sketch DIR [--review PATCH.json] --proof NEW.png|NEW.html [--samples FILE] [--sizes 24,64] [--strict] [--try-font]
  sketch DIR ART.svg --proof NEW.png|NEW.html [--samples FILE] [--sizes 24,64] [--cutout COLOR] [--hide PART] [--strict] [--try-font]
  sketch DIR ART.svg --refresh PROOF.png [--from BEFORE.svg] [--tabular CHARS] [--kern FILE] [--patch NEW.json]
  board DIR [ART.svg] [--cutout COLOR] [--proof NEW.html]  Check raw lettering and page bounds
  board DIR [ART.svg] [--cutout COLOR] --sheet NEW.svg [--columns N]  Arrange drawings for editing
  sheet DIR [PATCH.json] [--samples LABELS.json] [--proof NEW.html]  Review lettering and shared parts
  icons DIR [PATCH.json] [--proof NEW.html]  Inspect named icons at several sizes
  prepare DIR NEW_DIR FILE.svg ... [--inkscape]  Flatten artwork for review
  prepare DIR NEW_DIR FILE.svg ... --unite [--cutout COLOR]  Merge overlapping ink and strokes
  bearings DIR ART.svg [--target N] [--min-gap N] [--set FILE] --sheet NEW.svg --proof NEW.png [--patch NEW.json]
  bearings DIR ART.svg ... [--samples FILE] [--sizes 24,64] [--cutout COLOR] [--tabular CHARS]
  optical DIR [--samples LABELS.json] [--all-pairs] [--reference HH | --target N | --minimum-only | --open-tight]
  optical DIR ... [--method optical|restrained|minimum-gap|open-tight] [--tuning FILE]
  optical DIR --inherit SIDES.json [--adapt] [--samples FILE] [--patch NEW.json] [--proof NEW.png]
  optical DIR ... [--review PATCH.json] [--min-gap N] [--threshold N] [--limit N] [--proof NEW.png] [--sizes 24,64] [--patch NEW.json]
  spacing DIR [PATCH.json] [--samples LABELS.json] NEW.html  Fit pairs by eye at game sizes
  clearance VARIABLE.ttf --all-pairs|--samples WORDS.json [--min-gap N] [--proof NEW.html]  Inspect gaps across the axis
  clearance DIR [PATCH.json] --samples LABELS.json [--min-gap N] [--proof NEW.svg]  Locate touching or tightly spaced ink
  clearance DIR [PATCH.json] --kerned [--min-gap N] [--proof NEW.svg]  Check every adjusted pair
  clearance DIR [PATCH.json] --all-pairs [--min-gap N] [--proof NEW.svg]  Include unadjusted neighbors
  kern DIR VALUES.json             Propose individual or grouped pair adjustments
  kern DIR --recipe                Read the accepted tracked pair recipe
  propose DIR --sheet NEW.svg [--from BEFORE.svg] [--cutout COLOR] [--tabular CHARS] [--kern FILE]
  propose DIR --icons LIST.json    Add or revise named private-use drawings
  propose DIR CHAR ROWS.json       Propose adding or revising a tile as JSON
  propose DIR GROUP NEW.svg [GROUP NEW.svg ...] [--kern FILE]  Review SVG edits
  propose DIR --advance GROUP NEW.svg [--kern FILE]  Review an advance-only edit
  propose DIR --add GROUP NEW.svg [--add GROUP NEW.svg ...] [--tabular CHARS] [--kern FILE]  Extend an outline
  propose DIR --share GROUP NEW_CHARS [--tabular CHARS] [--kern FILE]  Extend a loose drawing
  propose DIR --detach CHAR NEW.svg [--kern FILE]  Give one shared character its own page
  propose DIR CHANGES.json         Propose a set of drawings together
  derive DIR CUTS.json CHANGES.json  Update related family styles and their links
  anchors DIR TEXT                 Place detached marks in a repair project
  accents DIR TEXT                 Plan missing letters and shared marks
  compose DIR MARKS.json [LAST.patch]  Propose a set from bases and marks
  preview DIR PATCH.json TEXT NEW.svg  Review pending edits without applying
  preview DIR PATCH.json --fonts NEW_DIR  Try the proposed fonts in your app
  apply DIR PATCH.json             Update the project and export TTF
  -V, --version
  -h, --help

For redraw and propose, use a character or U+E120. To name a group,
use its exact spelling or U+004F,U+039F. Use @name for a named icon.
Prefix literal: to keep an initial U+ or @ in a group.
Text samples are always literal.

Flags after inspect, proof, paths, preview or compare-text
  --direction auto|ltr|rtl         Set paragraph direction
  --language TAG                   Choose a language
  --axis TAG=VALUE                 Select a variable axis, e.g. wght=650
  --feature TAG=INTEGER            Select a feature, e.g. zero=1 or kern=0
Repeat for distinct tags. Inspect without flags for axes and available_features.
Use one horizontal label. The language (such as sr) applies to the whole label.";

fn read(path: &str) -> Result<Vec<u8>, String> {
    fs::read(path).map_err(|_| "cannot read input file".into())
}
fn label_options<'a>(mut args: &[&'a str]) -> Result<glyphry::label::Options<'a>, String> {
    use glyphry::label::Direction;
    let mut options = glyphry::label::Options::default();
    let mut has_direction = false;
    while let [flag, value, rest @ ..] = args {
        match *flag {
            "--direction" if !has_direction => {
                options.direction = match *value {
                    "ltr" => Some(Direction::Ltr),
                    "rtl" => Some(Direction::Rtl),
                    "auto" => None,
                    _ => return Err("expected direction auto, ltr or rtl".into()),
                };
                has_direction = true;
            }
            "--language" if options.language.is_none() => options.language = Some(value),
            "--axis" => {
                let (tag, coord) = value.split_once('=').ok_or("expected --axis TAG=VALUE")?;
                options.axes.push((
                    tag,
                    coord
                        .parse()
                        .map_err(|_| "expected a numeric design coordinate")?,
                ));
            }
            "--feature" => {
                let (tag, setting) = value
                    .split_once('=')
                    .ok_or("expected --feature TAG=INTEGER")?;
                options.features.push((
                    tag,
                    setting
                        .parse()
                        .map_err(|_| "expected a feature value from 0 to 255")?,
                ));
            }
            _ => return Err("invalid_arguments".into()),
        }
        args = rest;
    }
    if !args.is_empty() {
        return Err("invalid_arguments".into());
    }
    Ok(options)
}

fn sample_bytes(file: &str) -> Result<Vec<u8>, String> {
    if file != "-" {
        return read(file);
    }
    use std::io::Read;
    let mut data = Vec::new();
    std::io::stdin()
        .read_to_end(&mut data)
        .map_err(|_| "cannot read samples")?;
    Ok(data)
}

fn strokes(args: &[&str]) -> Result<Value, String> {
    let n = args.iter().take_while(|s| !s.starts_with("--")).count();
    if !(1..=6).contains(&n) {
        return Err("choose one to six fonts".into());
    }
    let (files, flags) = args.split_at(n);
    let (letters, proof) = match flags {
        ["--letters", letters] => (*letters, None),
        ["--letters", letters, "--proof", path] | ["--proof", path, "--letters", letters]
            if path.ends_with(".html") =>
        {
            (*letters, Some(Path::new(path)))
        }
        _ => return Err("choose --letters SDOH and optionally --proof NEW.html".into()),
    };
    let data = files
        .iter()
        .map(|s| read(s))
        .collect::<Result<Vec<_>, _>>()?;
    let fonts = data.iter().map(Vec::as_slice).collect::<Vec<_>>();
    let result = glyphry::compare::strokes::measure(&fonts, letters, proof.is_some())?;
    if let (Some(dest), Some(html)) = (proof, result.html) {
        sketch::save(dest, html.as_bytes(), false)?;
    }
    Ok(result.report)
}

fn distinguish(file: &str, args: &[&str]) -> Result<Value, String> {
    let (flags, extra) = args.as_chunks::<2>();
    if !extra.is_empty() {
        return Err("invalid_arguments".into());
    }
    let mut samples = None;
    let mut proof = None;
    let mut sizes = None;
    let mut layout = vec![];
    for &[key, value] in flags {
        if value.starts_with("--") {
            return Err("invalid_arguments".into());
        }
        match key {
            "--samples" if samples.is_none() => samples = Some(value),
            "--proof" if proof.is_none() => proof = Some(Path::new(value)),
            "--sizes" if sizes.is_none() => {
                sizes = Some(
                    value
                        .split(',')
                        .map(|n| {
                            n.parse::<u16>()
                                .map_err(|_| "choose comma-separated sizes in pixels")
                        })
                        .collect::<Result<Vec<_>, _>>()?,
                )
            }
            _ => layout.extend([key, value]),
        }
    }
    let options = label_options(&layout)?;
    if proof.is_some_and(|p| p.extension().is_none_or(|e| e != "html")) {
        return Err("choose a new HTML file".into());
    }
    let samples = sample_bytes(samples.ok_or("choose a --samples file with spelling pairs")?)?;
    let result = glyphry::compare::distinguish::inspect(
        &read(file)?,
        &samples,
        sizes.as_deref().unwrap_or(&[16, 24, 44]),
        options,
        proof.is_some(),
    )?;
    if let (Some(dest), Some(html)) = (proof, result.html) {
        sketch::save(dest, html.as_bytes(), false)?;
    }
    Ok(result.report)
}

fn audition(args: &[&str]) -> Result<Value, String> {
    use glyphry::compare::audition::{Frame, Options, framed};
    let mut frame = Frame::default();
    let files = args.iter().take_while(|s| !s.starts_with("--")).count();
    if !(1..=6).contains(&files) {
        return Err("choose one to six fonts".into());
    }
    let (input, flags) = args.split_at(files);
    let (flags, extra) = flags.as_chunks::<2>();
    if !extra.is_empty() {
        return Err("invalid_arguments".into());
    }
    let mut samples = None;
    let mut language = None;
    let mut rotation = None;
    let mut proof = None;
    let mut sizes = vec![];
    for &[key, value] in flags {
        if value.starts_with("--") {
            return Err("invalid_arguments".into());
        }
        match key {
            "--rotate" if rotation.is_none() => {
                rotation = Some(
                    value
                        .parse::<usize>()
                        .map_err(|_| "choose a zero-based rotation")?,
                )
            }
            "--match-height" if frame.match_height.is_none() => {
                frame.match_height = Some(
                    group(value)?
                        .parse::<char>()
                        .map_err(|_| "choose one height reference character")?,
                )
            }
            "--measure" if frame.measure.is_none() => {
                frame.measure = Some(
                    value
                        .parse::<u16>()
                        .map_err(|_| "choose a width in CSS pixels")?,
                )
            }
            "--samples" if samples.is_none() => samples = Some(sample_bytes(value)?),
            "--language" if language.is_none() => language = Some(value),
            "--proof" if proof.is_none() => proof = Some(Path::new(value)),
            "--sizes" if sizes.is_empty() => {
                sizes = value
                    .split(',')
                    .map(|n| {
                        n.parse::<u16>()
                            .map_err(|_| "choose comma-separated sizes in pixels")
                    })
                    .collect::<Result<_, _>>()?
            }
            _ => return Err("invalid_arguments".into()),
        }
    }
    let samples = samples.ok_or("choose a --samples file")?;
    let image = match proof {
        None => false,
        Some(p) if p.extension().is_some_and(|e| e == "html") => false,
        Some(p) if p.extension().is_some_and(|e| e == "png") => true,
        _ => return Err("choose a new HTML or PNG file".into()),
    };
    if rotation.is_some() && !image {
        return Err("use --rotate with a PNG transcription sheet".into());
    }
    let data = input
        .iter()
        .map(|path| read(path))
        .collect::<Result<Vec<_>, _>>()?;
    let fonts = data.iter().map(Vec::as_slice).collect::<Vec<_>>();
    if let Some(path) = proof.filter(|_| image) {
        if sizes.len() > 1 || frame.measure.is_some() {
            return Err("choose one PNG reading size and omit --measure".into());
        }
        let result = glyphry::compare::audition::image(
            &fonts,
            &samples,
            sizes.first().copied().unwrap_or(17),
            language,
            frame.match_height,
            rotation.unwrap_or(0),
        )?;
        sketch::save(path, &result.png, false)?;
        return Ok(result.report);
    }
    let result = framed(
        &fonts,
        &samples,
        Options {
            language,
            sizes: &sizes,
            page: proof.is_some(),
        },
        frame,
    )?;
    if let (Some(path), Some(html)) = (proof, result.html) {
        sketch::save(path, html.as_bytes(), false)?;
    }
    Ok(result.report)
}

fn save_html(dest: &str, html: &str) -> Result<Value, String> {
    use std::io::Write;
    fs::File::create_new(dest)
        .map_err(|_| "choose a new HTML path")?
        .write_all(html.as_bytes())
        .map_err(|_| "cannot write HTML")?;
    Ok(json!({"bytes":html.len(),"next":"Open the local HTML file and download a patch"}))
}

fn proof(
    bytes: &[u8],
    text: &str,
    dest: &str,
    options: glyphry::label::Options<'_>,
) -> Result<Value, String> {
    let (svg, report) = glyphry::proof::render(bytes, text, options)?;
    save_svg(dest, &svg)?;
    Ok(json!(report))
}

fn save_svg(dest: &str, svg: &str) -> Result<(), String> {
    use std::io::Write;
    fs::File::create_new(dest)
        .map_err(|_| "choose a new SVG path")?
        .write_all(svg.as_bytes())
        .map_err(|_| "cannot write SVG".into())
}

// Never silently turn U+E701 into six independent keyboard mappings.
fn group(value: &str) -> Result<String, String> {
    if let Some(value) = value.strip_prefix("literal:") {
        Ok(value.to_owned())
    } else if value.starts_with("U+") || value.starts_with("u+") {
        value.split(',').map(glyphry::parse_codepoint).collect()
    } else {
        Ok(value.to_owned())
    }
}

fn single(value: &str) -> Result<char, String> {
    group(value)?
        .parse()
        .map_err(|_| "expected a single character or a code such as U+E120".into())
}

fn selector(dir: &Path, value: &str) -> Result<String, String> {
    if let Some(name) = value.strip_prefix('@').filter(|s| !s.is_empty()) {
        return Ok(glyphry::outline::icons::resolve(dir, name)?.to_string());
    }
    group(value)
}

fn outline_proposal(dir: &Path, args: &[&str]) -> Result<Value, String> {
    use glyphry::outline::{self, Request};
    if let ["--icons", list] = args {
        return Ok(json!(outline::icons::propose(dir, Path::new(list))?));
    }
    let (mut args, values) = match args {
        [rest @ .., "--kern", file] => (rest, Some(read(file)?)),
        other => (other, None),
    };
    if let ["--advance", key, svg] = args {
        return Ok(json!(outline::propose_advance(
            dir,
            &group(key)?,
            &read(svg)?,
            values.as_deref(),
        )?));
    }
    if let ["--sheet", file, flags @ ..] = args {
        let mut flags = flags;
        let data = read(file)?;
        let svg = std::str::from_utf8(&data).map_err(|_| "expected UTF-8 SVG")?;
        let (mut previous, mut cutout, mut tabular) = (None, None, None);
        while !flags.is_empty() {
            flags = match flags {
                ["--from", old, rest @ ..] if previous.is_none() => {
                    previous = Some(read(old)?);
                    rest
                }
                ["--cutout", color, rest @ ..] if cutout.is_none() => {
                    cutout = Some(*color);
                    rest
                }
                ["--tabular", text, rest @ ..] if tabular.is_none() => {
                    tabular = Some(group(text)?);
                    rest
                }
                _ => return Err("expected --sheet DRAWINGS.svg with optional --from BEFORE.svg, --cutout COLOR, --tabular CHARS and --kern FILE at the end".into()),
            };
        }
        return Ok(json!(outline::sheet::propose(
            dir,
            svg,
            previous.as_deref(),
            cutout,
            tabular.as_deref(),
            values.as_deref()
        )?));
    }
    let mut inputs = Vec::new();
    let mut fixed = Vec::new();
    let mut shared = Vec::new();
    while !args.is_empty() {
        let (mode, key, file, rest) = match args {
            ["--share", existing, extra, rest @ ..] => {
                shared.push((group(existing)?, group(extra)?));
                args = rest;
                continue;
            }
            ["--tabular", chars, rest @ ..] => {
                fixed.push(group(chars)?);
                args = rest;
                continue;
            }
            [mode @ ("--detach" | "--add"), key, file, rest @ ..] => (*mode, *key, *file, rest),
            [key, file, rest @ ..] if !key.starts_with("--") => ("", *key, *file, rest),
            _ => return Err("expected GROUP NEW.svg, --add GROUP NEW.svg, --share GROUP NEW_CHARS or --detach CHAR NEW.svg, with optional --tabular CHARS and --kern FILE at the end".into())
        };
        let target = if mode.is_empty() {
            if key.starts_with('@')
                && key.len() > 1
                && outline::redraw(dir, '@').is_ok_and(|a| a.group == key)
            {
                if outline::icons::resolve(dir, &key[1..]).is_ok() {
                    return Err(format!(
                        "ambiguous {key}. Use literal:{key} for the group or the icon’s U+ code"
                    ));
                }
                key.to_owned()
            } else {
                selector(dir, key)?
            }
        } else {
            group(key)?
        };
        inputs.push((mode, target, read(file)?));
        args = rest;
    }
    let mut requests: Vec<_> = fixed.iter().map(|chars| Request::Tabular(chars)).collect();
    requests.extend(shared.iter().map(|(key, extra)| Request::Share(key, extra)));
    for (mode, key, svg) in &inputs {
        requests.push(match *mode {
            "--detach" => Request::Detach(
                key.parse().map_err(|_| "detach one character at a time")?,
                svg,
            ),
            "--add" => Request::Add(key, svg),
            _ => Request::Redraw(key, svg),
        });
    }
    let items = outline::propose_set(dir, &requests, values.as_deref())?;
    if let [single] = items.as_slice() {
        Ok(json!(single))
    } else {
        Ok(json!(items))
    }
}

fn init_canvas(dir: &str, family: &str, mut flags: &[&str]) -> Result<Value, String> {
    let mut page = glyphry::outline::Canvas::default();
    let mut seen = std::collections::BTreeSet::new();
    while let Some(key) = flags.first() {
        if !seen.insert(*key) {
            return Err(format!("give {key} only once"));
        }
        flags = match flags {
            ["--page", top, bottom, rest @ ..] => {
                page.top = top.parse().map_err(|_| "expected a whole page top")?;
                page.bottom = bottom.parse().map_err(|_| "expected a whole page bottom")?;
                rest
            }
            ["--ascent", value, rest @ ..] => {
                page.ascent = Some(value.parse().map_err(|_| "expected a positive ascent")?);
                rest
            }
            ["--space", value, rest @ ..] => {
                page.space = value
                    .parse()
                    .map_err(|_| "expected a positive space width")?;
                rest
            }
            ["--cap-height", value, rest @ ..] => {
                page.cap_height = value
                    .parse()
                    .map_err(|_| "expected a positive cap height")?;
                rest
            }
            _ => return Err("invalid_arguments".into()),
        }
    }
    page.init(Path::new(dir), family)
}

const SKILL: &str = include_str!("../skills/glyphry/SKILL.md");
const SKILL_VERSION: u8 = 1;

fn export_skill(parent: &Path) -> Result<Value, String> {
    let dir = parent.join("glyphry");
    fs::create_dir(&dir)
        .map_err(|_| "choose an existing skills directory without a glyphry entry")?;
    sketch::save(&dir.join("SKILL.md"), SKILL.as_bytes(), false)?;
    Ok(json!({"name":"glyphry","version":SKILL_VERSION,"bytes":SKILL.len(),"cli":VERSION}))
}

fn run(args: &[&str]) -> Result<Value, String> {
    match args {
        ["describe"] => Ok(json!({"protocol":1,"cli":VERSION,"sdk":glyphry::VERSION,
            "skill":{"name":"glyphry","version":SKILL_VERSION},
            "handoffs":glyphry::outline::handoff::FORMATS,
            "commands":["describe","doctor","guide","skill","show","audition","tally","strokes","distinguish","check","compare","compare-text","init","studio","proof","paths","redraw","build","pack","unpack","inspect","icons","sheet","sketch","board","prepare","propose","kern","spacing","optical","bearings","clearance","derive","accents","anchors","masters","ufo","weights","sizes","repeat","sweep","detail","attach","compose","preview","apply","web-plan","web","web-update","web-review","web-original","web-check"],
            "usage":HELP,"walkthrough":"glyphry guide","dependencies":"glyphry doctor"})),
        ["skill", parent] => export_skill(Path::new(parent)),
        ["doctor"] => Ok(glyphry::doctor()),
        ["init", dir, family, "--styles", list] => {
            let styles = list
                .split(',')
                .map(str::parse)
                .collect::<Result<Vec<_>, _>>()?;
            glyphry::family::init(Path::new(dir), family, &styles)
        }
        ["init", dir, family, "--from", font, notice] => {
            glyphry::repair::init(Path::new(dir), family, &read(font)?, &read(notice)?)
        }
        ["redraw", dir, "--repeat", letter, dest] => {
            let c = group(letter)?
                .parse::<char>()
                .map_err(|_| "expected a single repeat letter")?;
            let svg = glyphry::outline::repeat::original(Path::new(dir), c)?;
            save_svg(dest, &svg)?;
            Ok(json!({"file":dest,"bytes":svg.len(),"repeat":c}))
        }
        ["redraw", dir, "--sheet", dest] => {
            let (data, edits) = glyphry::outline::sheet::editable(Path::new(dir))?;
            save_svg(dest, &data)?;
            let next = if edits.independent.is_empty() && edits.outside_sheet.is_empty() {
                "Keep this file for --from and edit a separate copy"
            } else {
                "The raw sheet omits accepted drawings. Keep this project or pack a kit. Use this file for --from and edit a separate copy"
            };
            Ok(
                json!({"file":dest,"bytes":data.len(),"independent":edits.independent,"outside_sheet":edits.outside_sheet,"next":next}),
            )
        }
        ["redraw", dir, c, dest, flags @ ..] if matches!(flags, [] | ["--inkscape"]) => {
            let character = selector(Path::new(dir), c)?
                .parse::<char>()
                .map_err(|_| "expected a single character such as U+E120 or a name like @key")?;
            let guided = !flags.is_empty();
            if glyphry::outline::is_outline(Path::new(dir))? {
                if guided {
                    return Err(
                        "outline projects already contain the original SVG. Omit --inkscape".into(),
                    );
                }
                let page = glyphry::outline::redraw(Path::new(dir), character)?;
                save_svg(dest, &page.svg)?;
                return Ok(
                    json!({"file":dest,"character":character,"code":format!("U+{:04X}",character as u32),"group":page.group,"source":format!("art/{}",page.file),"width":page.width,"height":page.height,"baseline":page.baseline}),
                );
            }
            let page = glyphry::repair::redraw::export(Path::new(dir), character, guided)?;
            save_svg(dest, &page.svg)?;
            Ok(
                json!({"file":dest,"character":character,"width":page.width,"height":page.height,"baseline":page.baseline,"bounds":page.bounds,"inkscape":guided}),
            )
        }
        ["init", dir, family, "--outline", "--empty", flags @ ..] => {
            init_canvas(dir, family, flags)
        }
        ["init", dir, family, "--outline"] => glyphry::outline::init(Path::new(dir), family),
        ["init", dir, family] => glyphry::init(Path::new(dir), family),
        ["bearings", dir, svg, flags @ ..] => optical::fit(Path::new(dir), svg, flags),
        ["ufo", dir, dest] => glyphry::outline::export_ufo(Path::new(dir), Path::new(dest)),
        ["masters", first, args @ ..] => {
            use glyphry::outline::weights::review;
            let (args, dest) = match args {
                [rest @ .., "--proof", path] if !path.starts_with("--") => {
                    (rest, Some(Path::new(path)))
                }
                _ => (args, None),
            };
            if dest.is_some_and(|p| p.extension().is_none_or(|e| e != "html")) {
                return Err("choose a new HTML proof".into());
            }
            let html = dest.is_some();
            let result = match args {
                [other] if !other.starts_with("--") => {
                    review::projects(Path::new(first), Path::new(other), html)?
                }
                ["--sheets", a, b, opts @ ..] => {
                    let cutout = match opts {
                        [] => None,
                        ["--cutout", color] => Some(*color),
                        _ => return Err("invalid_arguments".into()),
                    };
                    let svg = |file: &str| {
                        String::from_utf8(read(file)?).map_err(|_| "expected UTF-8 SVG".to_owned())
                    };
                    review::sheets(Path::new(first), &svg(a)?, &svg(b)?, cutout, html)?
                }
                _ => return Err("invalid_arguments".into()),
            };
            if let (Some(path), Some(page)) = (dest, result.html) {
                sketch::save(path, page.as_bytes(), false)?;
            }
            Ok(result.report)
        }
        [
            command @ ("weights" | "sizes"),
            regular,
            bold,
            dest,
            flags @ ..,
        ] => {
            let mut rest = flags;
            let mut samples = None;
            let mut tnum = false;
            while !rest.is_empty() {
                match rest {
                    ["--samples", file, tail @ ..] if samples.is_none() => {
                        samples = Some(read(file)?);
                        rest = tail;
                    }
                    ["--tnum", tail @ ..] if !tnum => {
                        tnum = true;
                        rest = tail;
                    }
                    _ => return Err("invalid_arguments".into()),
                }
            }
            use glyphry::outline::weights;
            let export = if *command == "sizes" {
                weights::sizes
            } else {
                weights::export
            };
            export(
                Path::new(regular),
                Path::new(bold),
                Path::new(dest),
                samples.as_deref(),
                tnum,
            )
        }
        ["repeat", dir, flags @ ..] => {
            use glyphry::outline::repeat::{Edit, propose};
            let (flags, pending) = match flags {
                [rest @ .., "--review", file] => (rest, Some(read(file)?)),
                _ => (flags, None),
            };
            let mut edits = Vec::new();
            for item in flags.chunks(2) {
                edits.push(match item {
                    ["--remove", letter] => Edit::Remove {
                        remove: group(letter)?
                            .parse::<char>()
                            .map_err(|_| "expected a single repeat letter")?,
                    },
                    [letter, file] => Edit::Draw {
                        letter: group(letter)?
                            .parse::<char>()
                            .map_err(|_| "expected a single repeat letter")?,
                        svg: String::from_utf8(read(file)?).map_err(|_| "expected a UTF-8 SVG")?,
                    },
                    _ => return Err("invalid_arguments".into()),
                });
            }
            Ok(json!(propose(Path::new(dir), edits, pending.as_deref())?))
        }
        ["attach", dir, recipe, flags @ ..] => {
            let (samples, rest) = match (recipe, flags) {
                (&"--samples", [file, rest @ ..]) => (Some(sample_bytes(file)?), rest),
                (&"--samples", []) => return Err("invalid_arguments".into()),
                _ => (None, flags),
            };
            let patch = match rest {
                [] => None,
                ["--review", file] => Some(read(file)?),
                _ => return Err("invalid_arguments".into()),
            };
            if let Some(samples) = samples {
                return Ok(json!(glyphry::outline::attachment::inventory(
                    Path::new(dir),
                    &samples,
                    patch.as_deref()
                )?));
            }
            Ok(json!(glyphry::outline::attachment::propose(
                Path::new(dir),
                &read(recipe)?,
                patch.as_deref()
            )?))
        }
        ["audition", args @ ..] => audition(args),
        ["tally", report, args @ ..] => {
            let (files, samples) = match args {
                [files @ .., "--samples", file] => (files, Some(sample_bytes(file)?)),
                _ => (args, None),
            };
            if !(1..=256).contains(&files.len()) || files.iter().any(|f| f.starts_with("--")) {
                return Err("choose an audition report followed by 1 to 256 reviews".into());
            }
            let reviews = files
                .iter()
                .map(|f| read(f))
                .collect::<Result<Vec<_>, _>>()?;
            glyphry::compare::tally::tally(
                &read(report)?,
                &reviews.iter().map(Vec::as_slice).collect::<Vec<_>>(),
                samples.as_deref(),
            )
        }
        ["strokes", args @ ..] => strokes(args),
        ["distinguish", file, flags @ ..] => distinguish(file, flags),
        ["optical", dir, flags @ ..] => optical::run(Path::new(dir), flags),
        ["sweep", dir, dest, flags @ ..] => sketch::sweep(Path::new(dir), Path::new(dest), flags),
        ["detail", dir, flags @ ..] => sketch::detail(Path::new(dir), flags),
        ["sketch", dir, flags @ ..] => sketch::run(Path::new(dir), flags),
        ["board", dir, flags @ ..] => {
            let (args, proof, sheet) = match flags {
                [rest @ .., "--proof", path] if !path.starts_with("--") => (rest, Some(path), None),
                [rest @ .., "--sheet", path] if !path.starts_with("--") => {
                    (rest, None, Some((path, 10)))
                }
                [rest @ .., "--sheet", path, "--columns", n] if !path.starts_with("--") => (
                    rest,
                    None,
                    Some((
                        path,
                        n.parse().map_err(|_| "choose between 1 and 32 columns")?,
                    )),
                ),
                _ => (flags, None, None),
            };
            let (args, cutout) = match args {
                [rest @ .., "--cutout", color] => (rest, Some(*color)),
                _ => (args, None),
            };
            let data = match args {
                [] => None,
                [path] if !path.starts_with("--") => {
                    Some(String::from_utf8(read(path)?).map_err(|_| "expected UTF-8 SVG")?)
                }
                _ => return Err("invalid_arguments".into()),
            };
            let board = glyphry::outline::prepare::board(Path::new(dir), data.as_deref(), cutout)?;
            if let Some(path) = proof {
                save_html(path, &board.html)?;
            }
            if let Some((path, columns)) = sheet {
                save_svg(path, &board.arrange(columns)?)?;
            }
            Ok(board.report)
        }
        [mode @ ("icons" | "sheet"), dir, args @ ..] => {
            let (args, dest) = match args {
                [rest @ .., "--proof", path] => (rest, Some(path)),
                _ => (args, None),
            };
            let (args, samples) = match args {
                [rest @ .., "--samples", file] if *mode == "sheet" => {
                    (rest, Some(sample_bytes(file)?))
                }
                _ => (args, None),
            };
            let data = match args {
                [] => None,
                [path] if !path.starts_with("--") => Some(read(path)?),
                _ => return Err("invalid_arguments".into()),
            };
            let specimen = if *mode == "sheet" {
                glyphry::outline::sheet::review(
                    Path::new(dir),
                    data.as_deref(),
                    samples.as_deref(),
                )?
            } else {
                glyphry::outline::icons::review(Path::new(dir), data.as_deref())?
            };
            if let Some(path) = dest {
                save_html(path, &specimen.html)?;
            }
            Ok(specimen.report)
        }
        ["clearance", dir, args @ ..] => {
            use glyphry::outline::spacing::clearance;
            let (args, dest) = match args {
                [rest @ .., "--proof", path] if !path.starts_with("--") => (rest, Some(path)),
                other => (other, None),
            };
            let (patch, args) = match args {
                [path, rest @ ..] if !path.starts_with("--") => (Some(read(path)?), rest),
                _ => (None, args),
            };
            let patch = patch.as_deref();
            let dir = Path::new(dir);
            let (args, min_gap) = match args {
                [rest @ .., "--min-gap", n] => (
                    rest,
                    n.parse()
                        .map_err(|_| "choose a minimum gap from 0 to 65535")?,
                ),
                rest => (rest, 0),
            };
            if dir.is_file() && patch.is_none() {
                let samples = match args {
                    ["--samples", file] => Some(sample_bytes(file)?),
                    ["--all-pairs"] => None,
                    _ => return Err("choose --samples or --all-pairs for a variable font".into()),
                };
                let bytes = fs::read(dir).map_err(|_| "cannot read variable font")?;
                let report = if let Some(path) = dest {
                    let (report, html) =
                        clearance::axis::proof(&bytes, min_gap, samples.as_deref())?;
                    save_html(path, &html)?;
                    report
                } else {
                    clearance::axis::scan(&bytes, min_gap, samples.as_deref())?
                };
                return Ok(json!(report));
            }
            let result = match args {
                ["--samples", file] => {
                    let data = sample_bytes(file)?;
                    let labels = clearance::Labels {
                        samples: &data,
                        min_gap,
                    };
                    if let Some(path) = dest {
                        let (report, svg) = labels.proof(dir, patch)?;
                        save_svg(path, &svg)?;
                        report
                    } else {
                        labels.check(dir, patch)?
                    }
                }
                [scan @ ("--kerned" | "--all-pairs")] => {
                    let scope = if *scan == "--kerned" {
                        clearance::Pairs::Kerned
                    } else {
                        clearance::Pairs::All
                    };
                    if let Some(path) = dest {
                        let (report, svg) = scope.proof(dir, min_gap, patch)?;
                        save_svg(path, &svg)?;
                        report
                    } else {
                        scope.check(dir, min_gap, patch)?
                    }
                }
                _ => return Err("invalid_arguments".into()),
            };
            Ok(json!(result))
        }
        ["spacing", dir, flags @ .., dest] if !dest.starts_with("--") => {
            use glyphry::outline::spacing;
            let (patch, samples) = match flags {
                [rest @ .., "--samples", file] => (rest, Some(sample_bytes(file)?)),
                _ => (flags, None),
            };
            let dir = Path::new(dir);
            let page = match patch {
                [] => spacing::page(dir, samples.as_deref())?,
                [file] if !file.starts_with("--") => {
                    spacing::review(dir, samples.as_deref(), &read(file)?)?
                }
                _ => return Err("invalid_arguments".into()),
            };
            save_html(dest, &page)
        }
        ["studio", dir, files @ .., dest] => {
            let path = Path::new(dir);
            let html = match files {
                [] => glyphry::studio::page(path)?,
                ["--cuts", recipe] => glyphry::studio::with_rules(path, &read(recipe)?)?,
                [patch] if *patch != "--cuts" => glyphry::studio::review(path, &read(patch)?)?,
                _ => return Err("invalid_arguments".into()),
            };
            save_html(dest, &html)
        }
        ["proof", font, text, dest, flags @ ..] => {
            let options = label_options(flags)?;
            proof(&read(font)?, text, dest, options)
        }
        ["pack", dir, flags @ .., dest] if !dest.starts_with("--") && !dir.starts_with("--") => {
            use glyphry::outline::handoff::{self, Axis};
            use std::io::Write;
            let (pair, flags) = match flags {
                [mode @ ("--weights" | "--sizes"), end, rest @ ..] if !end.starts_with("--") => {
                    let axis = if *mode == "--weights" {
                        Axis::Weight
                    } else {
                        Axis::OpticalSize
                    };
                    (Some((axis, Path::new(end))), rest)
                }
                _ => (None, flags),
            };
            for (i, flag) in flags.iter().enumerate() {
                if flags[..i].contains(flag)
                    || !(matches!(*flag, "--with-lint" | "--source")
                        || *flag == "--tnum" && pair.is_some())
                {
                    return Err("invalid_arguments".into());
                }
            }
            let policy = flags.contains(&"--with-lint");
            let package = if let Some((axis, end)) = pair {
                handoff::pack_family(Path::new(dir), end, axis, flags.contains(&"--tnum"), policy)?
            } else if policy {
                handoff::pack_with_lint(Path::new(dir))?
            } else {
                handoff::pack(Path::new(dir))?
            };
            let contents = if !flags.contains(&"--source") {
                &package.html
            } else {
                &package.json
            };
            fs::File::create_new(dest)
                .map_err(|_| "choose a new handoff path")?
                .write_all(contents.as_bytes())
                .map_err(|_| "cannot write handoff")?;
            let mut report = package.report;
            report["bytes"] = json!(contents.len());
            Ok(report)
        }
        ["unpack", file, dir, flags @ ..] if matches!(flags, [] | ["--with-lint"]) => {
            use glyphry::outline::handoff;
            if !fs::metadata(file).is_ok_and(|m| m.is_file() && m.len() <= 64 * 1024 * 1024) {
                return Err("expected a handoff file up to 64 MiB".into());
            }
            if flags.is_empty() {
                handoff::unpack(&read(file)?, Path::new(dir))
            } else {
                handoff::unpack_with_lint(&read(file)?, Path::new(dir))
            }
        }
        ["build", dir] => glyphry::build(Path::new(dir)),
        ["web-review", dir, terms, flags @ ..] => {
            let (bold, tnum) = match flags {
                [] => (None, false),
                ["--bold", other] => (Some(Path::new(other)), false),
                ["--bold", other, "--tnum"] => (Some(Path::new(other)), true),
                _ => return Err("invalid_arguments".into()),
            };
            glyphry::web::original::review(Path::new(dir), bold, tnum, &read(terms)?)
        }
        ["web-original", dir, approval, dest, flags @ ..] => {
            let bold = match flags {
                [] => None,
                ["--bold", other] => Some(Path::new(other)),
                _ => return Err("invalid_arguments".into()),
            };
            glyphry::web::original::export(Path::new(dir), bold, &read(approval)?, Path::new(dest))
        }
        ["web-check", kit, "--approval", file] => {
            glyphry::web::original::verify(Path::new(kit), Some(&read(file)?))
        }
        ["web-check", kit] => glyphry::web::original::check(Path::new(kit)),
        ["web-update", recipe, project, chars, dest] => glyphry::web::update(
            Path::new(recipe),
            Path::new(project),
            chars,
            Path::new(dest),
        ),
        ["web-plan", recipe] => glyphry::web::plan(Path::new(recipe)),
        ["web", recipe, dest] => glyphry::web::export(Path::new(recipe), Path::new(dest)),
        ["check", old, new, plan, "--samples", file, rest @ ..] => {
            use glyphry::compare::review;
            let samples = glyphry::label::sample_texts(&sample_bytes(file)?)?;
            let (a, b, expected) = (read(old)?, read(new)?, read(plan)?);
            let (settings, path) = match rest {
                [settings @ .., "--proof", dest] => {
                    let path = Path::new(dest);
                    if path.extension().is_none_or(|e| e != "html") {
                        return Err("choose a new HTML file with --proof after --samples".into());
                    }
                    (settings, Some(path))
                }
                settings => (settings, None),
            };
            let (result, page) = review::run(
                &a,
                &b,
                &expected,
                &samples,
                label_options(settings)?,
                path.is_some(),
            )?;
            if let (Some(dest), Some(html)) = (path, page) {
                sketch::save(dest, html.as_bytes(), false)?;
            }
            Ok(json!(result))
        }
        ["compare", old, new, rest @ ..] if rest.len() <= 1 => {
            let report = glyphry::compare::fonts(&read(old)?, &read(new)?)?;
            let mut value = json!(report);
            if let [expected] = rest {
                let allowed: glyphry::compare::Changes =
                    serde_json::from_slice(&read(expected)?)
                        .map_err(|_| "expected JSON arrays of individual characters")?;
                value["matches"] = json!(allowed == report.changes);
            }
            Ok(value)
        }
        ["compare-text", old, new, args @ ..] => {
            let (labels, flags) = match args {
                ["--samples", file, flags @ ..] => {
                    let data = sample_bytes(file)?;
                    let labels = glyphry::label::sample_texts(&data)?;
                    (labels, flags)
                }
                [] | ["--samples"] => return Err("invalid_arguments".into()),
                [text, flags @ ..] => (vec![text.to_string()], flags),
            };
            let options = label_options(flags)?;
            Ok(json!(glyphry::compare::placement(
                &read(old)?,
                &read(new)?,
                &labels,
                options
            )?))
        }
        ["paths", font, text, flags @ ..] => {
            let options = label_options(flags)?;
            Ok(json!(glyphry::label::paths(&read(font)?, text, options)?))
        }
        ["inspect", font, "--samples", file, flags @ ..] => {
            let (settings, extra) = flags.as_chunks::<2>();
            if !extra.is_empty() {
                return Err("invalid_arguments".into());
            }
            let mut proof = None;
            let mut layout = Vec::new();
            for &[key, value] in settings {
                if key == "--proof" {
                    if proof.is_some() || !value.ends_with(".html") || value.starts_with("--") {
                        return Err("choose one new HTML proof".into());
                    }
                    proof = Some(Path::new(value));
                } else {
                    layout.extend([key, value]);
                }
            }
            let options = label_options(&layout)?;
            let font = read(font)?;
            let data = sample_bytes(file)?;
            if let Some(dest) = proof {
                let (report, html) = glyphry::label::batch::proof(&font, &data, options)?;
                sketch::save(dest, html.as_bytes(), false)?;
                Ok(json!(report))
            } else {
                Ok(json!(glyphry::label::batch::inspect(
                    &font, &data, options
                )?))
            }
        }
        ["inspect", font, text, flags @ ..] => {
            let options = label_options(flags)?;
            Ok(json!(glyphry::label::inspect(&read(font)?, text, options)?))
        }
        ["derive", dir, rules, changes] => Ok(json!(glyphry::family::derive(
            Path::new(dir),
            &read(rules)?,
            &read(changes)?
        )?)),
        ["prepare", dir, dest, inputs @ ..] if !inputs.is_empty() => {
            use glyphry::outline::prepare::{Strokes, stage, stage_united};
            let (dir, dest) = (Path::new(dir), Path::new(dest));
            let count = inputs.iter().take_while(|s| !s.starts_with("--")).count();
            let (files, flags) = inputs.split_at(count);
            match flags {
                [] => stage(dir, dest, files, Strokes::Reject),
                ["--inkscape"] => stage(dir, dest, files, Strokes::Inkscape),
                ["--unite"] => stage_united(dir, dest, files, None),
                ["--unite", "--cutout", color] => stage_united(dir, dest, files, Some(color)),
                _ => Err(
                    "after the SVG files, use --inkscape or --unite with optional --cutout COLOR"
                        .into(),
                ),
            }
        }
        ["kern", dir, "--recipe"] => Ok(json!(glyphry::outline::spacing::recipe(Path::new(dir))?)),
        ["kern", dir, file] => Ok(json!(glyphry::outline::spacing::propose(
            Path::new(dir),
            &read(file)?
        )?)),
        ["propose", dir, args @ ..]
            if args.len() >= 2 && glyphry::outline::is_outline(Path::new(dir))? =>
        {
            outline_proposal(Path::new(dir), args)
        }
        ["propose", dir, pairs @ ..]
            if pairs.len() >= 2 && glyphry::repair::is_repair(Path::new(dir))? =>
        {
            let (changes, left) = pairs.as_chunks::<2>();
            if !left.is_empty() {
                return Err("expected a character and an SVG filename for each revision".into());
            }
            let edits = changes
                .iter()
                .map(|&[key, file]| Ok((single(key)?, read(file)?)))
                .collect::<Result<Vec<_>, String>>()?;
            Ok(json!(glyphry::repair::redraw::propose(
                Path::new(dir),
                &edits
            )?))
        }
        ["propose", dir, c, file] => Ok(json!(glyphry::propose(
            Path::new(dir),
            single(c)?,
            &read(file)?
        )?)),
        ["propose", dir, file] if glyphry::family::is_family(Path::new(dir))? => Ok(json!(
            glyphry::family::propose(Path::new(dir), &read(file)?)?
        )),
        ["propose", dir, file] => Ok(json!(glyphry::revision::propose(
            Path::new(dir),
            &read(file)?
        )?)),
        ["anchors", dir, text] => Ok(json!(glyphry::repair::anchors::plan(Path::new(dir), text)?)),
        ["accents", dir, text] => Ok(json!(glyphry::marks::plan(Path::new(dir), text)?)),
        ["compose", dir, file, last @ ..] if last.len() <= 1 => {
            let reference = last.first().map(|name| read(name)).transpose()?;
            Ok(json!(glyphry::marks::compose(
                Path::new(dir),
                &read(file)?,
                reference.as_deref()
            )?))
        }
        ["preview", dir, file, "--fonts", dest] => {
            glyphry::revision::preview_fonts(Path::new(dir), &read(file)?, Path::new(dest))
        }
        ["preview", dir, file, text, dest, flags @ ..] => {
            let options = label_options(flags)?;
            if glyphry::family::is_family(Path::new(dir))? {
                let preview = glyphry::family::preview(Path::new(dir), &read(file)?)?;
                let (svg, report) = preview.proof(text, options)?;
                save_svg(dest, &svg)?;
                return Ok(report);
            }
            let preview = glyphry::revision::preview(Path::new(dir), &read(file)?)?;
            let mut report = preview.report();
            report["sample"] = proof(&preview.font, text, dest, options)?;
            Ok(report)
        }
        ["apply", dir, file] => glyphry::apply(Path::new(dir), &read(file)?),
        _ => Err("invalid_arguments".into()),
    }
}
fn command_help(name: &str) -> Option<String> {
    let usage: Vec<_> = HELP
        .lines()
        .filter(|s| s.split_whitespace().next() == Some(name))
        .map(str::trim)
        .collect();
    if usage.is_empty() || name.starts_with('-') {
        return None;
    }
    let topic = match name {
        "skill" => "# Take the agent skill",
        "web-review" | "web-original" | "web-check" => "# Original web kit",
        "web-plan" | "web" | "web-update" => "# Web kit",
        "inspect" | "proof" => "# Reports",
        "kern" | "spacing" => "# Adjust pairs",
        "clearance" => "# Measure the gap",
        "paths" => "# Set a label in your own illustration",
        "icons" => "# Name an icon",
        "pack" | "unpack" => "# Hand off an outline",
        "bearings" => "# Set sidebearings",
        "ufo" => "# Edit a static UFO",
        "masters" | "sizes" | "weights" => "# Interpolate a family",
        "sweep" => "# Compare several SVG edits",
        "detail" => "# Check detail at use size",
        "repeat" => "# Give repeated letters alternatives",
        "attach" => "# Place combining marks",
        "audition" | "tally" => "# Run a reading trial",
        "strokes" => "# Compare stroke widths",
        "distinguish" => "# Compare lookalikes",
        "optical" => "# Optical spacing",
        "sketch" => "# Sketch a sheet",
        "board" | "sheet" => "# Draw a sheet",
        "prepare" => "# Draw smooth letters",
        "check" => "# Check a revision",
        "compare" | "compare-text" => "# Check two exports",
        "anchors" => "# Attach an existing mark",
        "redraw" => "# Redraw a licensed letter",
        "derive" => "# Derive related styles",
        "compose" | "accents" => "# Share accents",
        "preview" | "apply" | "propose" => "# Review a group",
        _ => "# From a blank grid",
    };
    let mut message = format!("Usage: glyphry {}", usage.join("\n       glyphry "));
    let guide = include_str!("guide.md");
    let text = guide
        .split("\n\n# ")
        .map(|s| s.trim_start_matches("# "))
        .find(|s| s.starts_with(topic.trim_start_matches("# ")))
        .unwrap_or("See glyphry guide.");
    message.push_str(&format!("\n\n{text}"));
    if matches!(
        name,
        "init" | "studio" | "build" | "propose" | "preview" | "apply"
    ) && let Some(family) = guide
        .split("\n\n# ")
        .find(|s| s.starts_with("Draw a family"))
    {
        message.push_str(&format!("\n\n{family}"));
    }
    if matches!(
        name,
        "init" | "build" | "propose" | "preview" | "apply" | "redraw"
    ) && let Some(outline) = guide
        .split("\n\n# ")
        .find(|s| s.starts_with("Draw smooth letters"))
    {
        message.push_str(&format!("\n\n{outline}"));
    }
    if matches!(name, "init" | "build" | "propose" | "preview" | "apply")
        && let Some(repair) = guide
            .split("\n\n# ")
            .find(|s| s.starts_with("Redraw a licensed letter"))
    {
        message.push_str(&format!("\n\n{repair}"));
    }
    Some(message)
}

fn emit(args: &[&str], mut out: impl std::io::Write) -> std::io::Result<ExitCode> {
    match args {
        ["--version" | "-V"] => writeln!(out, "glyphry {VERSION}")?,
        ["guide"] => write!(out, "{}", include_str!("guide.md"))?,
        ["--help" | "-h"] => writeln!(out, "{HELP}")?,
        [name, "--help" | "-h"]
        | ["help", name]
        | [
            name @ ("propose" | "spacing" | "clearance" | "studio" | "icons" | "sheet" | "board"
            | "sketch" | "optical" | "bearings" | "pack" | "unpack"),
            _,
            "--help" | "-h",
        ] if let Some(message) = command_help(name) => writeln!(out, "{message}")?,
        ["show", dir, text] => match glyphry::grid::terminal(Path::new(dir), text) {
            Ok(lines) => writeln!(out, "{lines}")?,
            Err(e) => return Ok(diagnostic(&e, "glyphry guide")),
        },
        _ => match run(args) {
            Ok(v) => {
                if matches!(args.first(), Some(&"accents" | &"anchors")) {
                    writeln!(out, "{v:#}")?;
                } else {
                    writeln!(out, "{v}")?;
                }
                if v.get("matches") == Some(&Value::Bool(false))
                    || (args.first() == Some(&"sketch")
                        && (v["complete"] == false || v["lint"]["blocked"] == true))
                {
                    return Ok(ExitCode::FAILURE);
                }
            }
            Err(e) => return Ok(diagnostic(&e, "glyphry --help")),
        },
    }
    Ok(ExitCode::SUCCESS)
}

fn diagnostic(message: &str, hint: &str) -> ExitCode {
    use std::io::Write;
    let _ = writeln!(
        std::io::stderr(),
        "{}",
        json!({"protocol":1,"error":message,"hint":hint})
    );
    ExitCode::from(if message == "invalid_arguments" { 2 } else { 1 })
}

fn main() -> ExitCode {
    let raw: Vec<_> = env::args_os().skip(1).collect();
    let args: Vec<_> = raw.iter().map(|a| a.to_str().unwrap_or("")).collect();
    // A reader such as head can stop consuming a long JSON report at any
    // time. A closed pipe is normal. Other I/O errors still fail the command.
    let mut out = std::io::BufWriter::new(std::io::stdout().lock());
    match emit(&args, &mut out).and_then(|status| std::io::Write::flush(&mut out).map(|_| status)) {
        Ok(status) => status,
        Err(e) if e.kind() == std::io::ErrorKind::BrokenPipe => ExitCode::SUCCESS,
        Err(_) => diagnostic("cannot write output", "check the output destination"),
    }
}
