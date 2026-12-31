//! Resolve script context in logical order. The bidi algorithm orders spans
//! later. A neutral on the edge of a visual run can still belong to a word
//! in the neighboring run.
use unicode_bidi::{BidiDataSource, HardcodedBidiData};
use unicode_script::{Script, ScriptExtension, UnicodeScript};
use unicode_segmentation::UnicodeSegmentation;

pub(super) struct Scripts {
    pub edges: Vec<usize>,
    pub values: Vec<Script>,
    pub conflicts: Vec<usize>,
}

struct Unit {
    head: char,
    candidates: ScriptExtension,
    strong: Option<Script>,
    following: Option<Script>,
}

impl Scripts {
    pub fn new(text: &str) -> Self {
        let mut units = Vec::new();
        let mut edges = Vec::new();
        let mut conflicts = Vec::new();
        let mut scopes = vec![Vec::new()];
        let mut parents = Vec::new();
        let mut current = 0;
        for (start, grapheme) in text.grapheme_indices(true) {
            let head = grapheme.chars().next().unwrap();
            let strong = grapheme
                .chars()
                .map(|c| c.script())
                .find(|s| !matches!(s, Script::Common | Script::Inherited | Script::Unknown));
            let candidates = ScriptExtension::for_str(grapheme);
            if candidates.is_empty() && strong.is_some() {
                // Keep the base script. Splitting the mark from its base
                // would make the proof even less useful for diagnosis.
                conflicts.push(start);
            }
            // Isolates separate the inner punctuation context from the
            // surrounding text. Both controls belong to the outer scope.
            if head == '\u{2069}'
                && let Some(parent) = parents.pop()
            {
                current = parent;
            }
            scopes[current].push(units.len());
            if matches!(head, '\u{2066}'..='\u{2068}') {
                parents.push(current);
                current = scopes.len();
                scopes.push(Vec::new());
            }
            units.push(Unit {
                head,
                candidates,
                strong,
                following: None,
            });
            edges.push(start);
        }
        edges.push(text.len());

        let mut values = vec![Script::Common; units.len()];
        for indices in scopes {
            assign(&indices, &mut units, &mut values);
        }
        Self {
            edges,
            values,
            conflicts,
        }
    }
}

fn assign(indices: &[usize], units: &mut [Unit], result: &mut [Script]) {
    let mut following = None;
    for &index in indices.iter().rev() {
        let unit = &mut units[index];
        unit.following = following;
        following = unit.strong.or(following);
    }

    let mut previous = None;
    let mut brackets: Vec<(char, Script)> = Vec::new();
    for &index in indices {
        let unit = &units[index];
        let accepts = |s: &Script| unit.candidates.contains_script(*s);
        let mut script = unit
            .strong
            .or_else(|| previous.filter(accepts))
            .or_else(|| unit.following.filter(accepts))
            // A middle dot can list many scripts. Picking the first
            // arbitrarily can select a different OpenType language system
            // and also leak that script into the digits that follow.
            .or_else(|| {
                if unit.candidates.len() == 1 {
                    unit.candidates.iter().next()
                } else {
                    None
                }
            })
            .unwrap_or(Script::Common);
        if let Some(pair) = HardcodedBidiData.bidi_matched_opening_bracket(unit.head) {
            if pair.is_open {
                if brackets.len() < 63 {
                    brackets.push((pair.opening, script));
                }
            } else if let Some(at) = brackets.iter().rposition(|(open, _)| *open == pair.opening) {
                let outer = brackets[at].1;
                if accepts(&outer) {
                    script = outer;
                }
                brackets.truncate(at);
            }
        }
        result[index] = script;
        if !matches!(script, Script::Common | Script::Inherited | Script::Unknown) {
            previous = Some(script);
        }
    }
}
