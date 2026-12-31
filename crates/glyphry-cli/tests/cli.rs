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
