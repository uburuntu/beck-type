# Beck Type

[**Try Beck Pairwise**](https://type.rmbk.me/) · [Product scope](SCOPE.md) · [Specimen design](DESIGN.md)

**Beck Pairwise** starts with four blind comparisons. Read down the two charts or switch between **A only** and **B only** in the same spot. Only one letterform changes per round. Choose A, B or **No preference** to keep the starting shape. Go back to revisit any pair.

After the last choice, try a fresh paragraph and see the shapes you picked for I, l, a and 0. Download the exact TrueType file you saw, save a reusable profile or [fine-tune the shapes manually](https://type.rmbk.me/#manual).

In “modern” the r has a shorter shoulder so it leaves more room before the n. In “river” it keeps its usual outline. Both forms retain the original advance and kerning.

Beck Type is the toolkit behind this experiment. Wayline is the proposed second study for contextual typography.

## Try Pairwise

Install [uv](https://docs.astral.sh/uv/) and use Python 3.11 or newer. Run these commands from the repo root.

```sh
uv sync --locked
uv run --locked python becktype.py proof
```

Open `dist/pairwise.html` in a browser. Everything the page needs is embedded. Choose a base design before the first answer. In **Manual settings** you can compare with the base design using **Show original**, enter your own passage and restore a saved JSON profile. Start a new blind fitting from there to use those settings as the starting point.

These are renamed trial subsets of **Inter** and **Source Sans 3**. The alternatives come from the base designers. The contextual r is a new drawing for each base. This is a tool for exploring individual preferences. Reading benefits have not been measured.

## Reproduce a profile

```sh
uv run --locked python becktype.py schema
uv run --locked python becktype.py inspect
uv run --locked python becktype.py plan --profile examples/reader.json
uv run --locked python becktype.py build --profile examples/reader.json --out dist
uv run --locked python becktype.py check
uv run --locked python -m unittest discover -s tests -v
```

| Command | Behavior |
|---|---|
| `schema` | Print the JSON Schema for a v1 profile |
| `inspect` | Read the source adapters, feature definitions and fitting rounds |
| `plan` | Resolve a profile to concrete tags and a short ID without writing files |
| `build` | Validate the source digest and selected forms, emit a static TTF, WOFF2, JSON and font license, then report paths and hashes |
| `check` | Build all 32 TrueType configurations in memory and compare each with 23 HarfBuzz reference cases, then check contextual behavior and 64 one-setting comparisons |
| `proof` | Perform the same checks and create the offline demo in the output directory |
| `site` | Build a static `dist/site/` with a small HTML document, on-demand font files, license texts and `.nojekyll` |

Use `--profile` to substitute a settings file saved by the demo. For example, the sample profile resolves to `1101`. The digits mean barred I, tailed l, single-storey a and slashed zero, in that order. Each digit is 1 for yes and 0 for no. The profile deliberately excludes the reader's text. The short ID is meaningful only alongside the base and this version of the catalog.

Commands print JSON. Expected input and verification failures exit with status 1 and an error object. Bad command-line syntax uses argparse and exits with status 2. Run `plan` before `build` if inspecting changes. Builds replace matching generated filenames within the output directory. There is no publication step.

## Reuse the blind fitting

The [toolkit guide](toolkit/README.md) covers the session API, chart data and browser adapter. The session can run without the Pairwise compiler, a browser or a server. The Pairwise site resolves the reader’s choices to one of 16 prebuilt profiles per base design. Toolkit 0.3 reuses the 0.2 font binaries.

## Test the specimen

Generate both `proof` and `site` first. Use Node.js 18+ for session tests. The browser scripts use a Python environment with Playwright and FontTools and Chromium at `/usr/bin/chromium`.

```sh
node --test tests/calibration.test.cjs
python3 tests/calibration_browser.py
python3 tests/browser_check.py
```

Both browser tests block external traffic and use the offline document and a simulated subdirectory deployment. They exercise the charts, review and editor, check mobile and desktop layouts, verify profile privacy and inspect the actual TrueType downloads.

## Deployment

The public site is served from the root of the separate `gh-pages` branch. Source commits on `main` do not automatically publish. Build with `uv run --locked python becktype.py site` and run the checks above. For a release, update the Pages checkout with the contents of `dist/site/`, including the hidden `.nojekyll`. Review the diff, keep any existing `CNAME`, commit and push `gh-pages`. Confirm the Pages deployment succeeded, then verify the live HTML and font download match the build. Keep old hashed assets available for clients holding cached HTML.

This GitHub repository uses SHA-256 object IDs. Use a current Git version. The [Cloudflare handoff](CLOUDFLARE.md) records how the custom domain was set up.

## Design notes

The [catalog](catalog.json) records pinned sources, axes, positive cases, unchanged controls and adapters. The adapter tuple is the OpenType tag, the requested Boolean that activates it and the expected glyph when active. A tailed l uses cv05 in Inter and is already the default in Source Sans 3. Changing the base keeps the reader's intent.

The Python pilot subsets a Roman variable font, pins its axes, retains the layout closure and remaps Unicode entries for validated single substitutions. It compares exported glyph indices, clusters, advances and offsets with a reference that enables the corresponding features on the adapted subset before profile remapping. [The contextual r](pairwise_rn.py) is a separate GSUB substitution that inherits kerning from the original glyph. [Dedicated tests](tests/test_rn.py) check its drawing, exceptions, and placement against the unaltered r. The WOFF2 check decodes the compressed file before shaping. General contextual shaping, color layers, layout classes and interpolation need dedicated source-level implementations. Do not use this mapping approach for those cases.

The font includes basic Latin text and selected accents and symbols. Missing characters can trigger fallback. Settings can change the width of text. Browser tests do not establish rendering equivalence in every application. The pilot builds at weight 400 and pins Inter's optical size to 14.

## Sources and licensing

| Original | Upstream file | License |
|---|---|---|
| Inter 4.001, Rasmus Andersson and contributors | [Google Fonts blob 047c92f](https://github.com/google/fonts/tree/main/ofl/inter) | [Inter OFL](vendor/inter/OFL.txt) |
| Source Sans 3 3.052, Paul D. Hunt and contributors | [Google Fonts blob d259aa4](https://github.com/google/fonts/tree/main/ofl/sourcesans3) | [Source Sans 3 OFL](vendor/ss3/OFL.txt) |

The fonts and their derivatives use SIL Open Font License 1.1. Keep their license and copyright notices with redistributed files. Adobe reserves the name “Source”. Trial menu names use `Beck Pairwise`, the series letter (A for Inter or B for Source Sans 3) and the profile ID. A software license has yet to be selected.
