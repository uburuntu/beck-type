# Pairwise instance checks

## Adaptive reading and coding

Build `./beck site` and `./beck proof --family pairwise`. With the dependencies below, run `uv run --locked --with playwright==1.62.0 python qa/instances/studies.py` for [51 chart examples](../../families/pairwise/trials.json). Check all metric templates at the chart’s four resolved sizes and verify an unchanged control for each letter switch. These comparisons establish distinct ink in Chromium. They do not estimate whether a reader notices or prefers it.

[Python tests](../../tests/test_studies.py) cover 4,128 profiles and 24,656 single-setting pairs. Run `uv run --locked --with playwright==1.62.0 python tests/adaptive_browser.py` to reload saved choices, revisit a split and compare the downloaded bytes with a fresh CLI build.

## Ten-form Inter checks

[Pairwise Series X](../../families/pairwise/extended.py) generates a static font locally from ten choices. A visitor entering the hosted Pairwise page with `#extended` downloads one 107,860-byte template. The page carries a 1,423-byte edit program and the [JavaScript compiler](../../toolkit/instances.js). The profile contains only a version, base and named booleans. The build supplies the glyphs, target offsets and checksums.

## Reproduce the comparison

Run from the repository root with Python 3.12 and uv. The probes use system Chromium when available. Otherwise install Playwright's matching browser with the second command.

```sh
uv sync --locked
uv run --locked --with playwright==1.62.0 playwright install --only-shell chromium
./beck site
./beck proof --family pairwise
uv run --locked --with playwright==1.62.0 python tests/extended_browser.py
mkdir -p dist/instances
uv run --locked --with wasmtime==51.0.0 --with playwright==1.62.0 python qa/instances/check.py > dist/instances/check.json
uv run --locked python qa/instances/axes.py > dist/instances/axes.json
```

[CI](../../.github/workflows/quality.yml) includes the two JSON reports in the `type-proofs` artifact. The [browser test](../../tests/extended_browser.py) accepts `--site` and `--proof` paths to individual HTML files. The [compiler probe](check.py) takes `--site` pointing to the collection directory that contains `pairwise/index.html`.

## What must agree

- The published template, executable compiler, catalog and edit program must match the local build. The order of the edit groups determines which bit selects each form.
- The [Python compiler](../../toolkit/instances.py) checks table checksums for all 1,024 profiles. HarfBuzz must match the reference passage with the requested features enabled. [Pair checks](../../toolkit/proofs.py) visit all 5,120 pairs differing in one bit. Every line of the relevant trial and the final passage must change glyph IDs.
- In Chromium the [comparison script](check.js) checks every JavaScript result against the Python digest and compares the WebAssembly output byte for byte with JavaScript. Canvas draws each of `I l a 0 1 3 4 6 9 G` separately at 96 px. Each single switch must change its own bitmap against the all-off profile and leave the other nine identical. This covers 10 positive cases and 90 controls in that browser at one size.
- The browser test follows the actual fitting, export, editing and reload flows. It compares the captured preview bytes, downloaded TTF and CLI rebuild. During the direct ten-form flow, the only hosted asset request is the shared template. Switching to a classic four-form design requests that design’s prebuilt fonts. The offline specimen embeds its assets.

## Why ship the JavaScript version

The [WebAssembly prototype](instance.wat) compiles to 376 bytes with Wasmtime 51.0.0. Its host supplies trusted commands and copies each input and output. Its two initial memory pages total 131,072 bytes, excluding host buffers and decoded browser fonts. In one Chromium 156 run the median per-instance times were 44 µs in JavaScript and 45 µs in WebAssembly. An earlier run measured 106 µs and 98 µs respectively. The latter run's WebAssembly startup took about 8 ms. Machine load can reverse the ranking. JavaScript avoids an extra module, an additional copy into linear memory and a second implementation in the shipping page.

Timings summarize 64 batches of 64 compilations each, after correctness checks. The p50 and p95 values are percentiles of batch averages. They exclude template transfer, hash verification, font loading, shaping and painting. They are observations rather than performance thresholds.

The [variable-font experiment](axes.py) uses ten binary axes and 1,023 GSUB variation records. Its 158,688-byte font matched the reference for all 1,024 endpoint combinations on `Ila013469G modern` in HarfBuzz. A mismatch fails the probe. Intermediate coordinates, native application controls, installation and broader text remain untested. Both prototypes stay in QA.

The current compiler handles disjoint character-map substitutions on a prepared static TrueType source with a shared format 4 Unicode map. It updates fixed-length Windows names and repairs checksums. New contextual rules, overlapping glyph mappings and non-BMP coverage need separate engineering. The browser limits its local cache to 24 faces. The exhaustive Python probe keeps the whole set in memory for pair comparisons.
