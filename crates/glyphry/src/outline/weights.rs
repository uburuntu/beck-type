//! Two compatible, independently editable outline masters. The UFOs are a
//! one-way fork. The original projects remain authoritative for subsequent runs.
use super::{Drawing, Source, compile_drawings, contours, paths, source::Design};
use crate::{Project, digest, label, project, python, read, write};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

mod align;
mod check;
mod classes;
mod motion;
mod proof;
pub mod review;

type Check<T> = Result<T, String>;
const CUTS: [(u16, &str); 4] = [
    (400, "Regular"),
    (500, "Medium"),
    (600, "Semibold"),
    (700, "Bold"),
];
pub(crate) const TEST: [u16; 7] = [400, 475, 500, 550, 600, 625, 700];
const SIZES: [(u16, &str); 4] = [
    (12, "Text"),
    (24, "Subhead"),
    (48, "Headline"),
    (72, "Display"),
];
const SIZE_TEST: [u16; 7] = [12, 24, 27, 42, 48, 57, 72];

#[derive(Clone, Copy)]
pub(super) struct Range {
    tag: [u8; 4],
    pub(super) cuts: [(u16, &'static str); 4],
    pub(super) test: [u16; 7],
}
pub(super) const WEIGHT: Range = Range {
    tag: *b"wght",
    cuts: CUTS,
    test: TEST,
};
pub(super) const OPTICAL: Range = Range {
    tag: *b"opsz",
    cuts: SIZES,
    test: SIZE_TEST,
};

// Source packages pin stages which change the resulting font bytes.
#[derive(Clone, Copy)]
pub(super) struct Strategy {
    pub recovering: bool,
    pub geometric: bool,
    pub shared_kerning: bool,
}
pub(super) const CURRENT: Strategy = Strategy {
    recovering: false,
    geometric: true,
    shared_kerning: true,
};

const DIGITS: &str = "0123456789";

struct Master<'a> {
    dir: &'a Path,
    p: Project,
    src: Source,
    art: BTreeMap<char, Drawing>,
}
impl<'a> Master<'a> {
    fn load(dir: &'a Path) -> Check<Self> {
        let p = project(dir)?;
        let src = Source::load(dir, &p)?;
        let art = src.drawings()?;
        Ok(Self { dir, p, src, art })
    }

    fn design(&self) -> &Design {
        &self.src.design
    }

    fn pairs(&self) -> BTreeMap<&str, i16> {
        self.design()
            .kern
            .iter()
            .flat_map(|k| k.0.iter().map(|(p, v)| (p.as_str(), *v)))
            .collect()
    }

    fn data(&self) -> Value {
        json!([self.pairs(), self.design().attachments])
    }

