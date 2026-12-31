//! The Glyphry process interface. Keep font behavior in the SDK.

use std::env;
use std::process::ExitCode;

const VERSION: &str = env!("CARGO_PKG_VERSION");
const HELP: &str = "Usage: glyphry <describe|--version|--help>

  describe     Print the protocol, versions and available commands as JSON
  -V, --version
  -h, --help";

fn main() -> ExitCode {
    let mut args = env::args_os().skip(1);
    match (args.next().as_deref(), args.next()) {
        (Some(arg), None) if arg == "describe" => {
            // Both interpolated values are Cargo package versions.
            println!(
                r#"{{"protocol":1,"cli":"{VERSION}","sdk":"{}","commands":["describe"]}}"#,
                glyphry::VERSION
            );
        }
        (Some(arg), None) if arg == "--version" || arg == "-V" => println!("glyphry {VERSION}"),
        (Some(arg), None) if arg == "--help" || arg == "-h" => println!("{HELP}"),
        _ => {
            eprintln!(r#"{{"protocol":1,"error":"invalid_arguments","hint":"glyphry --help"}}"#);
            return ExitCode::from(2);
        }
    }
    ExitCode::SUCCESS
}
