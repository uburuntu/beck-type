//! Glyphry process interface.
use serde_json::{Value, json};
use std::{env, fs, path::Path, process::ExitCode};

const VERSION: &str = env!("CARGO_PKG_VERSION");
const HELP: &str = "Usage: glyphry COMMAND

  describe                         Discover the SDK and commands
  build DIR                        Validate project and export Regular TTF
  inspect FONT TEXT                Report direct gaps and shaped glyphs
  propose DIR CHAR ROWS.json       Print conditional grid edit as JSON
  apply DIR PATCH.json             Check and update art.json, then run build
  -V, --version
  -h, --help";

fn read(path: &str) -> Result<Vec<u8>, String> {
    fs::read(path).map_err(|_| "cannot read input file".into())
}
fn run(args: &[&str]) -> Result<Value, String> {
    match args {
        ["describe"] => Ok(
            json!({"protocol":1,"cli":VERSION,"sdk":glyphry::VERSION,"commands":["describe","build","inspect","propose","apply"]}),
        ),
        ["build", dir] => glyphry::build(Path::new(dir)),
        ["inspect", font, text] => glyphry::inspect(&read(font)?, text),
        ["propose", dir, c, file] => Ok(json!(glyphry::propose(
            Path::new(dir),
            c.parse().map_err(|_| "expected a single character")?,
            &read(file)?
        )?)),
        ["apply", dir, file] => glyphry::apply(Path::new(dir), &read(file)?),
        _ => Err("invalid_arguments".into()),
    }
}
fn main() -> ExitCode {
    let raw: Vec<_> = env::args_os().skip(1).collect();
    let args: Vec<_> = raw.iter().map(|a| a.to_str().unwrap_or("")).collect();
    match args.as_slice() {
        ["--version" | "-V"] => println!("glyphry {VERSION}"),
        ["--help" | "-h"] => println!("{HELP}"),
        _ => match run(&args) {
            Ok(v) => println!("{v}"),
            Err(e) => {
                eprintln!(
                    "{}",
                    json!({"protocol":1,"error":e,"hint":"glyphry --help"})
                );
                return ExitCode::from(if e == "invalid_arguments" { 2 } else { 1 });
            }
        },
    }
    ExitCode::SUCCESS
}
