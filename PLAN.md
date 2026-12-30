# Beck Type roadmap

Our vision is **remarkable fonts, exceptional engineering, and a toolkit other people want to adopt**.

The adoption test is simple. Can an independent designer start with an idea, make a working font, examine its differences and share an interactive proof in 15 minutes? Measure that with a first-time user before calling it achieved.

## How this plan stays useful

This file owns priorities, acceptance checks and current status. [AGENTS.md](AGENTS.md) explains the working loop. [SCOPE.md](SCOPE.md) records the original reasoning. The [quick start](README.md) and [toolkit guide](toolkit/README.md) own commands and contracts.

Use **Next**, **Active**, **Proven** or **Parked**. A proven step has a repeatable check linked here. An active step names the smallest remaining check. Update the affected row as part of the work. If results disprove a plan, rewrite its next check and record the reason. Keep IDs stable for links and reviews. Move proven work out of the active queue. Revisit priority after a release, a failed adoption test or a new constraint. Remove duplicate instructions and repair broken links. No recurring status ceremony is required.

## Current sequence

Package a reproducible release (T5). Start with a saved adaptive Pairwise profile and its portable adapter. Give a fresh agent only the bundle, checksum and included instructions. Compare the rebuilt ZIP, TTF, WOFF2 and resolved choices with the originals. Extend platform checks (Q4) to the small-size Wayline rails and the Inter combining mark noted in the [audit](qa/README.md).