    fn stage(&self, root: &Path, style: &str) -> Check<()> {
        let bytes = compile_drawings(&self.p, self.design(), &self.art)?;
        write(root, &format!("input-{style}.ttf"), &bytes)
    }
}

/// Stage a conventional single-master fork alongside the verified TTF.
/// The independent UFO uses compiled quadratic contours, without SVG construction.
pub fn export_ufo(dir: &Path, dest: &Path) -> Check<Value> {
    let m = Master::load(dir)?;
    let mut result = Value::Null;
    crate::start_project(dest, &m.p.family, |root| {
        let notice = m.p.notice_name();
        let rights = read(dir, notice)?;
        if digest(&rights) != m.p.notice_sha256 {
            return Err("rights changed during UFO export".into());
        }
        let bytes = compile_drawings(&m.p, m.design(), &m.art)?;
        write(root, notice, &rights)?;
        write(root, "Original.ttf", &bytes)?;
        let repeats: Vec<_> = m.design().repeats.iter().flat_map(|r| r.0.keys()).collect();
        let input = json!({
            "root":root.to_str().ok_or("use a UTF-8 destination")?,
            "family":m.p.family, "master":m.data(), "repeats":repeats,"compositions":m.design().substitutions()
        });
        let error = python(
            include_str!("weights/build.py"),
            &serde_json::to_vec(&input).unwrap(),
        )?;
        if !error.is_empty() {
            return Err(format!(
                "FontTools could not write the UFO. {}",
                crate::parse::<String>(&error, "UFO report")?
            ));
        }
        result = json!({"family":m.p.family, "draft":m.p.draft, "notice":notice,
            "source_sha256":m.src.fingerprint, "mapping_count":m.art.len(),
            "pairs":m.pairs().len(), "anchors":m.design().attachments.len(),
            "repeats":repeats.len(), "sha256":{"Original.ttf":digest(&bytes)},
            "editable_fork":"Regular.ufo"});
        write(
            root,
            "report.json",
            &serde_json::to_vec_pretty(&result).unwrap(),
        )?;
        write(root, "README.md", include_bytes!("weights/UFO.md"))?;
        m.src.confirm(dir, &m.p)?;
        Ok("Open Regular.ufo")
    })?;
    Ok(result)
}

// One master may need no adjustment at all. Supply the implicit zero
// only to the staging compiler, after validating both complete projects.
// This keeps GPOS, the Designspace fork and the cut checks on the same
// pair set. The projects still forbid explicit zero entries.
fn stage_pairs(a: &mut Master<'_>, b: &mut Master<'_>) -> Option<Value> {
    use crate::document::Unique;

    let fill = |dest: &mut Master<'_>, other: &Master<'_>| {
        let mut added = Vec::new();
        for pair in other.pairs().into_keys() {
            let map = dest
                .src
                .design
                .kern
                .get_or_insert_with(|| Unique(BTreeMap::new()));
            if !map.0.contains_key(pair) {
                map.0.insert(pair.to_owned(), 0);
                added.push(pair.to_owned());
            }
        }
        added
    };
    let first = fill(a, b);
    let second = fill(b, a);
    (!first.is_empty() || !second.is_empty()).then(|| json!({"first":first, "second":second}))
}

fn compatible(a: &Master<'_>, b: &Master<'_>, tnum: bool, range: Range) -> Check<()> {
    let (first, last) = (range.cuts[0].1, range.cuts[3].1);
    let (p, q) = (&a.p, &b.p);
    if p.family != q.family
        || p.copyright != q.copyright
        || p.notice_sha256 != q.notice_sha256
        || p.draft != q.draft
    {
        return Err("use the same family, copyright and rights record on both masters".into());
    }
    if p.tabular.chars().collect::<BTreeSet<_>>() != q.tabular.chars().collect() {
        return Err("match the tabular groups on both masters".into());
    }
    let (x, y) = (a.design(), b.design());
    if x.page != y.page
        || x.ascent != y.ascent
        || x.descent() != y.descent()
        || x.cap_height != y.cap_height
    {
        return Err("match page, baseline, cap height, ascent and descent on both masters".into());
    }
    if [x, y]
        .iter()
        .any(|d| d.repeats.as_ref().is_some_and(|r| !r.0.is_empty()))
    {
        return Err("use a static export for contextual repeat drawings".into());
    }
    let (left, right) = (x.substitutions(), y.substitutions());
    for (pairs, other, missing) in [(&left, &right, last), (&right, &left, first)] {
        if let Some((raw, target)) = pairs.iter().find(|(key, _)| !other.contains_key(*key)) {
            let codes = raw
                .chars()
                .map(|c| format!("U+{:04X}", c as u32))
                .collect::<Vec<_>>()
                .join(" ");
            return Err(format!(
                "match canonical compositions on both masters. {missing} needs {codes} for U+{:04X}",
                *target as u32
            ));
        }
    }
    if x.icons.is_some() || y.icons.is_some() {
        return Err("named icons cannot be preserved in this family export".into());
    }
    if x.attachments
        .iter()
        .map(|r| (r.on, r.mark))
        .ne(y.attachments.iter().map(|r| (r.on, r.mark)))
    {
        return Err("match the hosts, marks and position order on both masters".into());
    }
    let mut issues = Vec::new();
    for &c in a.art.keys().chain(b.art.keys()).collect::<BTreeSet<_>>() {
        let issue = match (a.art.get(&c), b.art.get(&c)) {
            (None, _) => Some(format!("missing in {first}")),
            (_, None) => Some(format!("missing in {last}")),
            (Some(l), Some(r)) if !c.is_whitespace() => mismatch(l, r),
            _ => None,
        };
        if let Some(problem) = issue {
            issues.push(format!("{c} U+{:04X} {problem}", c as u32));
        }
    }
    if tnum && (a.art.len() > 65524 || !DIGITS.chars().all(|c| a.art.contains_key(&c))) {
        issues.push("tnum needs all ten digits and room for ten alternates".into());
    }
    if !issues.is_empty() {
        return Err(format!(
            "{} master differences. Match contour order, start points and commands. {}",
            issues.len(),
            issues[..issues.len().min(20)].join(". ")
        ));
    }
    if a.art.iter().all(|(c, l)| l.paths == b.art[c].paths) {
        return Err(format!(
            "draw different {first} and {last} masters before interpolating"
        ));
    }
    Ok(())
}

fn mismatch(l: &Drawing, r: &Drawing) -> Option<String> {
    if l.contours.len() != r.contours.len() {
        return Some(format!(
            "{} vs {} contours",
            l.contours.len(),
            r.contours.len()
        ));
    }
    for (i, (a, b)) in l.contours.iter().zip(&r.contours).enumerate() {
        let lengths = |ops: &Vec<Vec<[i16; 2]>>| ops.iter().map(Vec::len).collect::<Vec<_>>();
        if lengths(a) != lengths(b) {
            let j = a
                .iter()
                .zip(b)
                .take_while(|(x, y)| x.len() == y.len())
                .count();
            return Some(format!(
                "contour {} differs at command {} ({} vs {} commands)",
                i + 1,
                j + 1,
                a.len(),
                b.len()
            ));
        }
    }
    if contours::validate(&l.paths, false) != contours::validate(&r.paths, false) {
        return Some("different contour nesting or direction".into());
    }
    None
}

/// Build a new private directory containing four static cuts, a variable
/// font, an offline weight slider, UFO masters, Designspace and the notice.
/// With `tnum`, generate centered tabular alternates for the ASCII digits.
pub fn export(
    regular: &Path,
    bold: &Path,
    dest: &Path,
    samples: Option<&[u8]>,
    tnum: bool,
) -> Check<Value> {
    interpolate(regular, bold, dest, samples, tnum, WEIGHT, CURRENT)
}

/// Build a continuous optical size axis and four fixed optical sizes.
/// The first drawing is the default text cut at 12 points.
pub fn sizes(
    text: &Path,
    display: &Path,
    dest: &Path,
    samples: Option<&[u8]>,
    tnum: bool,
) -> Check<Value> {
    interpolate(text, display, dest, samples, tnum, OPTICAL, CURRENT)
}

pub(super) fn interpolate(
    start: &Path,
    end: &Path,
    dest: &Path,
    samples: Option<&[u8]>,
    tnum: bool,
    range: Range,
    strategy: Strategy,
) -> Check<Value> {
    let (first, last) = (range.cuts[0].1, range.cuts[3].1);
    let axis = std::str::from_utf8(&range.tag).unwrap();
    let mut a = Master::load(start).map_err(|e| format!("{first}: {e}"))?;
    let mut b = Master::load(end).map_err(|e| format!("{last}: {e}"))?;
    let alignment = align::drawings(&mut a.art, &mut b.art, strategy.geometric);
    compatible(&a, &b, tnum, range)?;
    let mut warning = None;
    for (&c, start) in &a.art {
        if c.is_whitespace() {
            continue;
        }
        if let Err(problem) = motion::check(start, &b.art[&c], a.design().page.baseline) {
            let at = problem
                .percent()
                .map(|p| {
                    let min = f64::from(range.cuts[0].0);
                    let max = f64::from(range.cuts[3].0);
                    format!(" {value}", value = min + (max - min) * p / 100.)
                })
                .unwrap_or_default();
            let message = format!(
                "{axis}{at}: {c} U+{:04X} {}. Check the intermediate shape with glyphry masters",
                c as u32,
                problem.description()
            );
            if strategy.recovering {
                warning = Some(message);
                break;
            }
            return Err(message);
        }
    }
    let zeros = stage_pairs(&mut a, &mut b);
    let classes = if strategy.shared_kerning {
        classes::Classes::shared(a.pairs(), b.pairs())
    } else {
        None
    };
    let labels = proof::labels(&a, samples)?;
    let mut result = Value::Null;
    crate::start_project(dest, &a.p.family, |root| {
        let notice = a.p.notice_name();
        let rights = read(start, notice)?;
        if digest(&rights) != a.p.notice_sha256 {
            return Err("rights changed during family export".into());
        }
        write(root, notice, &rights)?;
        a.stage(root, first)?;
        b.stage(root, last)?;
        let input = serde_json::to_vec(&(
            root.to_str().ok_or("use a UTF-8 destination")?,
            &a.p.family,
            axis,
            range.cuts,
            [a.data(), b.data()],
            tnum,
            a.design().substitutions(),
            &classes,
        ))
        .unwrap();
        let error = python(include_str!("weights/build.py"), &input)?;
        if !error.is_empty() {
            return Err(format!(
                "FontTools could not interpolate the masters. {}",
                crate::parse::<String>(&error, "weights report")?
            ));
        }
        let variable = read(root, "Variable.ttf")?;
        let mut files = BTreeMap::new();
        files.insert("Variable.ttf".to_owned(), digest(&variable));
        let requested = if samples.is_some() {
            labels.as_slice()
        } else {
            &[]
        };
        for w in range.test {
            check::cut([&a, &b], &variable, requested, w, tnum, true, range)
                .map_err(|e| format!("{axis} {w}: {e}"))?;
            if let Some((_, style)) = range.cuts.iter().find(|(n, _)| *n == w) {
                let name = format!("{style}.ttf");
                let bytes = read(root, &name)?;
                check::cut([&a, &b], &bytes, requested, w, tnum, false, range)
                    .map_err(|e| format!("{style}: {e}"))?;
                files.insert(name, digest(&bytes));
            }
        }
        let page = proof::write_html(root, &a.p, &variable, &labels, tnum, range)?;
        let optical = range.tag == OPTICAL.tag;
        result = json!({"family":a.p.family,"draft":a.p.draft,"notice":notice,
            "axis":axis,
            (if optical {"text_sha256"} else {"regular_sha256"}):a.src.fingerprint,
            (if optical {"display_sha256"} else {"bold_sha256"}):b.src.fingerprint,
            "mapping_count":a.art.len(),"pairs":a.pairs().len(),"anchors":a.design().attachments.len(),
            "compositions":a.design().compositions.len(),
            "tnum":tnum,(if optical {"checked_sizes"} else {"checked_weights"}):range.test,"static":range.cuts,"sha256":files,"proof":page,
            "editable_fork":"Sources/Family.designspace"});
        if let Some(message) = warning {
            result["interpolation_warning"] = json!(message);
        } else {
            result["contour_intervals"] = json!(motion::STEPS);
        }
        if let Some(groups) = classes {
            result["kerning_classes"] = groups.summary();
        }
        if let Some(implicit) = zeros {
            result["implicit_zero_pairs"] = implicit;
        }
        if !alignment.is_empty() {
            result["alignment"] = json!(alignment);
        }
        write(
            root,
            "report.json",
            &serde_json::to_vec_pretty(&result).unwrap(),
        )?;
        for m in [&a, &b] {
            m.src.confirm(m.dir, &m.p)?;
        }
        Ok(if optical {
            "Open sizes.html"
        } else {
            "Open weights.html"
        })
    })?;
    Ok(result)
}
