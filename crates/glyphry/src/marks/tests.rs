use super::*;
use crate::revision::checked;
use serde_json::{Value, json};
use std::fs;
use tempfile::TempDir;
use unicode_normalization::UnicodeNormalization;

fn project() -> TempDir {
    let home = tempfile::tempdir().unwrap();
    let source = include_bytes!("../../../../arcade/pip/art.json");
    fs::write(home.path().join("art.json"), source).unwrap();
    home
}
fn bytes(v: impl Serialize) -> Vec<u8> {
    serde_json::to_vec(&v).unwrap()
}
fn art(dir: &Path) -> Art {
    Document::load(&read(dir, "art.json").unwrap()).unwrap().art
}
fn save(dir: &Path, art: &Art) {
    fs::write(dir.join("art.json"), bytes(art)).unwrap()
}
fn propose(dir: &Path, plan: &Recipe, previous: Option<&[u8]>) -> Proposal {
    compose(dir, &bytes(plan), previous).unwrap()
}
fn targets(p: &Proposal) -> String {
    p.edits.iter().map(|e| e.target).collect()
}

#[test]
fn the_inventory_unites_composed_and_decomposed_input() {
    let root = project();
    let dir = root.path();
    let names = "Zoë Noël Chloé Raúl Björn Åke Élodie Léa Алёна";
    let recipe = plan(dir, names).unwrap();
    let mixed = plan(dir, &format!("{names} {}", names.nfd().collect::<String>())).unwrap();
    assert_eq!(bytes(&recipe), bytes(&mixed));
    assert_eq!(recipe.letters.len(), 6);
    assert_eq!(recipe.motifs.len(), 3);
    assert!(recipe.unplaced.is_empty());
    assert_eq!(recipe.letters[&'Å'].drop_row, Some(6));
    let all = propose(dir, &recipe, None);
    assert_eq!(targets(&all), "ÅÉéëöú");
    let mut unsupported = plan(dir, "中 Ł Ł ó ́").unwrap();
    assert_eq!(unsupported.unplaced.len(), 3);
    assert!(compose(dir, &bytes(&unsupported), None).is_err());
    unsupported.unplaced.clear();
    assert_eq!(targets(&propose(dir, &unsupported, None)), "ó");
}

#[test]
fn a_manual_exception_outlives_repeated_updates_and_deletions() {
    let root = project();
    let dir = root.path();
    let mut recipe = plan(dir, "Ééú").unwrap();
    let first = bytes(propose(dir, &recipe, None));
    let mut applied = checked(&art(dir), &first).unwrap().art;
    // The artist moves this acute left in art.json.
    let mut local = grid::resolve(&applied, 'É').unwrap().to_vec();
    local[0] = "..##...".into();
    local[1] = ".##....".into();
    applied.insert('É', Drawing::Rows(local.clone()));
    save(dir, &applied);
    let no_receipt = propose(dir, &recipe, None);
    assert!(no_receipt.edits.is_empty());
    assert_eq!(no_receipt.composition.protected.len(), 3);
    recipe
        .motifs
        .insert("acute".into(), vec!["..#".into(), ".##".into()]);
    let next = propose(dir, &recipe, Some(&first));
    assert_eq!(targets(&next), "éú");
    assert_eq!(next.composition.protected, BTreeSet::from(['É']));
    let second = bytes(next);
    let mut current = checked(&applied, &second).unwrap().art;
    assert_eq!(grid::resolve(&current, 'É').unwrap(), local);
    current.remove(&'ú');
    save(dir, &current);
    let third = propose(dir, &recipe, Some(&second));
    assert_eq!(third.composition.protected, BTreeSet::from(['É', 'ú']));
    assert_eq!(third.composition.unchanged, BTreeSet::from(['é']));
    assert!(third.edits.is_empty());
    let fourth = propose(dir, &recipe, Some(&bytes(third)));
    assert!(fourth.edits.is_empty());
    assert_eq!(fourth.composition.protected.len(), 2);
}

