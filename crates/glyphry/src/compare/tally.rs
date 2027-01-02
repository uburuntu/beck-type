//! Aggregate private reading decisions without reproducing the words or
//! free text. Match the original audition report before counting a vote.
use super::audition::Key;
use crate::{digest, label};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};
use unicode_normalization::UnicodeNormalization;

type Rows = Vec<Vec<usize>>;
type Check<T> = Result<T, String>;

#[derive(Deserialize)]
struct Font {
    sha256: String,
    scale: f64,
}

#[derive(Deserialize)]
struct Sheet {
    fonts: Vec<Font>,
    samples: usize,
    samples_sha256: String,
    sizes: Vec<u16>,
    language: Option<String>,
    measure: Option<u16>,
    match_height: Option<char>,
    groups: Vec<Rows>,
    transcription: Option<Key>,
}

#[derive(Deserialize)]
struct Review {
    fonts: Vec<String>,
    scales: Vec<f64>,
    samples_sha256: String,
    sizes: Vec<u16>,
    language: Option<String>,
    match_height: Option<char>,
    measure: Option<u16>,
    responses: Vec<Response>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Response {
    sample: usize,
    order: Vec<usize>,
    group_order: Rows,
    choice: Value,
    notes: String,
    revealed: bool,
    size: Option<u16>,
    rows: Option<Rows>,
    after_reveal: Option<bool>,
    note_size: Option<u16>,
    note_rows: Option<Rows>,
    notes_after_reveal: Option<bool>,
}

#[derive(Default, Serialize)]
struct Size {
    // Each key denotes a single row. Serialise as an array in summary().
    #[serde(skip)]
    winners: BTreeMap<Vec<usize>, usize>,
    preferences: usize,
    ties: usize,
    matching: usize,
    ungrouped: usize,
    after_reveal: usize,
    blind_notes: usize,
    notes_after_reveal: usize,
    #[serde(skip_serializing_if = "Option::is_none")]
    transcriptions: Option<Readings>,
}

#[derive(Default, Serialize)]
struct Readings {
    exact: usize,
    canonical_only: usize,
    different: usize,
    // The same sample can be misread by several reviewers.
    misses: BTreeMap<usize, usize>,
}

impl Readings {
    fn add(&mut self, index: usize, sample: &str, reading: &str) {
        if reading == sample {
            self.exact += 1
        } else if reading.nfc().eq(sample.nfc()) {
            self.canonical_only += 1
        } else {
            self.different += 1;
            *self.misses.entry(index).or_default() += 1
        }
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Answers {
    sheet: String,
    readings: Vec<Option<String>>,
}

fn transcriptions(sheet: &Sheet, key: &Key, reviews: &[&[u8]], samples: &[u8]) -> Check<Value> {
    let hashes = sheet
        .fonts
        .iter()
        .map(|f| f.sha256.as_str())
        .collect::<Vec<_>>();
    let [size] = sheet.sizes.as_slice() else {
        return Err("choose the original PNG report".into());
    };
    let expected = Key::new(
        &hashes,
        &sheet.samples_sha256,
        sheet.samples,
        *size,
        sheet.language.as_deref(),
        sheet.match_height,
        key.rotation,
    )?;
    if expected != *key || sheet.measure.is_some() {
        return Err("check the original PNG assignment and settings".into());
    }
    if digest(samples) != sheet.samples_sha256 {
        return Err("use the exact sample file from the audition".into());
    }
    let labels = label::sample_texts(samples).map_err(|_| "invalid transcription samples")?;
    if labels.len() != sheet.samples {
        return Err("sample count differs from the report".into());
    }
    let mut totals: Vec<_> = (0..hashes.len()).map(|_| Readings::default()).collect();
    let mut skipped = vec![0usize; hashes.len()];
    let mut seen = BTreeSet::new();
    for (i, raw) in reviews.iter().enumerate() {
        let number = i + 1;
        let r: Answers = serde_json::from_slice(raw)
            .map_err(|_| format!("review {number}: expected sheet and readings"))?;
        if !r.sheet.eq_ignore_ascii_case(&key.sheet) || r.readings.len() != labels.len() {
            return Err(format!(
                "review {number}: check the sheet ID and reading count. Use null for an omitted cell"
            ));
        }
        if !seen.insert(digest(&serde_json::to_vec(&r.readings).unwrap())) {
            return Err(format!(
                "review {number}: score identical responses separately"
            ));
        }
        for (j, reading) in r.readings.iter().enumerate() {
            let index = key.font_order[j] - 1;
            if let Some(text) = reading {
                if text.trim().is_empty()
                    || text.chars().count() > 256
                    || text.chars().any(char::is_control)
                {
                    return Err(format!(
                        "review {number}, cell {}: expected a short reading or null",
                        j + 1
                    ));
                }
                totals[index].add(j + 1, &labels[j], text)
            } else {
                skipped[index] += 1;
            }
        }
    }
    let by_font:Vec<_>=totals.iter().enumerate().map(|(i,t)|json!({"font":i+1,"sha256":hashes[i],"unanswered":skipped[i],"transcriptions":t})).collect();
    Ok(
        json!({"reviews":reviews.len(),"samples":sheet.samples,"sheet":key.sheet,"size":size,"samples_sha256":sheet.samples_sha256,"by_font":by_font}),
    )
}

impl Size {
    fn summary(&self) -> Value {
        let mut out = json!(self);
        out["choices"] = json!(
            self.winners
                .iter()
                .map(|(fonts, n)| json!({"fonts":fonts,"count":n}))
                .collect::<Vec<_>>()
        );
        out
    }
}

fn valid_hash(s: &str) -> bool {
    s.len() == 64 && s.bytes().all(|b| b.is_ascii_hexdigit())
}

fn partition(rows: &Rows, n: usize) -> bool {
    let mut ids: Vec<_> = rows.iter().flatten().copied().collect();
    ids.sort_unstable();
    rows.iter().all(|r| !r.is_empty()) && ids.into_iter().eq(1..=n)
}

impl Sheet {
    fn validate(&self) -> bool {
        let n = self.fonts.len();
        (1..=6).contains(&n)
            && valid_hash(&self.samples_sha256)
            && self
                .fonts
                .iter()
                .all(|f| valid_hash(&f.sha256) && f.scale > 0.)
            && (1..=6).contains(&self.sizes.len())
            && self.sizes.iter().all(|s| (8..=256).contains(s))
            && self.sizes.iter().collect::<BTreeSet<_>>().len() == self.sizes.len()
            && (1..=2048).contains(&self.samples)
            && self.groups.len() == self.samples
            && self.groups.iter().all(|r| partition(r, n))
    }
    fn matches(&self, r: &Review) -> bool {
        r.samples_sha256 == self.samples_sha256
            && r.fonts.iter().eq(self.fonts.iter().map(|f| &f.sha256))
            && r.scales.len() == self.fonts.len()
            && r.scales
                .iter()
                .zip(&self.fonts)
                .all(|(v, f)| (*v - f.scale).abs() <= 1e-12)
            && self.language == r.language
            && self.match_height == r.match_height
            && self.measure == r.measure
            && self.sizes == r.sizes
            && r.responses.len() == self.samples
    }
}

impl Response {
    fn record(
        &self,
        grouping: &Rows,
        sizes: &mut BTreeMap<u16, Size>,
        text: Option<&str>,
    ) -> Result<(), &'static str> {
        let rows: Rows = self.order.iter().map(|&n| vec![n]).collect();
        let mut expected = grouping.clone();
        let mut shown = self.group_order.clone();
        expected.sort();
        shown.sort();
        let count = grouping.iter().map(Vec::len).sum();
        if expected != shown
            || !partition(&rows, count)
            || (rows.len() == grouping.len() && rows != self.group_order)
        {
            return Err("invalid row order");
        }
        let valid = |r: &Rows| *r == rows || *r == self.group_order;
        if !self.choice.is_null()
            || self.rows.is_some()
            || self.size.is_some()
            || self.after_reveal.is_some()
        {
            let group = self
                .rows
                .as_ref()
                .filter(|r| valid(r))
                .ok_or("check rows at vote time")?;
            let size = self
                .size
                .and_then(|s| sizes.get_mut(&s))
                .ok_or("unknown vote size")?;
            let exposed = self
                .after_reveal
                .filter(|e| !*e || self.revealed)
                .ok_or("check vote exposure")?;
            // A cleared vote retains its old display settings.
            if !self.choice.is_null() {
                let vote = if self.choice == "tie" && group.len() > 1 {
                    None
                } else {
                    Some(
                        group
                            .iter()
                            .find(|r| json!(r) == self.choice)
                            .ok_or("choose one of the displayed rows")?,
                    )
                };
                if exposed {
                    size.after_reveal += 1
                } else if group.len() == 1 {
                    size.matching += 1
                } else if *group != self.group_order {
                    size.ungrouped += 1
                } else if let Some(fonts) = vote {
                    *size.winners.entry(fonts.clone()).or_default() += 1;
                    size.preferences += 1;
                } else {
                    size.ties += 1
                }
            }
        }
        if !self.notes.is_empty()
            || self.note_rows.is_some()
            || self.note_size.is_some()
            || self.notes_after_reveal.is_some()
        {
            if !self.note_rows.as_ref().is_some_and(valid) {
                return Err("check rows at note time");
            }
            let size = self
                .note_size
                .and_then(|s| sizes.get_mut(&s))
                .ok_or("unknown note size")?;
            let exposed = self
                .notes_after_reveal
                .filter(|e| !*e || self.revealed)
                .ok_or("check note exposure")?;
            if !self.notes.trim().is_empty() {
                if exposed {
                    size.notes_after_reveal += 1
                } else {
                    size.blind_notes += 1;
                    if let Some(sample) = text {
                        let t = size.transcriptions.get_or_insert_default();
                        t.add(self.sample, sample, &self.notes);
                    }
                }
            }
        }
        Ok(())
    }
}

/// Count distinct grouped decisions at each size. For a one-font trial,
/// optional original sample bytes score notes as literal transcriptions.
/// For PNG sheets, the sample file is required. Each cell belongs to one font.
/// The report and reviews are local evidence, not authenticated ballots.
pub fn tally(report: &[u8], reviews: &[&[u8]], samples: Option<&[u8]>) -> Check<Value> {
    let sheet: Sheet =
        serde_json::from_slice(report).map_err(|_| "expected the original audition JSON report")?;
    if !sheet.validate() {
        return Err("invalid audition report".into());
    }
    if !(1..=256).contains(&reviews.len()) {
        return Err("choose 1 to 256 reading reviews".into());
    }
    if let Some(key) = &sheet.transcription {
        return transcriptions(
            &sheet,
            key,
            reviews,
            samples.ok_or("include --samples with the original PNG sample file")?,
        );
    }
    let labels = if let Some(bytes) = samples {
        if sheet.fonts.len() != 1 {
            return Err("score transcriptions on a one-font trial".into());
        }
        if digest(bytes) != sheet.samples_sha256 {
            return Err("use the exact sample file from the audition".into());
        }
        let labels = label::sample_texts(bytes).map_err(|_| "invalid transcription samples")?;
        if labels.len() != sheet.samples {
            return Err("sample count differs from the report".into());
        }
        Some(labels)
    } else {
        None
    };
    let mut sizes: BTreeMap<u16, Size> =
        sheet.sizes.iter().map(|&n| (n, Size::default())).collect();
    let mut seen = BTreeMap::new();
    let mut unanswered = 0;
    let mut revealed = 0;
    for (i, bytes) in reviews.iter().enumerate() {
        let number = i + 1;
        if let Some(first) = seen.insert(digest(bytes), number) {
            return Err(format!(
                "review {number} duplicates review {first}. Supply each export once"
            ));
        }
        let review: Review = serde_json::from_slice(bytes)
            .map_err(|_| format!("review {number}: expected a reading sheet export"))?;
        if !sheet.matches(&review) {
            return Err(format!(
                "review {number}: fonts, samples or display settings differ"
            ));
        }
        for (i, r) in review.responses.iter().enumerate() {
            let n = i + 1;
            if r.sample != n {
                return Err(format!("review {number}: expected sample {n}"));
            }
            let text = labels.as_ref().map(|s| s[i].as_str());
            r.record(&sheet.groups[i], &mut sizes, text)
                .map_err(|e| format!("review {number}, sample {n}: {e}"))?;
            unanswered += usize::from(r.choice.is_null() && r.notes.trim().is_empty());
            revealed += usize::from(r.revealed);
        }
    }
    let results: BTreeMap<_, _> = sizes.into_iter().map(|(s, v)| (s, v.summary())).collect();
    Ok(
        json!({"reviews":reviews.len(),"samples":sheet.samples,"unanswered":unanswered,"revealed":revealed,
        "by_size":results,"fonts":sheet.fonts.iter().map(|f|&f.sha256).collect::<Vec<_>>(),"samples_sha256":sheet.samples_sha256}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn trial(fonts: usize, words: &[u8], rows: Vec<Rows>) -> (Vec<u8>, Value) {
        let mut sheet = json!({"fonts":(0..fonts).map(|i|json!({"scale":1.0,"sha256":digest(&[i as u8])})).collect::<Vec<_>>(),
          "samples":rows.len(),"groups":rows,"sizes":[18,36],"samples_sha256":digest(words)});
        let report = serde_json::to_vec(&sheet).unwrap();
        sheet["fonts"] = json!((0..fonts).map(|i| digest(&[i as u8])).collect::<Vec<_>>());
        sheet["scales"] = json!(vec![1.; fonts]);
        sheet["responses"]=json!(rows.iter().enumerate().map(|(i,r)|json!({
           "sample":i+1,"order":(1..=fonts).collect::<Vec<_>>(),"groupOrder":r,"rows":r,"choice":r[0],
           "notes":"","size":18,"revealed":false,"afterReveal":false
        })).collect::<Vec<_>>());
        (report, sheet)
    }

    #[test]
    fn grouped_rows_keep_one_vote_and_revealed_or_ungrouped_choices_stay_separate() {
        let groups = vec![vec![1, 3], vec![2]];
        let (report, mut review) = trial(3, b"private", vec![groups; 5]);
        let v = &mut review["responses"];
        v[0]["revealed"] = json!(true); // after the vote
        v[1]["choice"] = json!("tie");
        v[2]["revealed"] = json!(true);
        v[2]["afterReveal"] = json!(true);
        v[3]["rows"] = json!([[1], [2], [3]]);
        v[3]["choice"] = json!([3]);
        v[4]["choice"] = Value::Null;
        let data = serde_json::to_vec(&review).unwrap();
        let out = tally(&report, &[&data], None).unwrap();
        let px = &out["by_size"]["18"];
        assert_eq!(px["preferences"], 1);
        assert_eq!(px["choices"], json!([{"fonts":[1,3],"count":1}]));
        for k in ["ties", "ungrouped", "after_reveal"] {
            assert_eq!(px[k], 1)
        }
        assert_eq!(out["unanswered"], 1);
        assert_eq!(out["revealed"], 2);
        assert!(tally(&report, &[&data, &data], None).is_err());
        let mut next = review.clone();
        next["responses"][0]["choice"] = json!([2]);
        let more = serde_json::to_vec(&next).unwrap();
        let sum = tally(&report, &[&data, &more], None).unwrap();
        assert_eq!(sum["by_size"]["18"]["preferences"], 2);
        for (field, value) in [
            ("choice", json!([1])),
            ("size", json!(30)),
            ("rows", json!([[2], [1, 3]])),
            ("order", json!([2, 3, 3])),
            ("groupOrder", json!([[1, 2], [3]])),
            ("sample", json!(4)),
        ] {
            let mut bad = review.clone();
            bad["responses"][0][field] = value;
            let err = tally(&report, &[bad.to_string().as_bytes()], None).unwrap_err();
            assert!(err.contains("sample 1"), "{err}");
        }
        review["scales"][0] = json!(1.1);
        assert!(tally(&report, &[review.to_string().as_bytes()], None).is_err());
    }

    #[test]
    fn transcription_never_echoes_the_notes_or_answers() {
        let words = r#"["Émile","Ёж","private name","secret"]"#.as_bytes();
        let (report, mut review) = trial(1, words, vec![vec![vec![1]]; 4]);
        for (i, answer) in ["Émile", "Е\u{308}ж", "private guess", "secret"]
            .iter()
            .enumerate()
        {
            let r = &mut review["responses"][i];
            r["noteSize"] = json!(36);
            r["notes"] = json!(answer);
            r["noteRows"] = json!([[1]]);
            r["notesAfterReveal"] = json!(i == 3);
            r["revealed"] = json!(true);
        }
        let data = serde_json::to_vec(&review).unwrap();
        let result = tally(&report, &[&data], Some(words)).unwrap();
        let readings = &result["by_size"]["36"];
        assert_eq!(
            readings["transcriptions"],
            json!({"exact":1,"canonical_only":1,"different":1,"misses":{"3":1}})
        );
        assert_eq!(readings["notes_after_reveal"], 1);
        assert_eq!(result["by_size"]["18"]["matching"], 4);
        assert!(!result.to_string().contains("private"));
        assert!(tally(&report, &[&data], Some(b"[]")).is_err());
        review["responses"][0]["notesAfterReveal"] = Value::Null;
        assert!(tally(&report, &[review.to_string().as_bytes()], None).is_err());
    }
}
