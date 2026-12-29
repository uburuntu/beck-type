# Beck Type • Product and engineering scope

**Progress through toolkit 0.4** — [Pairwise](https://type.rmbk.me/) and [Wayline](https://type.rmbk.me/wayline/) now share the CLI, output staging, shaping checks, web and offline publishing. Wayline 0.100 adds three opt-in arrow sequences in Regular and Bold. [Measured performance and limitations](families/wayline/README.md) include the cost of operator-heavy text. The [toolkit](toolkit/README.md) supports trusted family packages. Native editor and cross-platform testing remain open. The plan below records the original milestones.

**Decision proposed** — Build a toolkit for shipping a typographic idea as a tested font, an interactive specimen and a reproducible source project. Start with type designers who can edit a font but lose time connecting sources, features, tests, a website and releases. Give agents the same interface and evidence a maintainer uses.

**The first success** — A designer starts with a licensed source, adds one behavior, sees it in the actual output font, inspects a failing example, fixes it and shares a working specimen. The next designer can reuse that behavior on a compatible family.

## Brand and distribution

Use **Beck Type** as the working collection name. **Beck Pairwise** and **Beck Wayline** are siblings with distinct design briefs. Give each a separate installable family name. Keep weights, widths and italics within a family so font menus and style linking behave predictably. Keep the neutral project IDs `pairwise` and `wayline` stable through naming changes.

The pilot previews eight candidates. My first choice is Beck Pairwise because it identifies the maker and describes the comparison interaction. Pairwise by Beck Type is the shorter alternative for menus. Check family name conflicts, software registries, domains and relevant trademarks before a public launch. No clearance or publication is implied.

## What to borrow from Django

| Familiar convention | Font workflow | Acceptance criterion |
|---|---|---|
| Start a project | Generate a small source tree with a starter font, exact dependency versions, provenance and one passing specimen | A fresh checkout builds offline after dependencies are cached |
| Reusable apps | Add a feature with its own source edits, examples, exceptions, proof and dependencies | A second compatible font can adopt it without editing the framework |
| Models and migrations | Keep a versioned description of choices, expected glyphs and layout rules. Supply a previewable upgrade between versions | A saved profile either keeps its meaning or gets a precise compatibility error |
| System checks | Validate licenses, source coverage, interpolation, glyph references and feature conflicts before compiling | An incompatible source fails before any release files change |
| Development server | Rebuild affected artifacts and show actual font files in a live specimen | Show exactly which case changed and why |
| Test runner | Exercise shaping, geometry, rasterization and browser behavior from a shared collection of examples | A failing case has a one-command reproduction and an inspectable comparison |
| Admin | Offer a local desk for reviewing specimen differences, design decisions and release notes | A maintainer can inspect a visual change without writing code |

## The central object is a tested feature

Model what a reader wants in plain language. Bind it to a specific version of each supported typeface. The same tag can select different shapes in different families. A desirable shape can already be the default.

| Choice | Inter 4.001 | Source Sans 3 3.052 | Positive example | Must stay unchanged |
|---|---|---|---|---|
| Barred capital I | cv08 on | cv01 on | I Í Î Ï | l1, vertical bar |
| Tailed lowercase l | cv05 on | cv04 off | l, ll, élève | I1 |
| Single-storey a | cv11 on | cv02 on | a á à ä å | A o e g |
| Slashed zero | zero on | cv19 on | 0 00 010 | O Q o 123 |

This table is specific to the two pinned Roman files. Each feature should declare an ID and version, supported scripts, source requirements, optional interactions, examples, exceptions, permissible metric changes, and a visual proof at reading size. The adapter supplies editable glyph or layout changes. The core validates the plan, runs the backend and checks the resulting files. A missing adapter should identify the choice and supported alternatives.

A reader profile stores semantic answers. A release also records exact source digests, adapter versions, compiler options, tool versions, build results and licenses. This separation lets a reader keep a preference when moving to a different family while a designer can reproduce an earlier release.

## Two deliberately different products

### 01 • Pairwise

**Built in the pilot.** Two open-source base families, one regular weight, four independent choices, 32 combinations. The offline specimen shows the actual downloadable TrueType bytes. Each exported test family has a unique name. The CLI builds a matching WOFF2 and a settings file. The profile contains no passage text. This is a study of existing alternates. It establishes the workflow while leaving the original design work for the next milestone.

**First original release.** Choose one base after comparing small sizes, then give Pairwise its own drawing language. Start with one custom pair such as `rn` in “modern” alongside “modem”. Draw an alternate terminal on the r, test the join at 14, 18 and 32 px, and check the unaffected r in “river”. Include accented forms, units and text from real use. Check the effect on line breaks. Avoid promising fixed widths for a proportional design. In Inter, the upright and barred capital I have different advances.

**The fitting experience.** Show two unlabeled renderings of the same passage, changing a single choice. Alternate which side receives the change and offer “no preference”. Compare at matched x-height and baseline spacing when crossing families. Confirm the chosen profile on an unseen passage. Keep style preferences separate from optional reading speed and accuracy measurements. Save choices locally and permit export, restore and reset.

**Release gate.** One person can make an informed preference, download the profile and install a font whose default glyphs match the specimen. Verify real installation, menu names, selections and copy/paste on Windows and macOS. Add cross-browser tests and native-app evidence. Treat this as an individual preference tool. See [Wallace et al.](https://doi.org/10.1145/3502222) and [Kuster et al.](https://doi.org/10.1007/s11881-017-0154-6) for the evidence boundary.

### 02 • Wayline

**Next test of the architecture.** Build it independently in a monospaced source. Start with a single opt-in feature for `-->`, `---->` and `<-->`. Use contextual start, middle and end shapes that retain the original number of advances. The initial grammar should explicitly cover ordinary tokens, no-match runs, partial typing, adjacent punctuation and mixed operators.

**First proof.** The same runner must check total width, the geometry of each join and unchanged underlying text. Include normal prose, `a-b`, `- >`, `<!--`, Markdown links, incomplete delimiters, wrapped lines and runs split by a style change. Test seams at fractional zoom, low pixel densities and different weights. Expose the source and the rendered result side by side. Use Fira Code’s [arrow rules](https://github.com/tonsky/FiraCode/blob/master/features/calt/hyphen_arrows.fea) and [shaping measurements](https://github.com/tonsky/FiraCode/blob/master/docs/calt_performance.md) as references.

**Expansion gate.** After arrows pass, add bounded labels and the first single-line flowchart. Layout engines can split a shaping run. A font cannot reliably infer shapes across separate runs or multiple lines. Limit the advertised grammar to proven cases and provide a graceful plain-text fallback. The framework passes this test when Wayline adds a feature package and a specimen template without any font-name conditional in the core.

## Build on the existing ecosystem

| Existing capability | Integration decision |
|---|---|
| [Fontra](https://github.com/fontra/fontra), Glyphs and UFO editors | Designers keep their editors. Support UFO plus designspace and feature files first, then add direct Glyphs projects if demanded |
| [FontTools](https://github.com/fonttools/fonttools), [fontmake](https://github.com/googlefonts/fontmake), [fontc](https://github.com/googlefonts/fontc) | Keep Python for orchestration and use FontTools for inspection. Begin source compilation with fontmake. Benchmark fontc on identical supported sources before adding a second backend |
| [gftools Builder](https://github.com/googlefonts/gftools/tree/main/Lib/gftools/builder), [Fontship](https://github.com/theleagueof/fontship), [Google Fonts project template](https://github.com/googlefonts/googlefonts-project-template) | Reuse working build recipes, CI and packaging. Let a project adopt a single proof without changing its build |
| [HarfBuzz](https://github.com/harfbuzz/harfbuzz), [FontBakery shaping checks](https://github.com/fonttools/fontbakery/blob/main/examples/shaping.md), [Fontspector](https://github.com/fonttools/fontspector) | Use HarfBuzz for behavior, exchange supported shaping fixtures and apply a pinned standards profile to final files |
| [Diffenator3](https://github.com/googlefonts/diffenator3) | Compare candidate and accepted releases. Show differences in outlines, metrics and rendered text in the same review |
| [FontForge MCP](https://github.com/LHxis/fontforge-mcp) | Learn from its agent editing tools. Expose a thin MCP interface over the same versioned commands once stable |

The opportunity is reuse across projects. One design decision should yield a font change, a regression case, an explanation for an agent and a live example for readers. Existing compilers and editors already do a great deal of the work.

## Agent interface

The pilot implements `schema`, `inspect`, `plan`, `build`, `check` and `proof`. See [README](README.md) for current commands. The proposed 1.0 contract below extends those commands.

1. **Discover.** A versioned JSON catalog describes supported tasks, schemas, examples, required inputs, declared effects and output artifacts. Each task can run without a display, network, prompts, model API or MCP client once dependencies and inputs are available.
2. **Plan.** Report affected files, exact inputs, unsupported features, conflicts, predicted cache hits and any source edits. Separate read-only evaluation from writes. Attach the input digest to the plan to prevent stale edits.
3. **Build.** Write to an isolated staging directory. Pin tool versions and timestamps, track content hashes and promote a complete bundle only after checks succeed. Plugins declare file and network requirements. Treat untrusted project data as data. Enable executable extensions only in an explicitly trusted build environment.
4. **Inspect failures.** Return stable error codes with case ID, filename or JSON pointer, expected and actual glyphs, advances, offsets, proof image paths and the smallest reproducer. Preserve a short human summary. Keep machine output on stdout and logs on stderr.
5. **Review.** Gather before-and-after proofs, intended changes, unexpected changes and remaining manual checks. Agents can propose edits and regenerate evidence. A type designer decides which drawing is preferable. Record approvals against artifact digests.
6. **Release.** Generate a local release bundle by default. Publication is a separate explicit action. The CLI, Python library, editor integrations and future MCP server share one implementation.

**Acceptance test for agent readiness** — Give a fresh agent only the repository, a supported source and the request “enable a barred I, keep 1 unchanged, produce a proof.” It must discover the workflow, generate a diff, pass both cases and return artifact paths without prose-only instructions. Run this test with two independent clients and inject a bad mapping to check recovery.

## Performance and quality budgets

Proposed targets, to be measured on a named reference machine with locked inputs and a published benchmark script.

| Task | Initial target or release condition |
|---|---|
| Change one reader setting in the loaded specimen | Under 100 ms at p95, no network |
| Warm build with no source changes | Under 500 ms at p95, zero compiler invocations |
| Edit one feature in a small static family | First updated proof in under 2 seconds at p95 after warm-up |
| Shape a representative 100,000-character corpus | Report p50 and p95 with feature on and off. Investigate any slowdown over 10% |
| Repeat a clean build | Identical artifacts for the same platform and locked backend. Compare shapes and metrics across different backends |
| Type quality | Zero unexplained coverage, shaping or spacing changes. Review hinting, raster evidence and line breaks at actual sizes |

Measure cold and warm runs separately. Cache source inspection, normalized glyph data, family instancing and proof assets by input hashes. Use a dependency graph to rerun only affected tasks. Benchmark before moving any hot path into Rust.

The pilot deliberately embeds all 32 combinations in one offline file. Ten binary choices would create 1,024 variants per base. For the next release, preview choices with the original feature tables and compile only requested downloads locally. Verify sampled preview-to-export equivalence continuously and all supported combinations when practical.

## Order of work

| Milestone | What closes it |
|---|---|
| 0.1 • Feasibility, implemented | Static trial exports, two adapters, JSON profile, offline specimen and repeatable checks |
| 0.2 • Pairwise identity | One newly drawn feature from editable source, blind comparisons, install verification and provenance |
| 0.3 • Wayline | A contextual arrow feature outside the Pairwise implementation, with positive and negative examples and join tests |
| 0.4 • Framework extraction | A third party can add a supported behavior through a small package and run it locally with the standard CLI |
| 1.0 • Public adoption | Stable schemas, migration guide, reproducible examples, supported platform matrix, accessibility review, versioned docs, contributor guide, reviewed code license and two independently built external projects |

For early adoption, publish a five-minute walkthrough, a gallery of reusable features, a small reproducible benchmark and honest failure cases. The strongest demonstration would be an outside designer adding a feature without our help. Defer a new drawing editor, an AI outline generator, a hosted marketplace and multi-line diagram layout. They do not test the core product promise.
