# Beck Type roadmap

Our vision is **remarkable fonts, exceptional engineering, and a toolkit other people want to adopt**.

The adoption test is simple. Can an independent designer start with an idea, make a working font, examine its differences and share an interactive proof in 15 minutes? Measure that with a first-time user before calling it achieved.

## How this plan stays useful

This file owns priorities, acceptance checks and current status. [AGENTS.md](AGENTS.md) explains the working loop. [SCOPE.md](SCOPE.md) records the original reasoning. The [quick start](README.md) and [toolkit guide](toolkit/README.md) own commands and contracts.

Use **Next**, **Active**, **Proven** or **Parked**. A proven step has a repeatable check linked here. An active step names the smallest remaining check. Update the affected row as part of the work. If results disprove a plan, rewrite its next check and record the reason. Keep IDs stable for links and reviews. Move proven work out of the active queue. Revisit priority after a release, a failed adoption test or a new constraint. Remove duplicate instructions and repair broken links. No recurring status ceremony is required.

## Current sequence

Prioritize the creation workflow and trustworthy visual testing together. Signal exercised both. The next test of reuse is moving a feature between unrelated sources. Pairwise is the reference for composing preferences across fonts. When deciding what to extract, look for two real consumers.

| ID | State | Milestone | Acceptance check or next step |
|---|---|---|---|
| T2 | Active | Composable feature packages | [Shared cell rules](toolkit/opentype.py) work in Signal and Wayline on one source. Next, move arrows to a second monospaced base with different metrics. Declare requirements, conflicts and versioned fixtures before exposing an add command. |
| W2 | Next | Wayline 0.2 · longer connections | Exercise T2 with bounded variable lengths, both directions, dashed and double lines. Check invalid runs, split styles, seams and the measured shaping cost against [the baseline](families/wayline/benchmark.json). |
| Q2 | Next | Visual regression gate | Attach a proof to a pull request. Compare an approved baseline against the candidate. Fail unexplained changes and show the exact repro. |
| T3 | Next | Fast local development | Provide a development server with live reload, dependency-aware rebuilds and a visible error when the latest build fails. Measure a cold start, cached rebuild and a single-feature edit. |

## Toolkit and testing

| ID | State | Milestone | Acceptance check |
|---|---|---|---|
| T4 | Next | Source adapters and migrations | Bind stable feature IDs to different upstream tags. Preview a migration, preserve meaning across versions and name the unsupported combination when it fails. |
| T5 | Next | Reproducible releases | Supply one reviewed release bundle with source, adapter and compiler versions, digests, licenses and generated feature documentation. Prove byte equality in clean builds. Keep publication explicit. |
| Q3 | Next | Geometry and layout | Compare outlines, cell joins, kerning, advances, offsets, line breaks, missing glyphs, unwanted substitutions and coverage. Store approved exceptions with a reason. |
| Q4 | Next | Raster and platform evidence | Render at 12, 14, 16, 24 and 48 px, with fractional scales and light and dark backgrounds. Verify actual installations, editor behavior and copy/paste on Linux, macOS and Windows. Publish measured support. |
| Q5 | Next | Performance and packaging | Track shaping p50/p95, build latency and binary size. Investigate regressions on a named machine. Gate releases on licensing, names and reproducibility. |
| A1 | Next | Agent interface | Expose schema discovery, reproducible errors, visual evidence and feature compatibility through the same CLI and Python API. Add an MCP interface after stabilizing these contracts. |
| A2 | Next | Independent evaluation | Give two fresh agents the same synthetic font tasks. Measure success and recovery from bad mappings, changed source files and missing glyphs. Publish the tasks and results. |
| T6 | Next | Toolkit 1.0 | Ship a reviewed software license, public API, migration and contributor guides, support matrix and independently built projects. Measure the 15-minute adoption test. |

## Fonts and specimens

| ID | State | Milestone | Acceptance check |
|---|---|---|---|
| P1 | Next | Pairwise as the mix-and-match showcase | Compose choices from a feature catalog on two bases. Explain disabled combinations. Confirm the installed profile, reload it and compare the result blindly against the original on unfamiliar text. |
| P2 | Next | Adaptive preference testing | Explore spacing, width, weight, optical size, punctuation and numeral choices. Ask informative comparisons, check consistency and allow separate reading and coding profiles. Avoid clinical claims. |
| P3 | Next | On-demand compilation | Fit ten independent switches without shipping 1,024 files per base. Compare local compilation and variable axes, including a WebAssembly prototype. Prove preview-to-export equivalence. |
| S2 | Next | Signal · broader data | Test different series lengths, gaps, endpoints and scales with real examples. Preserve accessible plain text. Document ambiguous input and fallback behavior. |
| W3 | Next | Wayline 0.3 · labeled nodes | Render bounded labels and the first single-line flowchart with predictable partial typing and plain-text fallback. |
| W4 | Next | Wayline 0.4 · junctions | Test turns and vertical joints across line heights. Record which layout decisions require an editor integration. |
| W5 | Next | Wayline 0.5 · shared symbols | Reuse compatible Signal indicators and add timelines without stealing existing operator meanings. |
| W6 | Next | Wayline 1.0 | Publish the grammar, a source/rendered playground and an editor compatibility matrix. Test wrapped lines and multiple shaping runs. |
| C1 | Next | Public collection | Add a collection index, dedicated family routes, lab, toolkit, proofs and journal. Preserve existing links. Let each specimen demonstrate its own idea. |
| C2 | Next | Engineering journal | Publish reproducible articles on arrow construction, shaping cost, personalized typography, font tests and the limits of OpenType. Link each to running evidence. |

**Parked family studies** include Ledger for stable financial columns, Marginalia for markup, Diff for review, Relay for terminals, Orbit for scientific notation, Focus for variable reading settings and Atlas for multiple scripts. Promote one when it tests a capability the current collection cannot exercise.

## Proven foundations

| ID | State | Milestone | Evidence |
|---|---|---|---|
| T1 | Proven | Toolkit 0.5 · create | [Isolated scaffold tests](tests/test_scaffold.py) generate a family with a licensed source, validate both variants and run the CLI without editing the runner. [Starter](toolkit/starter.py) currently supports one alternate on IBM Plex Mono Regular. |
| Q1 | Proven | Compare actual fonts | [Report tests](tests/test_diff.py) cover controls, changed geometry, advances and offsets. [Overlay](tests/test_overlay.py) and [release checks](tests/test_gate.py) cover scaled outlines, feature removal and metrics. [Live example](https://type.rmbk.me/signal/proofs/ss08.html). |
| S1 | Proven | Signal 0.1 · data in text | Regular and Bold with independent progress, trend and status sets. [Grammar](families/signal/README.md) · [drawing and download checks](tests/signal_browser.py) · [raster continuity](tests/signal_raster.py). |

- **Pairwise** has two bases, a custom contextual r, blind fitting and 32 downloadable profiles. [Fitting engine](toolkit/calibration.js) · [shaping checks](toolkit/proofs.py) · [browser checks](tests/calibration_browser.py).
- **Wayline 0.1** provides three opt-in arrows in two weights. [Rules and limitations](families/wayline/README.md) · [raster checks](tests/arrow_raster.py).
- **Toolkit 0.4** established the family registry, shared font utilities, verified web outputs and staged builds. [Collection checks](tests/test_collection.py).
