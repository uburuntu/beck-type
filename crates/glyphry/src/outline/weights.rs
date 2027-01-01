//! Two compatible, independently editable outline masters. The UFOs are a
//! one-way fork. The original projects remain authoritative for subsequent runs.
use super::{Drawing, Source, compile_drawings, contours, paths, source::Design};
use crate::{Project, digest, label, project, python, read, write};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

mod check;
mod proof;

type Check<T> = Result<T, String>;
const CUTS: [(u16, &str); 4] = [
    (400, "Regular"),
    (500, "Medium"),
    (600, "Semibold"),
    (700, "Bold"),
];
pub(crate) const TEST: [u16; 7] = [400, 475, 500, 550, 600, 625, 700];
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

fn compatible(a: &Master<'_>, b: &Master<'_>, tnum: bool) -> Check<()> {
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
            (None, _) => Some("missing in Regular".into()),
            (_, None) => Some("missing in Bold".into()),
            (Some(l), Some(r)) if c != ' ' => mismatch(l, r),
            _ => None,
        };
        if let Some(problem) = issue {
            issues.push(format!("{c} U+{:04X} {problem}", c as u32));
        }
    }
    let (left, right) = (a.pairs(), b.pairs());
    for (name, from, to) in [("Regular", &right, &left), ("Bold", &left, &right)] {
        for pair in from.keys().filter(|p| !to.contains_key(**p)) {
            issues.push(format!(
                "add pair {pair} to {name} or remove it from the other master"
            ));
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
        return Err("draw different Regular and Bold masters before interpolating".into());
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
    let a = Master::load(regular).map_err(|e| format!("Regular: {e}"))?;
    let b = Master::load(bold).map_err(|e| format!("Bold: {e}"))?;
    compatible(&a, &b, tnum)?;
    let labels = proof::labels(&a, samples)?;
    let mut result = Value::Null;
    crate::start_project(dest, &a.p.family, |root| {
        let notice = a.p.notice_name();
        let rights = read(regular, notice)?;
        if digest(&rights) != a.p.notice_sha256 {
            return Err("rights changed during family export".into());
        }
        write(root, notice, &rights)?;
        a.stage(root, "Regular")?;
        b.stage(root, "Bold")?;
        let input = serde_json::to_vec(&(
            root.to_str().ok_or("use a UTF-8 destination")?,
            &a.p.family,
            CUTS,
            [a.data(), b.data()],
            tnum,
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
        for w in TEST {
            check::cut(&a, &b, &variable, w, tnum, true).map_err(|e| format!("wght {w}: {e}"))?;
            if let Some((_, style)) = CUTS.iter().find(|(n, _)| *n == w) {
                let name = format!("{style}.ttf");
                let bytes = read(root, &name)?;
                check::cut(&a, &b, &bytes, w, tnum, false).map_err(|e| format!("{style}: {e}"))?;
                files.insert(name, digest(&bytes));
            }
        }
        proof::write_html(root, &a.p, &variable, &labels, tnum)?;
        result = json!({"family":a.p.family,"draft":a.p.draft,"notice":notice,
            "regular_sha256":a.src.fingerprint,"bold_sha256":b.src.fingerprint,
            "mapping_count":a.art.len(),"pairs":a.pairs().len(),"anchors":a.design().attachments.len(),
            "tnum":tnum,"checked_weights":TEST,"static":CUTS,"sha256":files,"proof":"weights.html",
            "editable_fork":"Sources/Family.designspace"});
        write(
            root,
            "report.json",
            &serde_json::to_vec_pretty(&result).unwrap(),
        )?;
        for m in [&a, &b] {
            m.src.confirm(m.dir, &m.p)?;
        }
        Ok("Open weights.html")
    })?;
    Ok(result)
}
