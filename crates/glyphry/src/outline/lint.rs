//! Policy for visual advice. Only callers with measured evidence can
//! register a warning. This module has no access to validation errors.
use crate::{digest, parse};
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap, fs, io::ErrorKind, path::Path};

const FILE: &str = "lint.json";
const LIMIT: u64 = 256 * 1024;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Rule {
    AbruptTerminal,
    TerminalDistribution,
    EdgeProjection,
    RoundedTurn,
    HiddenLayer,
    LowerBarSpread,
    DetachedFoot,
    NarrowOpening,
    CrowdedAccent,
    FusedAccent,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Config {
    version: u8,
    #[serde(default)]
    strict: bool,
    #[serde(default)]
    exceptions: Vec<Exception>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Exception {
    rule: Rule,
    group: String,
    fingerprint: String,
    reason: String,
}

#[derive(Default, Serialize)]
pub(super) struct Report {
    #[serde(skip)]
    pub policy_sha256: Option<String>,
    pub strict: bool,
    pub configured: bool,
    pub warnings: usize,
    pub accepted: usize,
    pub blocked: bool,
    pub truncated: bool,
    pub unused_exceptions: Vec<usize>,
    diagnostics: Vec<Diagnostic>,
}

#[derive(Serialize)]
struct Diagnostic {
    rule: Rule,
    group: String,
    fingerprint: String,
    // JSON Pointer into the same report for measurements and context.
    location: String,
    level: &'static str,
    exception: Option<usize>,
}

#[derive(Default)]
pub(super) struct Policy {
    report: Report,
    exceptions: BTreeMap<String, (usize, Rule, String)>,
}

pub(super) fn read_config(dir: &Path, name: &str) -> Result<Option<Vec<u8>>, String> {
    let path = dir.join(name);
    match path.symlink_metadata() {
        Err(e) if e.kind() == ErrorKind::NotFound => return Ok(None),
        Ok(m) if m.is_file() && m.len() <= LIMIT => (),
        _ => {
            return Err(format!(
                "expected {name} to be a regular file up to 256 KiB"
            ));
        }
    }
    fs::read(path)
        .map(Some)
        .map_err(|_| format!("cannot read {name}"))
}

impl Policy {
    pub fn load(dir: &Path, strict: bool) -> Result<Self, String> {
        let mut policy = match read_config(dir, FILE)? {
            None => Self::default(),
            Some(bytes) => Self::parse(&bytes)?,
        };
        policy.report.strict |= strict;
        Ok(policy)
    }

    pub(super) fn parse(bytes: &[u8]) -> Result<Self, String> {
        if bytes.len() > LIMIT as usize {
            return Err("expected lint.json up to 256 KiB".into());
        }
        let mut policy = Self::default();
        let config: Config = parse(bytes, FILE)?;
        if config.version != 1 {
            return Err("expected lint.json version 1".into());
        }
        policy.report.configured = true;
        policy.report.policy_sha256 = Some(digest(bytes));
        policy.report.strict = config.strict;
        for (i, item) in config.exceptions.into_iter().enumerate() {
            if item.reason.trim().is_empty() || item.group.trim().is_empty() {
                return Err(format!(
                    "lint.json exceptions[{i}] needs a group and a reason"
                ));
            }
            if item.fingerprint.len() != 64
                || !item
                    .fingerprint
                    .bytes()
                    .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
            {
                return Err(format!(
                    "copy the reported fingerprint to lint.json exceptions[{i}]"
                ));
            }
            if policy
                .exceptions
                .insert(item.fingerprint, (i, item.rule, item.group))
                .is_some()
            {
                return Err(format!(
                    "duplicate fingerprint in lint.json exceptions[{i}]"
                ));
            }
        }
        Ok(policy)
    }

    pub(super) fn settings(&self) -> (bool, usize) {
        (self.report.strict, self.exceptions.len())
    }

    /// Match the exact observed finding, independent of ordering, unrelated
    /// drawings, proof samples, report wording and the chosen strictness.
    pub fn record(
        &mut self,
        rule: Rule,
        group: &str,
        evidence: impl Serialize,
        location: String,
    ) -> bool {
        let fingerprint = digest(&serde_json::to_vec(&(1, rule, group, evidence)).unwrap());
        let exception = self
            .exceptions
            .get(&fingerprint)
            .filter(|(_, kind, target)| *kind == rule && target == group)
            .map(|(i, _, _)| *i);
        if exception.is_some() {
            self.exceptions.remove(&fingerprint);
            self.report.accepted += 1;
        } else {
            self.report.warnings += 1;
        }
        self.report.diagnostics.push(Diagnostic {
            rule,
            group: group.to_owned(),
            fingerprint,
            location,
            level: if exception.is_some() {
                "note"
            } else {
                "warning"
            },
            exception,
        });
        exception.is_some()
    }

    pub fn finish(mut self, truncated: bool) -> Report {
        let report = &mut self.report;
        report.truncated = truncated;
        report.unused_exceptions = self.exceptions.into_values().map(|(i, _, _)| i).collect();
        report.unused_exceptions.sort_unstable();
        report.blocked = report.strict
            && (truncated || report.warnings != 0 || !report.unused_exceptions.is_empty());
        self.report
    }
}