#[test]
fn reject_changed_bases_even_if_one_is_modified_in_the_same_group() {
    let root = project();
    let dir = root.path();
    let recipe = plan(dir, "īį").unwrap();
    let mut batch = propose(dir, &recipe, None);
    let old = art(dir);
    let mut other = old.clone();
    let mut body = grid::resolve(&old, 'i').unwrap().to_vec();
    body[11] = "###".into();
    other.insert('i', Drawing::Rows(body.clone()));
    let stale = checked(&other, &bytes(&batch)).err().unwrap();
    assert!(stale.contains("base U+0069 changed"));
    assert_eq!(targets(&batch), "īį");
    batch
        .edits
        .extend(revision::propose_art(&old, Art::from([('i', Drawing::Rows(body))])).unwrap());
    assert!(
        checked(&old, &bytes(&batch))
            .err()
            .unwrap()
            .contains("base U+0069 changed")
    );
    save(dir, &other);
    let new = propose(dir, &recipe, None);
    let updated = checked(&other, &bytes(&new)).unwrap().art;
    for c in "īį".chars() {
        assert_eq!(grid::resolve(&updated, c).unwrap()[11], "###")
    }
}

#[test]
fn separate_marks_cannot_collide_and_attached_marks_must_join() {
    let root = project();
    let dir = root.path();
    let r = plan(dir, "Ą").unwrap();
    let mut value: Value = serde_json::to_value(&r).unwrap();
    let fails = |value: &Value, message: &str| {
        let e = compose(dir, &bytes(value), None).err().unwrap();
        assert!(e.contains(message), "{e}");
    };
    value["letters"]["Ą"]["joined"] = json!(false);
    fails(&value, "touches");
    value["letters"]["Ą"]["joined"] = json!(true);
    value["letters"]["Ą"]["bottom"] = json!(16);
    fails(&value, "shared edge");
    value["letters"]["Ą"]["bottom"] = json!(14);
    fails(&value, "overlaps");
    value["letters"]["Ą"]["left"] = json!(64);
    fails(&value, "outside");
    value["letters"]["Ą"]["clear"] = json!([63, 15, 2, 2]);
    fails(&value, "clear rectangle");
    value["letters"]["Ą"]["clear"] = json!([0, 0, 8, 16]);
    fails(&value, "whole base");
    value["letters"]["Ą"]["clear"] = Value::Null;
    value["letters"]["Ą"]["drop_row"] = json!(15);
    fails(&value, "two identical");
    value["motifs"]["ogonek"] = json!(["#", ".."]);
    fails(&value, "equal rows");
    assert!(
        compose(
            dir,
            br##"{"letters":{},"motifs":{"dot":["#"],"dot":["#"]}}"##,
            None
        )
        .err()
        .unwrap()
        .contains("invalid mark recipe")
    );
}

#[test]
fn baltic_marks_are_individually_placed() {
    let root = project();
    let dir = root.path();
    let names = "Āā Ēē Īī Ūū ĢģĶķ Ļļ Ņņ Čč Šš Žž Ąą Ęę Įį Ųų Ėė";
    let recipe = plan(dir, names).unwrap();
    assert!(recipe.unplaced.is_empty());
    assert_eq!(recipe.letters[&'ģ'].motif, "turned-comma");
    assert_eq!(recipe.letters[&'Ģ'].motif, "comma");
    assert!(recipe.letters[&'ī'].clear.is_some());
    assert!(recipe.letters[&'į'].clear.is_none());
    let batch = propose(dir, &recipe, None);
    assert_eq!(batch.edits.len(), 32);
    let old = art(dir);
    let after = checked(&old, &bytes(&batch)).unwrap().art;
    assert_eq!(after.len(), 200);
    for (c, body) in &old {
        assert_eq!(&after[c], body)
    }
}
