# Glyphry roadmap

Help people turn a brief into a font they can use, trust and refine in their own project.

## Current sequence

**North star.** A person describes a font to their own agent and gets a professional result they can use immediately. They can stop there or refine a single detail without losing earlier work. Success means the creator keeps the font in their project through a real revision.

**Current brief.** “Make a cheerful pixel font for my game. Let players type their names in English and Russian. Keep the score steady.” [The game trial](references/PIXEL_GAME.md) pairs original work on a blank grid with adaptation of a licensed face. Both belong in the first experiment. A creator can [adapt, compose and draw](INTENTS.md#adapt-compose-and-draw) in one project.

**What we learned.** [Apple Run](arcade/proof/) shows both faces covering the 132 game characters in Chromium on Linux. [Revision replay](arcade/replay.py) protects all 167 neighbors. The [second creator](arcade/README.md#revision-evidence) added an inventory tile through the CLI after the first exposed a stale export. Pip Orchard attribution and release terms still need owner confirmation.

**Open question.** When a design change spans several tiles, can the artist see the whole result and keep every other drawing? The [weather trial](arcade/crest/) exposed a partial four-arrow edit. Batch proposal, preview and conflict checks now work from the CLI. Test whether an artist can open and refine a proposed group visually before applying it.

| ID | State | Creator outcome | Acceptance check |
|---|---|---|---|
| C6 | Proven | A player can enter a name and read a changing score in a distinctive pixel face | [Chromium game proofs](arcade/proof/) cover 16 and 32 px, fresh names, combining marks, aligned scores and damaged controls. [Both kits](arcade/) replay cleanly. Port retains the narrow 1 and indistinguishable O and zero. |
| C3 | Proven | A typed name keeps its intended appearance | [Meridian field study](meridian/) at two viewport widths restores Ł through delivery. The 79,832-byte kit retains ℤ too. [Clean replay](meridian/replay.py) checks all outputs, omission and source gaps. Persian and Han still fall back. |
| C4 | Proven | A fresh agent delivers a usable web font | [Sprout Log](sprout/) carries the editable kit and browser evidence. A missing OFL notice failed before export. Reopened files matched all 578 outlines and metrics. The custom preview is a separate hand edit. |
| C8 | Proven | A creator can start from an empty grid | A fresh agent drew [Jetty Signal](arcade/jetty/) with only the CLI and generated instructions. All figures advance 512 units. The beacon colon resembles two plus signs at 16 px. [Replay](arcade/replay.py) verifies the timer and shaped proof. |
| C9 | Proven | A creator redraws one detail visually | [Offline studio](arcade/README.md#paint-instead-of-editing-rows) edits a real tile and exports conditional JSON. [Chromium](arcade/studio_test.py) reproduced the revised TTF, protected the linked donor, detached a dependent, caught a stale edit and added a symbol at phone width. |
| C10 | Proven | A creator can verify an export against a trusted baseline | [Compare](arcade/README.md#check-an-export) agrees with the independent probes on the game fonts and all 576 mapped Sprout drawings. [Negative controls](arcade/replay.py) catch a one-unit width change and a missing Щ. Repair rejects blank letters, visible spaces and zero-width spacing characters while retaining combining marks. |
| C11 | Proven | A creator can discover and run the workflow from an installed binary | [Shout](arcade/shout/) was designed with only the executable. Feedback led to terminal previews and an explicit readiness summary. [Parity checks](tools/check.py) run both clients on actual fonts and errors. |
| C12 | Proven | A game developer can use the letters outside a browser | [Godot 4.7.2](arcade/godot/) verified both selected fonts, name equivalence, a missing-letter warning, stable score edges and exact doubling. [FreeType and canvas](arcade/proof/#exact-grid-check) matched 1,344 aligned masks. Native app packaging and IMEs remain untested. |
| C5 | Proven | One detail changes safely | [Replay](arcade/replay.py) checks every drawing and advance after moving the ! dot, applying a zero patch, rejecting the stale version and building again. Compare [the result](arcade/proof/revised-16.png) at native size. Single writer only. |
| C13 | Active | Revise a group without a partial update | [Crest Kiln](arcade/crest/replay.py) protects a hand-edited colon and rejects all four arrows on one stale tile. A second creator used [Studio](arcade/proof/studio-group.png) to add two icons and revise Latin O and Cyrillic О in one group. [Touch and desktop tests](arcade/studio_test.py) check links, a detached exception, a hand edit and stale rejection. Next let an artist refine an agent’s proposal before applying it. |
| C14 | Next | Share matching accents and keep local exceptions | A first agent needed a script for Zoë, Chloé, Raúl and Åke. Test an acute revision with a hand-adjusted É, keep all original drawings, exercise decomposed names and show where placement fails. |
| C15 | Next | Meet a web size target while preserving multilingual names | Fit Latin and Cyrillic map labels into a measured budget, retain a distinct zero for coordinates, then extend to Greek without losing manual previews. Check real browser selection and the shaping tradeoffs. |
| C7 | Next | A creator chooses to keep the result | With consent, observe real use and a return for a change. Record time to first useful preview, manual interventions, rejections, fallback incidents and whether the revised font stayed in use. Separate agent completion from human preference. |

**How the trials connect.** The [game repair](arcade/port/) fills a real source gap. In [Meridian](meridian/), Ł was already in the source and needed different delivery. The [Sprout Log handoff](sprout/) tests that web path on the repaired game font. These results concern the specified fonts, versions and test text.

**Scope belongs to the project.** Infer likely needs from authorized context and allow the creator to override them. Probe many scripts cheaply. Preserve available coverage when practical. Do not restrict open-ended input to translations or the characters used in a sample. A visual design, a font file, a coordinated family and a conditional web subset can cover different needs. State what has actually been verified.

**Decision rule.** If an otherwise clean result is rejected on appearance, improve the drawing, spacing or review context. If a revision damages prior work, protect it before adding styles. If one script is expensive to support, try a deliberately matched companion and review it at use size. Defer a professional editor, a universal design language, broad pipeline replacement and hosted models until a creator task calls for them.

## How this plan stays useful

The agent doing the work maintains this file. Keep the decision near the top. Update it in the same change when a result, blocker or new constraint changes what is worth doing next. A useful handoff says what we know, links the evidence and leaves the most important unresolved question. Routine implementation details belong in Git.

- Keep one **Active** outcome. Multiple people or agents can explore it in parallel. They choose the implementation, experiments and order of work.
- A **Next** milestone describes an observable improvement for someone and the evidence that would establish it. Split, reorder or replace proposals when new evidence changes the bet. Keep IDs stable across moves.
- Mark an outcome **Proven** when the acceptance claim has repeatable evidence. Link the test, artifact or observation and state its limits. If only part passed, keep the remaining uncertainty visible. Reopen a claim if the evidence fails.
- **Parked** work records what would justify resuming it. On completion or a genuine block, promote the most valuable unblocked outcome and refresh the open question. Deferred maintainer and reader trials below keep their own context.

[Automated checks](tests/test_plan.py) cover the table structure, IDs, states, single focus and evidence links. Judgment about priorities and sufficiency of evidence belongs to whoever is doing the work. CI can establish that an artifact builds. Only follow-up with a creator can establish repeat use.

## Longer-term customization

| ID | State | Resume when |
|---|---|---|
| E1 | Parked | Independent projects need custom operations beyond recipes or SDK calls. Exercise a user module through the [extension boundary](ARCHITECTURE.md#user-extensions-later). Show a repeatable edit, rejection of a protected change, recovery after failure and a project that remains usable without its plugin. |
| E2 | Parked | A Python or JavaScript application needs in-process access. Measure the real workload against the [process adapters](bindings/), then test native integration against the same Rust behavior if it helps. |

## Maintainer evidence and deferred work

These jobs preserve useful engineering evidence and remain available for explicit maintainer requests. Revisit a parked milestone when it blocks a creator deliverable or a maintainer brings that specific task.

- **Replace a release pipeline.** Starting from an unmodified, pinned [Fira Code source](https://github.com/tonsky/FiraCode/tree/5374c782344b36eaf1dda39247f9140bc653aa98), produce the requested styles and formats, preserve advances and contextual behavior, and explain differences against the upstream process at that same revision. Run the same commands on a second independent family. Use a different source format next to catch assumptions specific to Glyphs.
- **Extend a font responsibly.** Given a target language, have an agent find the actual gaps, propose drawings in the family’s style, work in the original sources, prove the existing repertoire survived and deliver review material for native readers. Russian, Ukrainian, Belarusian, Bulgarian and Serbian have distinct requirements. A populated Unicode range is insufficient evidence for any of them.

**Current evidence** — The [maintainer CLI](toolkit/beck_cli/) rebuilt all 23 Fira Code outputs from the unmodified development source. All desktop bytes and decoded web tables matched the [same-revision controls](qa/projects/). Two more repositories exercised the same compiler. A [docs-only agent trial](qa/projects/#ukrainian-restoration-trial) restored four deliberately lost Ukrainian letters across three upright masters. A second run covered the italics. These results measure engineering readiness. There has been no external adoption study or outreach.

**If migration work resumes**, give a fresh agent two consecutive revisions of a second family with real source changes. Require a reviewed difference report, a rollback and a second release without new family-specific Python. Measure cold and warm build time, false alarms and remaining scripts. Keep the old pipeline until each replacement passes its own contract.

| ID | State | Maintainer outcome | Acceptance check |
|---|---|---|---|
| M1 | Proven | Bring Beck to an existing repository | The [wheel smoke test](qa/projects/smoke.py) runs outside the collection with a tiny UFO, an actual repair, two builds and a corrupt web artifact. The [CI job](.github/workflows/quality.yml) installs the wheel with locked dependencies. |
| M2 | Proven | Retire ad hoc validation | [Failure tests](tests/test_project_cli.py) catch a dead feature with its tag intact, a changed width, a missing Ukrainian letter and a mislabelled web font. [Behavior tests](tests/test_project_shaping.py) check expected glyphs, unchanged controls and positions. |
| M3 | Proven | Replace a build step from editable sources | Three [pinned projects](qa/projects/) reproduced full ZIPs twice. Fira Code matched 13 desktop binaries and all 10 decoded web outputs. JetBrains Mono and Roboto Mono matched independent desktop compiler runs. |
| M4 | Parked | Decide whether a release can ship | [Comparisons](toolkit/beck_cli/README.md#review-a-change) cover named locations, endpoints, exact additions, changed tables and bytes. Next require a reviewed exception for each intended edit across a release, including unencoded alternates, shaping, hinting and layout. Test rollback from a real upgrade. |
| M5 | Parked | Replace a whole release process | Fira Code covers six weights, hinting, web exclusions, variable metadata, [one baked variant](qa/projects/fira-variant.json) and 4,390 source layers. The [reference report](qa/projects/#fira-code-reference-procedure) identifies remaining QA, packaging, feature syntax and release integration work. Repeat end to end on another family. |
| L1 | Proven | Plan a Cyrillic extension | Five [alphabet profiles](toolkit/beck_cli/REPERTOIRES.md) flag absent or unusable mappings. [Normalization tests](tests/test_project_normalization.py) distinguish a missing mark from a correctly composed letter. Offline proofs compare drawings and localized forms. Reading quality still needs native review. |
| L2 | Parked | An agent makes a reviewable source change | The [Roboto Mono drill](qa/projects/#ukrainian-restoration-trial) preserved every existing glyph. The [multi-master command](toolkit/beck_cli/RESTORE.md) and [conflict checks](tests/test_restore.py) now protect the entire set. A [six-patch replay](qa/projects/#rehearse-the-handoff-on-both-styles) reproduced all upright and italic source digests and four clean builds. Next audit interpolation, anchors, grouping, kerning, localized forms and mark attachment on a less constrained edit. |
| L3 | Parked | A type designer can approve a new script | Take a genuinely missing repertoire through original design, native-language proofs and sign-off. Preserve provenance, rights, interpolation and regression evidence. Measure rejected drafts and manual interventions. A restoration drill does not establish original design quality. |
| T13 | Parked | A different team maintains its own font | Repeat the [agent trial](qa/projects/#ukrainian-restoration-trial) for a second release. Resolve the [software license decision](README.md#sources-and-licensing) before inviting outside reuse. With explicit approval, observe a maintainer retire a step and a colleague release a subsequent change. Record what still needs local scripts. |

**Maintainer adoption** — Count replaced steps still in use for a subsequent release, explain every remaining custom step, and record time to first green build, false alarms, escaped regressions and interventions. A first-party replay or an agent trial measures readiness. Only a maintainer can confirm adoption.

## Reader and designer trials

Keep the [public Tide log challenge](https://type.rmbk.me/challenge/) available as a product test. Defer recruitment. The [trial protocol](qa/FIELD-TRIAL.md#public-tide-log) keeps observed starts and missing replies separate from [voluntary feedback](https://github.com/uburuntu/beck-type/issues?q=is%3Aissue%20in%3Atitle%20%22Tide%20log%20v1%22).

**What we know** — Two [agent trials](qa/ADOPTION.md#observations) completed the source challenge. A third agent’s [Survey Pike handoff](qa/ADOPTION.md#survey-pike-in-the-workbench) failed on web export. After repair, the observer reproduced the TTF and checked a reopened Inkscape document on Linux. A fresh agent [completed a separate kit](qa/ADOPTION.md#saltmarsh-ledger-after-the-fix) in 1m 59s. We have no human completion rate, repeat-use result or evidence that the changes reduce transcription errors.

The thresholds below are proposed decisions for a small pilot. Report counts with all starts, the build tested, help given and missing follow-ups. Each row depends on the preceding one. Follow a pair through all three stages while the rest of the pilot runs.

| ID | State | Outcome | Decision |
|---|---|---|---|
| T10 | Next | A designer makes a useful font | On the same version of the Tide log brief, aim for 4 of 5 first-time designers to deliver a named font, changed example, unchanged control, editable project and working kit unaided in 15 minutes. If fewer finish, repair the first repeated obstacle and retest. |
| T11 | Next | A colleague uses and revises it | Aim for at least 3 of those 5 handoffs to reach a correctly reopened document and a separately named revision without coaching. Record the actual app and OS. A wrong font, broken text or missing license blocks wider distribution. |
| T12 | Next | Someone returns by choice | At day seven aim for at least 2 of the 5 pairs to report a second, unprompted task by either person. Use the [return form](https://type.rmbk.me/challenge/#follow-up) or a consented private reply. Count each pair once. If kits work but sit unused, investigate why the old workflow won before adding features. |

Keep the guided public challenge, open-ended workbench trial and **15-minute source challenge** as separate measures. A participant starting from a ready-made page skips environment setup. Preserve both baselines when comparing revisions.

## Family trials when a user brings a task

Pick the first task a user brings. Test it in their existing app. A problem that prevents correct reading, saving or sharing outranks another drawing, source adapter or demo. The [task cards](qa/FIELD-TRIAL.md#checks-for-the-existing-families) define the comparisons.

| ID | State | User and decision | Evidence that changes the plan |
|---|---|---|---|
| Q4 | Next | Make the first recipient’s app dependable | Repeat [the document check](tests/workbench_installed.py) on a recipient’s actual setup. Record install, selection, fallback, save, reopen and copy/paste. Publish support only for tested versions. Add the next OS when a recipient needs it. Keep the [small-size and mark risks](qa/README.md) visible. |
| P4 | Next | A reader keeps a Pairwise fit | Compare the downloaded fit with their current font on matched reading or coding tasks. Track mistakes, ties, reversions and a second use. If they prefer the original, preserve that choice. Investigate reproducible errors before adding switches. Avoid medical or general readability claims. |
| W8 | Next | A teammate can follow a Wayline runbook | Have a recipient identify the right branch with features on and off, then paste the source back unchanged. A wrong direction or lost label takes priority over new junctions. |
| S3 | Next | A reader can act on a Signal chart | Ask for the quantity or trend with and without the font. Require accurate interpretation, readable labels and units, exact text recovery and untouched IDs. Fix confusing encodings before expanding the grammar. |

## Toolkit and testing

These projects stay parked until a specific failure or user need justifies them. Continue the existing correctness, privacy, licensing and reproducibility checks on every relevant change.

| ID | State | Resume when |
|---|---|---|
| Q3 | Parked | A real document exposes a missing geometry check. Capture the failing join, spacing, line break or substitution with its unchanged neighbor. |
| Q5 | Parked | A measured delay, large download or memory cost interrupts a task. Compare build time, size and shaping p50/p95 on that device. Keep [invalid Wayline runs](families/wayline/README.md#checks-and-performance) in the benchmark. |
| A1 | Parked | A tool cannot discover or explain a supported operation through the CLI. Fix the shared contract first. Add MCP only for a demonstrated integration need. |
| A2 | Parked | An onboarding or recovery failure repeats. Give two fresh agents the same broken project and compare completion, time and interventions. Keep agent and human results separate. |
| C2 | Parked | Another team needs an explanation to ship a design. Extend the [three field notes](https://type.rmbk.me/#journal) with a reproducible case, such as a styling boundary breaking an arrow. |
| T6 | Parked | Toolkit 1.0 follows an independent project and handoff, a reviewed software license, a tested upgrade path, documented support and a maintained public API. |

## Fonts and specimens

| ID | State | Resume when |
|---|---|---|
| S2 | Parked | A working dataset needs gaps, longer series or another scale and readers can still recover the numbers. |
| W4 | Parked | A runbook needs turns or vertical joins. Test actual line heights and wrapping before promising support. |
| W5 | Parked | A team uses Wayline and Signal together and needs a shared symbol without changing the meaning of an existing operator. |
| W6 | Parked | Wayline 1.0 follows a tested runbook, documented grammar, fallback examples and an editor compatibility table with named versions. |

Keep Ledger, Marginalia, Diff, Relay, Orbit, Focus and Atlas as studies until someone brings a recurring task the current families cannot handle.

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

## Proven foundations

| ID | State | Milestone | Evidence |
|---|---|---|---|
| T15 | Proven | Public challenge and handoff tools | [Tide log](https://type.rmbk.me/challenge/) starts on the original drawing. [Two browser sessions](tests/challenge_browser.py) check the fixed example, unchanged control, colleague link, ZIP, separate revision, optional calendar reminder and feedback draft. A first agent found the ZIP lost the example. The [repaired proof and editable log](qa/FIELD-TRIAL.md#public-tide-log) also replay with `--brief tide`. [Inkscape on Linux](qa/ADOPTION.md#try-the-handoff) reopened the changed station and unchanged control. Human completion, colleague use and repeat use still need T10–T12. |
| T14 | Proven | Workbench distribution | [Survey Pike](https://type.rmbk.me/survey-pike/) and [Saltmarsh Ledger](https://type.rmbk.me/saltmarsh-ledger/) have live testers, downloads and editable presets. [Browser checks](tests/workbench_presets.py) match the kits from the [single skill](SKILL.md) and editor. [Verify deployment](qa/workbench.py) against the staged output after each Pages update. Keep human adoption separate. |
| T9 | Proven | Visual font workbench · local export | The [editor](toolkit/workbench/) covers 95 characters. [Offline Chromium](tests/workbench_browser.py) edits multiple outlines, compares a draft, decodes both downloads and reproduces the entire kit after reopening. [Compiler checks](tests/test_outlines.py) protect unchanged characters. Human usability and cross-platform installation remain open. |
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
| T8 | Proven | First project · agent trials | [Two independent trials](qa/ADOPTION.md#observations) produced Fen Margins and Sedge. [Replay both catalogs](qa/ADOPTION.md#replay-both-designs). [Tests](tests/test_scaffold.py) exercise named drawings, profile pins and clean rebuilds. [Offline browser checks](tests/starter_browser.py) compare changed and unchanged text, private edits, profile downloads and font bytes. |
| T5 | Proven | Toolkit 0.7 · reproducible releases | The [release commands](README.md#package-a-reproducible-release) include pinned inputs, licenses, compiler snapshot, adapter, profile, generated feature guide and interactive proof. [Source-only comparisons](qa/reproduce.py) cover nine releases. A [fresh agent](qa/HANDOFF.md) followed only the bundled instructions and matched the ZIP, TTF and WOFF2. [Tests](tests/test_bundles.py) reject mismatches before writing. Publication remains explicit. |
| T4 | Proven | Source adapters and migrations | [Five pinned adapters](families/pairwise/adapters.py) map semantic IDs to tags, axes and spacing. [CLI tests](tests/test_migrate.py) exercise inverted tags, source pins and refused loss. [Browser checks](tests/transfer_browser.py) verify the live editor. [All 25,920 previews](qa/probes/transfers.py) agree across Python and JavaScript. |
| T1 | Proven | Toolkit 0.5 · create | [Isolated scaffold tests](tests/test_scaffold.py) generate a family with a licensed source, validate both variants and run the CLI without editing the runner. [Starter](toolkit/starter.py) supports one chosen mapping on IBM Plex Mono Regular. [Inspect four starting choices](toolkit/README.md#create-a-working-family). |
| Q1 | Proven | Compare actual fonts | [Report tests](tests/test_diff.py) cover controls, changed geometry, advances and offsets. [Overlay](tests/test_overlay.py) and [release checks](tests/test_gate.py) cover scaled outlines, feature removal and metrics. [Live example](https://type.rmbk.me/signal/proofs/ss08.html). |
| S1 | Proven | Signal 0.1 · data in text | Regular and Bold with independent progress, trend and status sets. [Grammar](families/signal/README.md) · [drawing and download checks](tests/signal_browser.py) · [raster continuity](tests/signal_raster.py). |

- **Pairwise** offers 32 four-form reading profiles, 1,024 ten-form Inter profiles, 4,128 adaptive profiles and 16 diagram settings in two weights. Reading designs include a custom contextual r. [Fitting engine](toolkit/calibration.js) · [shaping checks](toolkit/proofs.py) · [browser checks](tests/calibration_browser.py).
- **Toolkit 0.4** established the family registry, shared font utilities, verified web outputs and staged builds. [Collection checks](tests/test_collection.py).
