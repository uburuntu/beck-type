# Beck Type

[**Draw with Signal**](https://type.rmbk.me/signal/) · [**Try Wayline**](https://type.rmbk.me/wayline/) · [**Narrow**](https://type.rmbk.me/wayline-narrow/) · [**Fit Pairwise**](https://type.rmbk.me/) · [**Feature mixer**](https://type.rmbk.me/#mixer) · [Toolkit](toolkit/README.md) · [Roadmap](PLAN.md) · [Design](DESIGN.md)

Beck Type is a toolkit for creating fonts, checking their behavior and publishing interactive specimens. Our vision is **remarkable fonts, exceptional engineering, and a toolkit other people want to adopt**.

## Make a font

Install [uv](https://docs.astral.sh/uv/) and use Python 3.11 or newer. In a fresh checkout, run the following once to create a project.

```sh
uv sync --locked
./beck new my-font --from plexmono
./beck check --family my-font
./beck build --family my-font
./beck proof --family my-font
```

Open `dist/my-font.html` to compare two real font files, switch the default zero and download either variant. The new project lives in `families/my-font/` and joins collection-wide builds. Use a development checkout for experiments. On systems without a POSIX shell, replace `./beck` with `uv run --locked python becktype.py`.

## Check a candidate source

```sh
./beck compatibility vendor/plexmono/IBMPlexMono-Regular.ttf 'vendor/inconsolata/Inconsolata[wdth,wght].ttf' --out dist/compatibility
```

Open `dist/compatibility/compatibility.html` to compare glyphs, metrics and the effects of existing substitutions. Select Inconsolata and inspect a Wayline arrow with discretionary ligatures turned on. Add `--require wayline.arrows` to fail if the default input or tag is incompatible. The [toolkit guide](toolkit/README.md) covers the CLI and Python API.

## Inspect a change

```sh
./beck build --family signal
./beck diff dist/BeckSignal-Regular.ttf dist/BeckSignal-Regular.ttf --feature ss08 --text '[1254376589]' --out dist/review
```

Open `dist/review/diff.html` to see the actual font at five sizes with the feature off and on. Read `dist/review/diff.json` for the changes in glyphs, outlines and spacing. [Try a published example](https://type.rmbk.me/signal/proofs/ss08.html). For a release check, compare the two versions with `--both-on --feature ss08 --fail-on-change`. The [toolkit guide](toolkit/README.md) describes what the checks measure.

## Signal

**Beck Signal** turns a ten-digit series into a sparkline. [Draw a trend](https://type.rmbk.me/signal/), then copy it. The clipboard contains the original bracketed numbers. Turn on `ss07` for progress bars, `ss08` for sparklines and `ss09` for status marks. [Signal’s guide](families/signal/README.md) includes the exact grammar and a comparison for every set.

## Wayline

**Beck Wayline** draws arrows in plain text. Type `-->`, `---->` or `<-->`. Every character keeps its original cell. In the [live specimen](https://type.rmbk.me/wayline/), edit the source and copy the rendered result to see that the text survives intact.

Install Regular and Bold from **Download family** and enable **Stylistic Set 6** in your app. On the web use `font-feature-settings: "ss06" 1`. Arrows are opt-in. A style change or line break can interrupt a sequence. The [Wayline guide](families/wayline/README.md) covers the grammar, original drawings, setup, tests and benchmark.

[**Wayline Narrow**](https://type.rmbk.me/wayline-narrow/) fits the same grammar to Inconsolata. Six characters take the space of five in Wayline Standard. Enable `ss06` and keep `dlig` off to avoid the native discretionary ligatures. Read the [design and installation notes](families/wayline-narrow/README.md).

## Pairwise

**Beck Pairwise** is the toolkit’s mix-and-match showcase. Four blind comparisons combine reader preferences across two base designs. Read down the two charts or switch between **A only** and **B only** in the same spot. Only one letterform changes per round. Choose A, B or **No preference** to keep the starting shape. Go back to revisit any pair.

After the last choice, try a fresh paragraph and see the shapes you picked for I, l, a and 0. Download the exact TrueType file you saw, save a reusable profile or [fine-tune the shapes manually](https://type.rmbk.me/#manual).

In “modern” the r has a shorter shoulder so it leaves more room before the n. In “river” it keeps its usual outline. Both forms retain the original advance and kerning.

### Build a ten-form reading font

```sh
./beck plan --profile examples/extended.json
./beck build --profile examples/extended.json
```

[Series X](examples/extended.json) adds independent forms for 1, 3, 4, 6, 9 and G to the four reading choices. These six alternates come from Inter. Version 3 profiles use ten named booleans. Versions 1 and 2 still produce their original reading and diagram fonts.

### Combine Wayline and Signal

Open the [feature mixer](https://type.rmbk.me/#mixer) and try unchecking **Sparklines**. The ten digits reappear without moving the temperature. Edit the source, switch weights and use **Show original** to compare. **Download font** always saves your mix. **Save profile** records only the base, style and feature IDs with a version number.

**Letterforms** keeps the choices from the reading test. **Diagrams** works on the equal-width cells of IBM Plex Mono. Switch between the two without losing your work. Each mode can load a saved profile and reopen the appropriate editor. Use **Blind comparison** to see the selected font beside its original on unfamiliar text. The reveal leaves the settings unchanged.

```sh
./beck mix wayline.arrows signal.sparks --weight 700
./beck build --profile examples/mixer.json
```

The first command produces **Beck Pairwise M1010 Bold** with arrows and sparklines. The second builds all four features in Regular. The options in bit order are `wayline.arrows`, `signal.bars`, `signal.sparks` and `signal.status`. The [version 2 profile](examples/mixer.json) records the IDs and style. The CLI writes a TTF, WOFF2, reusable profile and license. Choose a different order and the bytes stay identical.

In a program with contextual alternates enabled, type `A-->B [#######---] [1342769586] (+)`. Selected drawings appear automatically. The characters stay editable and each occupies one cell. With contextual alternates off, the original characters appear. Editors can split shaping at a style boundary. See the [composition guide](toolkit/README.md#compose-cell-features) for individual tags and source checks.

## Build the collection

From the repository root, build the registered families and specimens.

```sh
uv sync --locked
uv run --locked python becktype.py list
uv run --locked python becktype.py build --family signal
uv run --locked python becktype.py build --family wayline
uv run --locked python becktype.py build --family wayline-narrow
uv run --locked python becktype.py proof
uv run --locked python becktype.py site
```

Open `dist/signal.html`, `dist/wayline.html`, `dist/wayline-narrow.html` or `dist/pairwise.html` offline. The Signal and Wayline ZIPs include both TTF and WOFF2 weights, a license, setup notes and a manifest with digests. Edit [the style list](examples/wayline.json) in a separate profile to build a single weight.

In Pairwise, choose a base design before the first answer. In **Manual settings** you can compare with the base design using **Show original**, enter your own passage and restore a saved JSON profile. Start a new blind fitting from there to use those settings as the starting point.

Pairwise uses renamed trial subsets of **Inter** and **Source Sans 3**. The alternatives come from the base designers. The contextual r is a new drawing for each base. This is a tool for exploring individual preferences. Reading benefits have not been measured.

## Reproduce a Pairwise profile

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
| `new` | Create a working family from the pinned starter and register its local manifest |
| `diff` | Compare two uncompressed TrueType files and emit a visual HTML proof and JSON findings |
| `list` | Discover registered families, routes, profile examples and commands |
| `schema` | Print the JSON Schema for a family’s v1 profile |
| `mix` | Build a Pairwise Mono profile from one or more feature IDs and an optional weight of 400 or 700 |
| `compatibility` | Inspect one or more local TrueType sources, report conflicts by feature ID and optionally save a private offline report |
| `inspect` | Read source metadata, features and specimen examples |
| `plan` | Resolve the selected settings or styles without writing files |
| `build` | Validate pinned sources and output fonts, then report file paths and hashes |
| `check` | Check each selected family, including profile, shaping, layout and feature-specific invariants |
| `proof` | Check and write a self-contained HTML demo for each selected family |
| `site` | Build a static `dist/site/` with specimens, curated comparisons, on-demand font files, licenses and `.nojekyll` |

Use `--family` with any ID from `list` to select one project. The collection commands `check`, `proof` and `site` default to all registered families and report results under `families`. The profile commands default to Pairwise for existing workflows.

For Pairwise use `--profile` to substitute a settings file saved by the demo. For example, the version 1 reading profile resolves to `1101`. The digits mean barred I, tailed l, single-storey a and slashed zero, in that order. Each digit is 1 for yes and 0 for no. The profile deliberately excludes the reader's text. The short ID is meaningful only alongside the base and this version of the catalog.

Commands print JSON. Expected input and verification failures exit with status 1 and an error object. Bad command-line syntax uses argparse and exits with status 2. Run `plan` before `build` if inspecting changes. Builds replace matching generated filenames within the output directory. There is no publication step.

## Reuse the blind fitting

The [toolkit guide](toolkit/README.md) covers the session API, chart data and browser adapter. The session can run without the Pairwise compiler, a browser or a server. Pairwise serves 16 profiles for each reading design plus 16 diagram mixes in each of two weights. The hosted site loads files on demand. Its standalone HTML embeds all 64 TTFs. Pairwise 0.201 keeps the 0.200 profiles and glyphs. The patch trims trailing whitespace in the embedded license description. Signal and Wayline 0.101 also give new stylistic sets a single Unicode label. The source OFL files remain unchanged.

## Test the specimen

Run the collection build above first. Use Node.js 18+ for session tests. The browser scripts use a Python environment with Playwright, Pillow and FontTools and Chromium at `/usr/bin/chromium`.

```sh
node --test tests/*.test.cjs
python3 tests/calibration_browser.py
python3 tests/mixer_browser.py
python3 tests/browser_check.py
python3 tests/wayline_browser.py
python3 tests/arrow_raster.py
python3 tests/signal_browser.py
python3 tests/signal_raster.py
python3 tests/diff_browser.py
python3 tests/compatibility_browser.py
```

The specimen browser tests block external traffic and use the offline document and a simulated subdirectory deployment. They exercise the charts, review and editor, check mobile and desktop layouts, verify profile privacy and inspect the actual TrueType downloads.

## Independent QA

On Linux, `python3 tests/installed_fonts.py` checks all 64 Pairwise menu names and styles in a temporary fontconfig directory with `fc-match`. It compares Chromium pixels from four installed examples with the same files loaded directly. The test leaves the system font library untouched.

See the [audit instructions](qa/README.md) for source-relative Fontspector findings and Diffenator3 checks. The [shaping probes](qa/probes/README.md) exercise randomized diagrams, Pairwise exports and client-side HarfBuzz. These tools stay outside the production dependency lock.

## Deployment

Only publish a reviewed collection from a clean output directory. Reports embed fonts and sample text. Keep private comparisons out of the site. The public site is served from the root of the separate `gh-pages` branch. Source commits on `main` do not automatically publish. Build with `uv run --locked python becktype.py site` and run the checks above. For a release, update the Pages checkout with the contents of `dist/site/`, including the hidden `.nojekyll`. Review the diff, keep any existing `CNAME`, commit and push `gh-pages`. Confirm the Pages deployment succeeded, then verify the live HTML and font download match the build. Keep old hashed assets available for clients holding cached HTML.

This GitHub repository uses SHA-256 object IDs. Use a current Git version. The [Cloudflare handoff](CLOUDFLARE.md) records how the custom domain was set up.

## Design notes

The [catalog](families/pairwise/catalog.json) records pinned sources, axes, positive cases, unchanged controls and adapters. The adapter tuple is the OpenType tag, the requested Boolean that activates it and the expected glyph when active. A tailed l uses cv05 in Inter and is already the default in Source Sans 3. Changing the base keeps the reader's intent.

The Python pilot subsets a Roman variable font, pins its axes, retains the layout closure and remaps Unicode entries for validated single substitutions. It compares exported glyph indices, clusters, advances and offsets with a reference that enables the corresponding features on the adapted subset before profile remapping. [The contextual r](families/pairwise/rn.py) is a separate GSUB substitution that inherits kerning from the original glyph. [Dedicated tests](tests/test_rn.py) check its drawing, exceptions, and placement against the unaltered r. The WOFF2 check decodes the compressed file before shaping. General contextual shaping, color layers, layout classes and interpolation need dedicated source-level implementations. Do not use this mapping approach for those cases.

Pairwise reading profiles include basic Latin text and selected accents and symbols. Missing characters can trigger fallback. Settings can change the width of text. Browser tests do not establish rendering equivalence in every application. The reading pilot builds at weight 400 and pins Inter's optical size to 14.

## Sources and licensing

| Original | Upstream file | License |
|---|---|---|
| IBM Plex Mono 2.3, IBM Corp. | [Google Fonts, Regular 0c9770d and Bold 17b406d](https://github.com/google/fonts/tree/main/ofl/ibmplexmono) | [IBM OFL](vendor/plexmono/OFL.txt) |
| Inconsolata 3.001, The Inconsolata Project Authors | [Google Fonts snapshot](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/inconsolata) | [Inconsolata OFL](vendor/inconsolata/OFL.txt) |
| Inter 4.001, Rasmus Andersson and contributors | [Google Fonts blob 047c92f](https://github.com/google/fonts/tree/main/ofl/inter) | [Inter OFL](vendor/inter/OFL.txt) |
| Source Sans 3 3.052, Paul D. Hunt and contributors | [Google Fonts blob d259aa4](https://github.com/google/fonts/tree/main/ofl/sourcesans3) | [Source Sans 3 OFL](vendor/ss3/OFL.txt) |

The fonts and their derivatives use SIL Open Font License 1.1. Keep their license and copyright notices with redistributed files. IBM reserves the name “Plex” and Adobe reserves “Source”. Signal, Wayline and Wayline Narrow each install as a separate family with Regular and Bold styles. Pairwise menu names use `Beck Pairwise`, the series letter (A for Inter, B for Source Sans 3, M for IBM Plex Mono) and the profile ID. A software license has yet to be selected.
