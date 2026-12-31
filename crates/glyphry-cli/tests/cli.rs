use std::process::{Command, Output};

fn run(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_glyphry"))
        .args(args)
        .output()
        .expect("run the workspace binary")
}

#[test]
fn discovery_reports_the_linked_sdk() {
    let output = run(&["describe"]);
    assert!(output.status.success());
    assert!(output.stderr.is_empty());
    let body = String::from_utf8(output.stdout).unwrap();
    assert!(body.contains(glyphry::VERSION));
}

#[test]
fn help_and_version_are_available_without_a_project() {
    for flag in ["--help", "-h", "--version", "-V"] {
        let output = run(&[flag]);
        assert!(output.status.success());
        assert!(output.stderr.is_empty());
        let text = String::from_utf8(output.stdout).unwrap();
        assert!(text.contains("glyphry"));
    }
}

#[test]
fn invalid_invocations_do_not_echo_user_input() {
    for args in [&[][..], &["private"], &["describe", "private"]] {
        let output = run(args);
        assert_eq!(output.status.code(), Some(2));
        assert!(output.stdout.is_empty());
        let error = String::from_utf8(output.stderr).unwrap();
        assert!(error.contains("invalid_arguments"));
        assert!(!error.contains("private"));
    }
}

#[test]
fn installed_guide_and_capabilities_agree() {
    let desc: serde_json::Value = serde_json::from_slice(&run(&["describe"]).stdout).unwrap();
    let help = String::from_utf8(run(&["--help"]).stdout).unwrap();
    for command in desc["commands"].as_array().unwrap() {
        let name = command.as_str().unwrap();
        assert!(
            help.lines()
                .any(|line| line.split_whitespace().next() == Some(name))
        );
    }
    assert!(
        String::from_utf8(run(&["guide"]).stdout)
            .unwrap()
            .contains("glyphry init")
    );
    let doctor: serde_json::Value = serde_json::from_slice(&run(&["doctor"]).stdout).unwrap();
    assert!(doctor["matches_pins"]["ttf"].is_boolean());
}

#[test]
fn web_help_explains_selection_cost_and_installation() {
    for command in ["web", "web-plan"] {
        let output = run(&[command, "--help"]);
        assert!(output.status.success());
        let text = String::from_utf8(output.stdout).unwrap();
        for term in ["web-plan", "max_bytes", "preview_files", "--bind 127.0.0.1"] {
            assert!(text.contains(term));
        }
    }
}

#[test]
fn anchor_help_supplies_a_complete_repair_project() {
    let output = run(&["anchors", "--help"]);
    assert!(output.status.success());
    let text = String::from_utf8(output.stdout).unwrap();
    for word in [
        "additions.json",
        "notice_sha256",
        "source_sha256",
        "unchecked_marks",
        "preview",
    ] {
        assert!(text.contains(word), "{word}");
    }
    assert_eq!(
        text,
        String::from_utf8(run(&["help", "anchors"]).stdout).unwrap()
    );
}

#[test]
fn family_guide_and_actual_terminal_overhang() {
    let dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../arcade/rally/fonts");
    let preview = run(&["show", dir.to_str().unwrap(), "ПИТ-СТОП"]);
    assert!(preview.status.success());
    let output = String::from_utf8(preview.stdout).unwrap();
    let (regular, italic) = output.split_once("\n\n").unwrap();
    for (block, style, width) in [(regular, "Regular", 60), (italic, "Italic", 61)] {
        let mut lines = block.lines();
        assert_eq!(lines.next(), Some(style));
        assert_eq!(
            lines.map(|l| l.chars().count()).collect::<Vec<_>>(),
            vec![width; 8]
        );
    }
    let help = String::from_utf8(run(&["init", "--help"]).stdout).unwrap();
    for term in [
        "--styles",
        "family.json",
        "match_advances",
        "spacing",
        "BoldItalic",
    ] {
        assert!(help.contains(term), "{term}");
    }
}
