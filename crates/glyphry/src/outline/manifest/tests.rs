use super::{object, split};
use std::collections::BTreeMap;

fn check(before: &str, expected: &str, parts: &[(&str, &[(&str, &str)])]) {
    let edits = parts
        .iter()
        .map(|(group, files)| {
            (
                group.to_string(),
                files
                    .iter()
                    .map(|(key, file)| (key.to_string(), file.to_string()))
                    .collect(),
            )
        })
        .collect::<BTreeMap<_, _>>();
    let bytes = split(before.as_bytes(), &edits).unwrap();
    assert_eq!(std::str::from_utf8(&bytes).unwrap(), expected);
    let doc = object(expected).unwrap();
    let actual = object(doc["drawings"].get()).unwrap();
    for (old, parts) in edits {
        assert!(!actual.contains_key(&old));
        for (key, file) in parts {
            assert_eq!(
                serde_json::from_str::<String>(actual[&key].get()).unwrap(),
                file
            );
        }
    }
}

#[test]
fn split_aligned_escaped_keys_and_keep_earlier_hand_edits() {
    let before = r#"{ "k\u0065rn" : { "\u0054A"   :  -41   , "\",":-31, "T\u0422":10 } ,
   "dr\u0061wings": {
       "A"      :  "A.svg"   ,
       "T\u0422"    :     "T\u002esvg",
       "\u0022,": "punct.svg"
   } , "space": 101 }
"#;
    let after = before.replace(
        r#""T\u0422"    :     "T\u002esvg""#,
        r#""T"    :     "T\u002esvg",
       "\u0422"    :     "tee.svg""#,
    );
    check(
        before,
        &after,
        &[("TТ", &[("T", "T.svg"), ("Т", "tee.svg")])],
    );
    check(
        &before.replace('\n', "\r\n"),
        &after.replace('\n', "\r\n"),
        &[("TТ", &[("T", "T.svg"), ("Т", "tee.svg")])],
    );
}

#[test]
fn punctuation_surrogate_pairs_and_multi_group_source_order() {
    check(
        r#"{"drawings":{"\uD83D\ude80🦊𝄞":"ship.svg","X":"X.svg",",\"\\\/:":"\u0070.svg"},"kern":{"\",":-30}}"#,
        r#"{"drawings":{"🦊":"fox.svg","\uD83D\ude80𝄞":"ship.svg","X":"X.svg","\\\/":"slash.svg",",\"":"\u0070.svg",":":"colon.svg"},"kern":{"\",":-30}}"#,
        &[
            ("🚀🦊𝄞", &[("🦊", "fox.svg"), ("🚀𝄞", "ship.svg")]),
            (
                ",\"\\/:",
                &[("\\/", "slash.svg"), (",\"", "p.svg"), (":", "colon.svg")],
            ),
        ],
    );
}

#[test]
fn first_key_with_spaced_inline_object() {
    check(
        r#"{ "drawings" : { "OО0": "moon.svg", "TТ" : "comet.svg" } }"#,
        r#"{ "drawings" : { "OО": "moon.svg", "0": "zero.svg", "TТ" : "comet.svg" } }"#,
        &[("OО0", &[("OО", "moon.svg"), ("0", "zero.svg")])],
    );
}
