# Independent font checks

Run these from the repository root. Each command prints JSON on success and exits nonzero on failure. The probes use synthetic examples. They do not change the fonts or publish files.

## Prepare the files

```sh
uv sync --locked
./beck build --family wayline
./beck build --family wayline-narrow
./beck build --family signal
./beck site
```

Use the two Wayline weights together. The scripts can also check a pre-Narrow build. If either Narrow TTF exists, the operator checks require the other one. The browser follows the current specimen links and includes Narrow when its site page exists.

## Exercise arrow boundaries offline

```sh
uv run --locked --offline python qa/probes/wire.py
uv run --locked --offline python -m unittest tests.test_operators
```

[Wire Geist's generator](wire_geist.py) supplies 5,000 lines per weight with seed 606. The file includes the original MIT notice and the exact [upstream function](https://github.com/ericclemmons/wire-geist/blob/fc4b5001eb183da17d696d9e82fa7839a86e8d9d/tests/ascii_test.py#L350-L408). Keep both together. No upstream fonts are included.

[The checker](wire.py) recognizes complete runs of operator characters independently of the font compiler. It expects 427 matching lines and 4,573 controls per weight. It checks character coverage, precise glyph substitutions, clusters, offsets and every advance, including Wayline's 600-unit and Narrow's 500-unit cells. A failure gives the zero-based row and input. If the grammar changes, review both the accepted runs and the controls before revising the expected counts.

## Compare Pairwise with another feature freezer

```sh
uv run --no-project --script qa/probes/freeze.py
```

The first run installs the inline pins in isolation. Add `--offline` after `run` to use the cache. [The probe](freeze.py) passes the same prepared Latin fonts and resolved tags to Beck and [OpenType Feature Freezer](https://pypi.org/project/opentype-feature-freezer/1.32.2/) (Apache 2.0). It checks the preferred Unicode character map and shaped examples across every profile, including the inverted tailed-l choice on Source Sans 3.

The freezer can warn on unencoded variants. The comparison covers the single substitutions that Pairwise freezes. Both implementations share the original contextual r. The probe covers the two reading bases. The Plex mixer uses contextual rules and has its own [release checks](../README.md#compare-the-active-releases).

## Compare browser and Python shaping

Use Node.js with npm and a separate Python environment with Playwright. Install Chromium with `python3 -m playwright install chromium` if needed. Set `CHROMIUM_PATH` to select an installed browser.

```sh
npm ci --prefix qa/probes --ignore-scripts --no-audit --no-fund
python3 qa/probes/harfbuzz.py
```

The npm lock pins [HarfBuzzJS](https://github.com/harfbuzz/harfbuzzjs/tree/2c6aa35a4140e067767e0e72970a553af1c9dc39) for this directory. The [browser probe](harfbuzz.py) checks the digest in each current TTF filename. Playwright supplies the fonts, JS, WASM and Python expectations from local files. Unexpected requests fail the test. The default specimens ship none of these extra dependencies.

[The comparison](shaping.js) checks glyph IDs, code-point clusters, advances and offsets. It runs every Pairwise reading profile, both arrow settings on each Wayline weight and all eight combinations of Signal's features. It also shapes every [mixed line](../../families/pairwise/mono.json) in both weights across all 16 profiles. Each fixture is tested with default shaping and with `calt` explicitly on and off. A separate check exercises a UTF-16 surrogate pair. Lookup traces identify the active arrow and sparkline lookups. Their numbers depend on the build. These checks compare two builds of HarfBuzz through different bindings. Use the [raster tests](../../README.md) to inspect pixels.

## Fetch public examples explicitly

```sh
uv run --locked --offline python qa/probes/upstream.py --fetch
```

Here `--offline` applies only to uv. The [probe](upstream.py) requires `--fetch` to run curl over HTTPS. It verifies each pinned SHA-256 digest before parsing. Use `--only operators`, `--only markdown` or `--only sources` to run one check.

- [Iosevka](https://github.com/be5invis/Iosevka/blob/4595c245ef9920be395831573e848cc36ec47b6a/params/ligation-set.toml) and [Fira Code](https://github.com/tonsky/FiraCode/blob/5374c782344b36eaf1dda39247f9140bc653aa98/extras/showcases.txt) contribute 221 distinct examples. Wayline 0.2 changes 14 operators. The [probe](upstream.py) lists all expected matches. All examples stay unchanged on Signal. Missing glyphs or shifts fail the check.
- [Noto Sans Markdown 1.4.0](https://krzyzanowskim.com/notosans-markdown/) supplies a many-to-one test for the font comparison tool. Turning on `calt` changes eight glyphs into six for `**text**`. The report must group both pairs of delimiters correctly and preserve `A-->B`.

## Replay the ten-font comparison

```sh
uv run --locked --offline python qa/probes/upstream.py --fetch --only sources
```

This check needs only the locked environment and curl. It adds eight fonts from a [pinned Google Fonts snapshot](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl) to the two vendored sources. The CLI reads the downloaded TTFs from a temporary directory. Open `dist/compatibility/survey/compatibility.html` or read the adjacent JSON. Both reports omit the original fonts.

At the default axes, six sources pass the sampled checks for all four features. For Wayline arrows, Fira Code occupies the tag and changes the input. Source Code Pro occupies the tag alone. Cascadia Code and JetBrains Mono change the input alone. The check verifies both causes separately on each feature. Select Inconsolata to see how switching on discretionary ligatures can change an otherwise clear result. Inspect fit and script coverage separately before choosing a source.

When updating a pin, review the source, notice and affected examples first. Record any changed expectation in a test. Keep the downloaded files out of the specimen and release ZIP.
