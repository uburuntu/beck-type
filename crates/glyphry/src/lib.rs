//! Glyphry's Rust SDK. This initial workspace exposes build identity.
//! Font operations will live here so all front ends can share them.

/// SDK version linked into this process, independent of the CLI protocol.
///
/// ```
/// assert_eq!(glyphry::VERSION, env!("CARGO_PKG_VERSION"));
/// ```
pub const VERSION: &str = env!("CARGO_PKG_VERSION");
