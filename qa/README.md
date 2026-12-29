# Independent quality checks

Run from the root of a clean Beck Type checkout. These tools are optional for local development. A normal font build works offline after dependency setup.

## Compare the active releases

On Linux x86-64 the [installer](install-tools.sh) fetches [Fontspector 1.9.3](https://github.com/fonttools/fontspector/releases/tag/fontspector-v1.9.3) and [Diffenator3 1.1.4](https://github.com/googlefonts/diffenator3/releases/tag/v1.1.4), verifies the release digests and extracts only the two executables into the ignored build directory. Elsewhere put the native executables on PATH and skip the installer and export lines.

```sh
uv sync --locked
./beck site
./qa/install-tools.sh
export PATH="$PWD/dist/tools:$PATH"
uv run --locked python qa/release.py
```

Review `dist/quality/summary.json` and the full reports beside it. The [audit](release.py) reads the TTF links actually referenced by the current specimens and verifies the digest in each filename. It compares Pairwise reading profiles against their prepared subsets, including the contextual r. The mixer compares each Regular and Bold pair with the two pinned Plex sources, checking that each bank slot names its own style and profile. Static families are compared against the pinned source at the correct weight and width. This comparison isolates changes introduced after preparation. It does not establish that a source or its preparation is error-free.

- Fontspector runs its universal profile with network checks disabled. Every new failure message counts, including repeated ones. The key includes the subject, check, code and full evidence with lines sorted for deterministic list ordering. Errors, incomplete reports and fatal results stop the job. Review warnings in the full reports. Keep the source report when triaging inherited failures.
- Diffenator3 must isolate the changed zero in Pairwise Inter 0000 versus 0001. For each static style, its default samples must retain coverage and rendered glyphs and words. Table changes are recorded. Use the [explicit feature checks](../toolkit/README.md) for opt-in behavior.
- For the mixer the audit measures each stylistic set in the separate Wayline and Signal releases. It combines their measured substitutions on mixed text and compares them with the downloaded profile by glyph name, cluster, advances and offsets. Defaults and explicit `calt` must agree. Disabling `calt` must recover plain Plex. With `calt` off, each selected set must work individually and omitted sets must be inert. The checks include touching tokens, Cyrillic text and malformed controls.
- The [gate tests](../tests/test_release.py) cover changed evidence, duplicated findings, missing reports, stale assets, misassigned profiles and opt-in features that should be active by default. When updating a tool, check its release checksum, JSON schema, diagnostics and the positive control together. Review all source and candidate deltas before accepting the new version.

## Independent shaping

Run the [probes](probes/README.md) against the installed build tools and the generated font files. The randomized diagram cases run offline. Browser parity and the independent feature freezer use isolated, pinned dependencies. The optional operator, Markdown and source checks require explicit network access. Keep third-party fixture data out of releases.

## Continuous checks

[Font quality](../.github/workflows/quality.yml) runs on pushes to main and on pull requests. It builds the specimens and runs the unit tests, Pairwise mixer browser checks, Wire Geist, the freezer, browser parity and the release audit. Download the `type-proofs` artifact for compatibility, feature comparisons and full external reports. A manual workflow run also fetches the digest-pinned operator and Markdown examples and attaches the ten-font comparison in `compatibility/survey/`. The job has read-only repository access and never deploys a site.
