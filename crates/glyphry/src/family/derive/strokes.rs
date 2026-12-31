//! Review clues, never acceptance criteria. A rising count of four-connected
//! ink regions can be a broken diagonal. Fewer runs on a row can mark a
//! closed aperture. Accents, deliberately dotted strokes and joins are valid.
use serde::Serialize;

#[derive(Serialize)]
pub(super) struct Change {
    components: [usize; 2],
    joined_rows: Vec<usize>,
}

fn components(rows: &[String]) -> usize {
    let width = rows[0].len();
    let mut ink: Vec<_> = rows
        .iter()
        .flat_map(|s| s.bytes().map(|c| c == b'#'))
        .collect();
    let mut count = 0;
    let mut pending = Vec::new();
    for start in 0..ink.len() {
        if !ink[start] {
            continue;
        }
        count += 1;
        pending.push(start);
        while let Some(i) = pending.pop() {
            if !std::mem::take(&mut ink[i]) {
                continue;
            }
            if i % width > 0 {
                pending.push(i - 1);
            }
            if i % width + 1 < width {
                pending.push(i + 1);
            }
            if i >= width {
                pending.push(i - width);
            }
            if i + width < ink.len() {
                pending.push(i + width);
            }
        }
    }
    count
}

pub(super) fn compare(from: &[String], to: &[String]) -> Option<Change> {
    let components = [components(from), components(to)];
    let runs = |s: &str| s.split('.').filter(|run| !run.is_empty()).count();
    let joined_rows: Vec<_> = from
        .iter()
        .zip(to)
        .enumerate()
        .filter(|(_, (a, b))| runs(a) > runs(b))
        .map(|(i, _)| i + 1)
        .collect();
    (components[0] != components[1] || !joined_rows.is_empty()).then_some(Change {
        components,
        joined_rows,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn alert_on_changed_connectivity_and_filled_apertures_only() {
        let a = |rows: &[&str]| rows.iter().map(|r| r.to_string()).collect::<Vec<_>>();
        let upright = a(&["##", "#.", "#."]);
        let broken = a(&["..##", "#...", "#..."]);
        assert_eq!(compare(&upright, &broken).unwrap().components, [1, 2]);
        let forks = a(&["#.#.#", "#.#.#", "#####"]);
        let blob = a(&["######", "######", "######"]);
        let change = compare(&forks, &blob).unwrap();
        assert_eq!(change.components, [1, 1]);
        assert_eq!(change.joined_rows, [1, 2]);
        let dots = a(&["#.#", "...", "###"]);
        assert_eq!(components(&dots), 3);
        assert!(compare(&dots, &dots).is_none());
    }
}
