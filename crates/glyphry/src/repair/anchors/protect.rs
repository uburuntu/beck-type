//! Source layout can contain placements that are invisible in the sample.
//! Check the actual script's language systems before changing a lookup.
use super::{Anchor, pair};
use std::collections::{BTreeMap, BTreeSet};
use ttf_parser::{
    Face, GlyphId, Tag,
    gpos::PositioningSubtable,
    gsub::{SingleSubstitution, SubstitutionSubtable},
    opentype_layout::{
        ChainedContextLookup, ContextLookup, LayoutTable, Script, SequenceLookupRecord,
    },
};
use unicode_script::UnicodeScript;

pub(super) const NO_GPOS: &str = "attachment requires existing GPOS. Adding the first positioning table would disable automatic mark placement elsewhere";

/// Match HarfBuzz's script choice for the three supported scripts. Adding
/// cyrl to a DFLT-only face, for example, could hide existing kerning.
fn active<'a>(table: LayoutTable<'a>, base: char) -> Option<Script<'a>> {
    let specific =
        Tag::from_bytes_lossy(base.script().short_name().to_ascii_lowercase().as_bytes());
    [
        specific,
        Tag::from_bytes(b"DFLT"),
        Tag::from_bytes(b"dflt"),
        Tag::from_bytes(b"latn"),
    ]
    .into_iter()
    .find_map(|tag| table.scripts.find(tag))
}

// A contextual rule may invoke another lookup which no feature lists
// directly. Null class sets are valid, so skip gaps by index. Follow
// references once each, even when a rule refers back to a parent.
#[derive(Default)]
struct Pending {
    seen: BTreeSet<u16>,
    queue: Vec<u16>,
}

impl Pending {
    fn add(&mut self, index: u16) {
        if self.seen.insert(index) {
            self.queue.push(index);
        }
    }
    fn records(&mut self, records: impl IntoIterator<Item = SequenceLookupRecord>) {
        for record in records {
            self.add(record.lookup_list_index);
        }
    }
    fn context(&mut self, rule: ContextLookup<'_>) {
        match rule {
            ContextLookup::Format1 { sets, .. } | ContextLookup::Format2 { sets, .. } => {
                for set in (0..sets.len()).filter_map(|i| sets.get(i)) {
                    for rule in set {
                        self.records(rule.lookups);
                    }
                }
            }
            ContextLookup::Format3 { lookups, .. } => self.records(lookups),
        }
    }
    fn chain(&mut self, rule: ChainedContextLookup<'_>) {
        match rule {
            ChainedContextLookup::Format1 { sets, .. }
            | ChainedContextLookup::Format2 { sets, .. } => {
                for set in (0..sets.len()).filter_map(|i| sets.get(i)) {
                    for rule in set {
                        self.records(rule.lookups);
                    }
                }
            }
            ChainedContextLookup::Format3 { lookups, .. } => self.records(lookups),
        }
    }
}

fn lookups(table: LayoutTable<'_>, script: Script<'_>, filter: impl Fn(Tag) -> bool) -> Pending {
    let mut pending = Pending::default();
    for language in script.default_language.into_iter().chain(script.languages) {
        for key in language
            .required_feature
            .into_iter()
            .chain(language.feature_indices)
        {
            if let Some(feature) = table.features.get(key)
                && filter(feature.tag)
            {
                for i in feature.lookup_indices {
                    pending.add(i);
                }
            }
        }
    }
    pending
}

fn has_placement(table: LayoutTable<'_>, script: Script<'_>, base: GlyphId, mark: GlyphId) -> bool {
    let mut pending = lookups(table, script, |_| true);
    while let Some(index) = pending.queue.pop() {
        let Some(lookup) = table.lookups.get(index) else {
            continue;
        };
        for subtable in lookup.subtables.into_iter::<PositioningSubtable>() {
            let t = match subtable {
                PositioningSubtable::MarkToBase(t) => t,
                PositioningSubtable::Context(rule) => {
                    pending.context(rule);
                    continue;
                }
                PositioningSubtable::ChainContext(rule) => {
                    pending.chain(rule);
                    continue;
                }
                _ => continue,
            };
            if let Some(i) = t.mark_coverage.get(mark)
                && let Some((class, _)) = t.marks.get(i)
                && let Some(j) = t.base_coverage.get(base)
                && t.anchors.get(j, class).is_some()
            {
                return true;
            }
        }
    }
    false
}

// An alternate localized drawing can also be the direct drawing of a
// different letter. Check the outputs reachable from locl, even when
// a test in the default language would not activate the alternate.
fn localized_output(table: LayoutTable<'_>, script: Script<'_>, target: [GlyphId; 2]) -> bool {
    use SubstitutionSubtable as S;
    let mut pending = lookups(table, script, |tag| tag == Tag::from_bytes(b"locl"));
    let shared = |items: ttf_parser::LazyArray16<'_, GlyphId>| {
        items.into_iter().any(|id| target.contains(&id))
    };
    while let Some(index) = pending.queue.pop() {
        let Some(lookup) = table.lookups.get(index) else {
            continue;
        };
        for subtable in lookup.subtables.into_iter::<S>() {
            let found = match subtable {
                S::Single(SingleSubstitution::Format1 { coverage, delta }) => {
                    delta != 0
                        && target
                            .iter()
                            .any(|id| coverage.contains(GlyphId(id.0.wrapping_sub_signed(delta))))
                }
                S::Single(SingleSubstitution::Format2 { substitutes, .. }) => shared(substitutes),
                S::ReverseChainSingle(s) => shared(s.substitutes),
                S::Alternate(s) => s
                    .alternate_sets
                    .into_iter()
                    .any(|set| shared(set.alternates)),
                S::Multiple(s) => s.sequences.into_iter().any(|seq| shared(seq.substitutes)),
                S::Ligature(s) => s
                    .ligature_sets
                    .into_iter()
                    .flatten()
                    .any(|lig| target.contains(&lig.glyph)),
                S::Context(rule) => {
                    pending.context(rule);
                    continue;
                }
                S::ChainContext(rule) => {
                    pending.chain(rule);
                    continue;
                }
            };
            if found {
                return true;
            }
        }
    }
    false
}

pub(super) fn scope(
    face: &Face<'_>,
    entries: &[Anchor],
) -> Result<BTreeMap<String, Vec<Anchor>>, String> {
    let table = face.tables().gpos.ok_or(NO_GPOS)?;
    let mut plans = BTreeMap::<String, Vec<Anchor>>::new();
    for a in entries {
        let script = active(table, a.base).ok_or("no active script for this mark in GPOS")?;
        let base = face.glyph_index(a.base).ok_or("missing base glyph")?;
        let mark = face.glyph_index(a.mark).ok_or("missing mark glyph")?;
        if has_placement(table, script, base, mark) {
            return Err(format!(
                "protected source attachment for {} in {}. Check language-specific placements",
                pair(a.base, a.mark),
                script.tag
            ));
        }
        if let Some(gsub) = face.tables().gsub
            && let Some(s) = active(gsub, a.base)
            && localized_output(gsub, s, [base, mark])
        {
            return Err(format!(
                "protected localized alternate in {}",
                pair(a.base, a.mark)
            ));
        }
        plans.entry(script.tag.to_string()).or_default().push(*a);
    }
    Ok(plans)
}
