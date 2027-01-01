# Independent quality checks

Run from the root of a clean Glyphry checkout. These tools are optional for local development. A normal font build works offline after dependency setup.

The [external outline trial](OUTLINE-TRIAL.md) records an independent web-game workflow and provides synthetic regression cases. For an original face, use the [type design trials](TYPE-DESIGN.md) to compare unseen text, check spacing and multilingual forms, and test whether someone else can revise the result.

## Check the pixel game trial

[Run the independent file checks](../references/PIXEL_GAME.md#independent-reference-measurements) on an original face, a pinned Pixelify Sans input or its two-letter repair. [Synthetic controls](../tests/test_pixel_game.py) run in the normal test suite. Rendering and design review remain separate.

## Test the first project

For a designer and recipient, use the [field trial](FIELD-TRIAL.md) to check installation, reopening and a second use. The [Survey Pike example](ADOPTION.md#survey-pike-in-the-workbench) includes a repeatable Linux document check.

Use the [timed brief](ADOPTION.md#brief) with a new participant. The [replay](ADOPTION.md#replay-both-designs) exercises both field-note catalogs, including the keyboard and download checks. Replaying a known solution cannot measure a first encounter. Use the [scaffold tests](../tests/test_scaffold.py) to check invalid edits, retained controls, saved profiles and source-only rebuilds.

## Rebuild the release collection

```sh
uv sync --locked
uv run --locked python qa/reproduce.py
uv run --locked --with playwright==1.62.0 python tests/bundle_browser.py dist/releases/*/*.zip
```

The [reproduction check](reproduce.py) builds the four Pairwise profile generations on every supported source, both Wayline widths and Signal. For each release it checks the sidecar, copies only the compiler inputs and saved profile into an empty directory and runs the pinned build offline in a fresh environment. A different time zone, hash seed and a path containing spaces exercise the packaging assumptions. No prebuilt font, adapter export, specimen or manifest enters the second build. The test compares the entire archive and names differing files. It only runs code from the current trusted checkout.

The [independent handoff](HANDOFF.md) records the first cold-cache rebuild. The [quality workflow](../.github/workflows/quality.yml) runs the automated check on a fresh runner and attaches only its `release-digests` report. Inspect `dist/releases/reproducibility.json` for per-archive, compiler and font digests. The [offline browser test](../tests/bundle_browser.py) checks the embedded fonts, controls, feature changes and downloaded bytes at desktop and phone widths. It also tries a damaged font digest. [CLI tests](../tests/test_bundles.py) exercise malformed requests, input ordering and a repackaged foreign compiler. The [scaffold check](../tests/test_scaffold.py) releases a newly generated family.

## Compare the active releases

On Linux x86-64 the [installer](install-tools.sh) fetches [Fontspector 1.9.3](https://github.com/fonttools/fontspector/releases/tag/fontspector-v1.9.3) and [Diffenator3 1.1.4](https://github.com/googlefonts/diffenator3/releases/tag/v1.1.4), verifies the release digests and extracts only the two executables into the ignored build directory. Elsewhere put the native executables on PATH and skip the installer and export lines.

```sh
uv sync --locked
./beck site
./qa/install-tools.sh
export PATH="$PWD/dist/tools:$PATH"
uv run --locked python qa/release.py
```

Review `dist/quality/summary.json` and the full reports beside it. The [audit](release.py) reads the TTF links actually referenced by the current specimens and verifies the digest in each filename. It compares Pairwise reading profiles against their prepared subsets, including the contextual r. For Series X it audits the two extremes of the published template against the extended Inter subset. The [instance probe](instances/README.md) checks all 1,024 files separately for build, shaping and compiler agreement. The mixer compares each Regular and Bold pair with the two pinned Plex sources, checking that each bank slot names its own style and profile. Static families are compared against the pinned source at the correct weight and width. This comparison isolates changes introduced after preparation. It does not establish that a source or its preparation is error-free.

- Series R and C each publish four [adaptive templates](../families/pairwise/studies.py). The audit matches every linked file and ordered edit program to a fresh build. It checks shaping and Fontspector results with the remaining forms all off and all on, for 16 exports in total. Series R compares both spacing options to Inter at the matching optical size before extra spacing. Series C uses Inconsolata at each matching weight and width. The `adaptive-*-prepared.json` reports record those six baselines.
- The prepared sources have known findings. Inter at optical size 24 includes a combining mark (`uni0347`) reaching six units below the Windows descent. Check it for clipping in applications using those bounds. Inconsolata carries PANOSE, case coverage, empty `.notdef`, nested component and dropout findings. These appear in the prepared sources and their exports. A clean comparison measures newly introduced failures.
- Fontspector runs its universal profile with network checks disabled. Every new failure message counts, including repeated ones. The key includes the subject, check, code and full evidence with lines sorted for deterministic list ordering. Errors, incomplete reports and fatal results stop the job. Review warnings in the full reports. Keep the source report when triaging inherited failures.
- Diffenator3 must isolate the changed zero in Pairwise Inter 0000 versus 0001. For each static style, its default samples must retain coverage and rendered glyphs and words. Table changes are recorded. Use the [explicit feature checks](../toolkit/README.md) for opt-in behavior.
- For the mixer the audit measures each stylistic set in the separate Wayline and Signal releases. It combines their measured substitutions on mixed text and compares them with the downloaded profile by glyph name, cluster, advances and offsets. Defaults and explicit `calt` must agree. Disabling `calt` must recover plain Plex. With `calt` off, each selected set must work individually and omitted sets must be inert. The checks include touching tokens, Cyrillic text and malformed controls.
- The [gate tests](../tests/test_release.py) cover changed evidence, duplicated findings, missing reports, stale assets, misassigned profiles and opt-in features that should be active by default. When updating a tool, check its release checksum, JSON schema, diagnostics and the positive control together. Review all source and candidate deltas before accepting the new version.

## Review drawing changes

```sh
./beck site
uv run --locked python qa/visual.py
uv run --locked python qa/visual.py --case BeckWayline-Regular
```

The [drawing check](visual.py) opens current TTF links, verifies the filename digests and shapes fixed examples with HarfBuzz using language `und`. It covers both extremes of each reading series, the full Plex mix and both weights of Wayline, Narrow and Signal. The [baseline](visual-baseline.json) records the outlines selected by those examples. Each glyph row stores the cluster index, x and y advances, x and y offsets and SVG path in font units. The check also compares the units per em, ascender, descender and line gap. Renaming the font or renumbering identical glyphs has no effect. A change in path construction can trigger review even if the rendered pixels look similar. Keep testing hinting, seams, clipping and application behavior separately.

Open `dist/visual/index.html` or read `dist/visual/changes.json`. On a pull request these are in the `visual/` directory of the `type-proofs` artifact, including on a failed comparison. The report puts unexpected changes first, gives the affected glyph positions, shows a shared-baseline overlay and lists the commands to reproduce the result. A single-case run replaces the local report with just that example. Use a different `--out` directory to keep the full report.

When a change is intentional, examine the full proof. Explain the change and stage a new snapshot with a command such as this one.

```sh
uv run --locked python qa/visual.py --propose "Increase the weight of the arrowhead at the tip"
```

A mismatch still exits with status 1. Examine `dist/visual/proposal.json` and the proof together. After checking all affected samples, copy the proposal to `qa/visual-baseline.json`, run the full check again and include the baseline diff with the drawing change. A pull request compares the test merge against its first parent when that parent contains a snapshot. It requires a new explanation for baseline changes and still displays those changes for review. The [gate tests](../tests/test_visual.py) include a one-unit outline edit, an advance change, a metadata control and an unapproved candidate.

## Independent shaping

Run the [probes](probes/README.md) against the installed build tools and the generated font files. The randomized diagram cases run offline. Browser parity and the independent feature freezer use isolated, pinned dependencies. The optional operator, Markdown and source checks require explicit network access. Keep third-party fixture data out of releases.

## Continuous checks

[Font quality](../.github/workflows/quality.yml) runs on pushes to main and on pull requests. It builds the specimens and runs the unit tests, Pairwise mixer browser checks, Wire Geist, the freezer, browser parity and the release audit. Download the `type-proofs` artifact for compatibility, feature comparisons and full external reports. A manual workflow run also fetches the digest-pinned operator and Markdown examples and attaches the ten-font comparison in `compatibility/survey/`. The job has read-only repository access and never deploys a site.