| ID | State | Milestone | Acceptance check or next step |
|---|---|---|---|
| C2 | Active | Engineering journal | Three [interactive notes](https://type.rmbk.me/#journal) cover the contextual r, joins and Signal’s outlines. Add a reproducible shaping-cost article using [the measured arrow cases](families/wayline/README.md#checks-and-performance) and show how a style boundary changes a real drawing. |

## What to reuse

These observations concern specific test builds. Recheck them whenever the source or tool version changes. A successful shape comparison says nothing about pixels, application menus or license coverage.

| Decision | Evidence and implications |
|---|---|
| Use independent quality tools | [Fontspector](https://github.com/fonttools/fontspector/releases/tag/fontspector-v1.9.3) found trailing whitespace in 36 embedded license descriptions and legacy Mac records on new set names. Track inherited findings separately. [Diffenator3](https://github.com/googlefonts/diffenator3/releases/tag/v1.1.4) isolated a changed zero. Keep explicit feature-on proofs for opt-in drawings. |
| Check Pairwise from outside | [Feature Freezer](https://github.com/twardoch/fonttools-opentype-feature-freezer) agreed on 32 character maps and 736 shaping cases using the same prepared sources. Keep contextual drawings in Beck. Study [Recursive presets](https://github.com/arrowtype/recursive-code-config/blob/b6075af2603818dee5b0a71ea1780d039b42d4e2/premade-configs/duotone.yaml) and [Iosevka build plans](https://github.com/be5invis/Iosevka/blob/4595c245ef9920be395831573e848cc36ec47b6a/private-build-plans.sample.toml) for per-style overrides. |
| Borrow adversarial inputs | [Wire Geist](https://github.com/ericclemmons/wire-geist/blob/fc4b5001eb183da17d696d9e82fa7839a86e8d9d/tests/ascii_test.py#L350-L408) generated 5,000 lines per weight. [Fira Code](https://github.com/tonsky/FiraCode/blob/5374c782344b36eaf1dda39247f9140bc653aa98/extras/showcases.txt) and [Iosevka](https://github.com/be5invis/Iosevka/blob/4595c245ef9920be395831573e848cc36ec47b6a/params/ligation-set.toml) supplied 221 distinct operator samples. The [probe](qa/probes/README.md#fetch-public-examples-explicitly) checks Wayline’s 14 matches and unchanged Signal inputs. Use Fira’s [arrow rules](https://github.com/tonsky/FiraCode/blob/5374c782344b36eaf1dda39247f9140bc653aa98/features/calt/hyphen_arrows.fea) and [benchmarks](https://github.com/tonsky/FiraCode/blob/5374c782344b36eaf1dda39247f9140bc653aa98/docs/calt_performance.md) as references when changing the grammar. |
| Separate tags from behavior | In [nine candidate sources](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl), Source Code Pro occupied sets, Cascadia Code transformed inputs and Fira Code 5.002 did both. Inconsolata and Martian Mono left our tokens intact at 500 and 750 units respectively. [Replay the ten-font comparison](qa/probes/README.md#replay-the-ten-font-comparison) including Plex. Six builds pass all four sampled mixer checks by default. Check the larger standalone [Wayline contract](families/wayline/README.md#construction) separately. |
| Explain and verify | HarfBuzz 15.0.0 via [HarfBuzzJS](https://github.com/harfbuzz/harfbuzzjs) and 14.2.1 via Python agreed in [11,400 comparisons](qa/probes/README.md#compare-browser-and-python-shaping) across 70 TTFs, including both Wayline widths. Check Series X separately with the [template probe](qa/instances/README.md). Use traces for explanations as in [Geist Markdown](https://github.com/Itsnotaka/geist-markdown/blob/1efd301b109cdccdf713941e3da8503c053dbf20/app/inspector.js). Normalize UTF-16 offsets in [Fontlex’s DirectWrite helper](https://github.com/fMindstormer/fontlex/blob/f4a55b0dfce13c7f6343b98efce5b848b6c7e68b/engines/dwshape.cpp) before claiming native Windows evidence. |
| Prototype local compilation | [Smart Fonts](https://github.com/blakecyze/smart-fonts/blob/e411a337237bb3b5b87166998970bffef927ca0d/source/smartfont/mix.py) separates drawings and rules. Its [Pyodide worker](https://github.com/blakecyze/smart-fonts/blob/e411a337237bb3b5b87166998970bffef927ca0d/mixer/builder.js) runs Python locally. For ten disjoint Inter switches the [JavaScript compiler](toolkit/instances.js) needs one static template and no Python runtime. Keep the [WebAssembly and variable-font experiments](qa/instances/README.md#why-ship-the-javascript-version) as controls. |
| Keep simple Signal outlines | A [Sparks](https://github.com/aftertheflood/sparks/blob/d0fc48d81128ebe0fbf7f3e5aeff1157f133e533/tools/glif_file_generator.py) trial with 19 reusable slopes saved 3,412 bytes per TTF but increased WOFF2 sizes by 280 and 232 bytes. Revisit for a larger scale. |
| Record source provenance | [Noto Sans Markdown](https://krzyzanowskim.com/notosans-markdown/) records a role, URL and digest for each donor. Keep each font’s license, check Reserved Font Names, preserve notices with copied code and review software grants separately. |

## Toolkit and testing

| ID | State | Milestone | Acceptance check |
|---|---|---|---|
| T5 | Active | Reproducible releases | Use the [family recipes](toolkit/README.md#release-inputs-and-integrity) and [archive checks](tests/test_integrity.py) to ship pinned inputs, compiler and adapter versions, licenses, digests and generated feature documentation. Check two clean builds and an independent rebuild using only the docs. Keep publication explicit. |
| Q3 | Next | Geometry and layout | Extend the reviewed examples to long connections and Series X. Compare cell joins, kerning, line breaks, missing glyphs, unwanted substitutions and coverage. Store approved exceptions with a reason. |
| Q4 | Next | Raster and platform evidence | Render at 12, 14, 16, 24 and 48 px, with fractional scales and light and dark backgrounds. Verify actual installations, editor behavior and copy/paste on Linux, macOS and Windows. Publish measured support. |
| Q5 | Next | Performance and packaging | Track shaping p50/p95, build latency and binary size. Reduce [Wayline’s cost on invalid runs](families/wayline/README.md#checks-and-performance) without relaxing guards or changing the drawings. Repeat on a named machine. Gate releases on licensing, names and reproducibility. |
| A1 | Next | Agent interface | Expose schema discovery, reproducible errors, visual evidence and feature compatibility through the same CLI and Python API. Add an MCP interface after stabilizing these contracts. |
| A2 | Next | Independent evaluation | Give two fresh agents the same synthetic font tasks. Measure success and recovery from bad mappings, changed source files and missing glyphs. Publish the tasks and results. |
| T6 | Next | Toolkit 1.0 | Ship a reviewed software license, public API, migration and contributor guides, support matrix and independently built projects. Measure the 15-minute adoption test. |

## Fonts and specimens

| ID | State | Milestone | Acceptance check |
|---|---|---|---|
| S2 | Next | Signal · broader data | Test different series lengths, gaps, endpoints and scales with real examples. Preserve accessible plain text. Document ambiguous input and fallback behavior. |
| W4 | Next | Wayline 0.4 · junctions | Test turns and vertical joints across line heights. Record which layout decisions require an editor integration. |
| W5 | Next | Wayline 0.5 · shared symbols | Reuse compatible Signal indicators and add timelines without stealing existing operator meanings. |
| W6 | Next | Wayline 1.0 | Publish the grammar, a source/rendered playground and an editor compatibility matrix. Test wrapped lines and multiple shaping runs. |

**Parked family studies** include Ledger for stable financial columns, Marginalia for markup, Diff for review, Relay for terminals, Orbit for scientific notation, Focus for variable reading settings and Atlas for multiple scripts. Promote one when it tests a capability the current collection cannot exercise.

## Proven foundations

| ID | State | Milestone | Evidence |
|---|---|---|---|
| C1 | Proven | Public collection | The [cover](families/cover/) brings together three interactive posters, the live tester, four family routes, the mixer, proofs, toolkit and field notes. [Browser checks](tests/cover_browser.py) exercise keyboard input, swipes, motion preferences, private edits, the rendered examples and previous Pairwise bookmarks. |
| P2 | Proven | Adaptive reading and coding | [Session](toolkit/adaptive.js) and [51 chart examples](families/pairwise/trials.json) retest abstentions and up to two explicit choices. [Compiler tests](tests/test_studies.py) cover 4,128 profiles. [Chromium](qa/instances/studies.py) checks visible changes. [Browser tests](tests/adaptive_browser.py) compare the exported and rebuilt files. |
| P3 | Proven | Ten-form Inter on demand | [Series X](examples/extended.json) uses one static template in the CLI and browser. The [release checks](qa/instances/README.md) cover 1,024 exports, 5,120 pairs differing by one choice, a WebAssembly implementation and a variable-font experiment. [Browser tests](tests/extended_browser.py) verify blind rounds, actual downloads and a byte-identical CLI rebuild. |
| W3 | Proven | Wayline 0.300 · labeled nodes | `[Plan]-->[Build]-->[Ship]` in both widths with independent `ss10` and `ss06` switches. [Label tests](tests/test_nodes.py) cover partial input and malformed runs. [Chromium checks](tests/node_raster.py) inspect 648 frames and 1,008 controls. [Specimen tests](tests/wayline_browser.py) edit and copy the source. |
| W2 | Proven | Wayline 0.200 · longer connections | Both widths support [63 arrows](families/wayline/README.md) with solid, dashed or double shafts. [Checks](tests/test_connections.py) exhaust operator runs through six characters. [Browser](tests/wayline_browser.py) and [raster](tests/arrow_raster.py) tests cover split runs, gaps and seams. [Measurements](families/wayline/README.md#checks-and-performance) identify a cost on dense invalid operators for Q5. Pairwise version 2 retains its three arrows. |
| Q2 | Proven | Visual regression gate | The [drawing check](qa/README.md#review-drawing-changes) compares shaped outlines and placement against a reviewed snapshot. The [workflow](.github/workflows/quality.yml) checks the previous snapshot on pull requests and attaches an offline proof with reproduction commands. [Tests](tests/test_visual.py) distinguish a one-unit edit from a metadata change. |
| T3 | Proven | Local development server | [Live proof](toolkit/DEVELOPMENT.md) tracks dependencies, reuses verified fonts after template edits and shows errors over the previous proof. [Isolated tests](tests/test_dev.py) exercise the listener, cache and recovery. [Measurements](toolkit/DEVELOPMENT.md#measurements) separate cold starts, warm restarts and two kinds of edit. |
| P1 | Proven | Pairwise as the mix-and-match showcase | [Browser checks](tests/mixer_browser.py) exercise both editors, blind replay, reload and a byte-identical CLI rebuild. [Reading tests](tests/browser_check.py) cover both proportional bases. [Linux checks](tests/installed_fonts.py) resolve all 64 ready-made family and style combinations and compare installed samples. Verify macOS and Windows separately under Q4. |
| T2 | Proven | Composable feature packages | [Plex packages](families/pairwise/mono.py) install selected sets only. [Tests](tests/test_mixer.py) resolve all 24 permutations, compare both build orders in both weights and reject conflicts. [Signal subset tests](tests/test_selective.py) verify shared glyphs and the [fixtures](families/pairwise/mono.json) cover mixed tokens and controls. |
| T7 | Proven | Source compatibility | The [CLI and Python checks](tests/test_compatibility.py) distinguish occupied tags, substitutions, cluster changes, missing guards and metric conflicts. [Browser checks](tests/compatibility_browser.py) cover the offline report and optional ligatures. Static packages validate their [contracts](families/requirements.py) before drawing. |
| W7 | Proven | Wayline on Inconsolata | The [500-unit fit](families/wayline-narrow/README.md) shares the full Wayline grammar. [Tests](tests/test_narrow.py) cover both weights in TTF and WOFF2, retained mappings and the native dlig interaction. [Raster](tests/arrow_raster.py) and [specimen checks](tests/wayline_browser.py) cover both families. |
| Q6 | Proven | Independent quality checks | The [source audit](qa/README.md) compares current TTFs with prepared sources and checks a deliberate zero change. [Metadata tests](tests/test_metadata.py) and [independent probes](qa/probes/README.md) cover both widths, profiles, glyph placement and external cases. Use the [CI job](.github/workflows/quality.yml) for repeat runs. |
| T4 | Proven | Source adapters and migrations | [Five pinned adapters](families/pairwise/adapters.py) map semantic IDs to tags, axes and spacing. [CLI tests](tests/test_migrate.py) exercise inverted tags, source pins and refused loss. [Browser checks](tests/transfer_browser.py) verify the live editor. [All 25,920 previews](qa/probes/transfers.py) agree across Python and JavaScript. |
| T1 | Proven | Toolkit 0.5 · create | [Isolated scaffold tests](tests/test_scaffold.py) generate a family with a licensed source, validate both variants and run the CLI without editing the runner. [Starter](toolkit/starter.py) currently supports one alternate on IBM Plex Mono Regular. |
| Q1 | Proven | Compare actual fonts | [Report tests](tests/test_diff.py) cover controls, changed geometry, advances and offsets. [Overlay](tests/test_overlay.py) and [release checks](tests/test_gate.py) cover scaled outlines, feature removal and metrics. [Live example](https://type.rmbk.me/signal/proofs/ss08.html). |
| S1 | Proven | Signal 0.1 · data in text | Regular and Bold with independent progress, trend and status sets. [Grammar](families/signal/README.md) · [drawing and download checks](tests/signal_browser.py) · [raster continuity](tests/signal_raster.py). |

- **Pairwise** offers 32 four-form reading profiles, 1,024 ten-form Inter profiles, 4,128 adaptive profiles and 16 diagram settings in two weights. Reading designs include a custom contextual r. [Fitting engine](toolkit/calibration.js) · [shaping checks](toolkit/proofs.py) · [browser checks](tests/calibration_browser.py).
- **Toolkit 0.4** established the family registry, shared font utilities, verified web outputs and staged builds. [Collection checks](tests/test_collection.py).
