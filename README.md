# Beck Type

An experiment in portable type preferences and testable font production. **Pairwise** is the first study. **Wayline** is the proposed second study for contextual typography. See [the product and architecture scope](SCOPE.md) for the roadmap.

## Try Pairwise

Install [uv](https://docs.astral.sh/uv/) and use Python 3.11 or newer. Run these commands from the repo root.

```sh
uv sync --locked
uv run --locked python becktype.py proof
```

Open `dist/pairwise.html` in a browser. Everything the page needs is embedded. Switch base designs, choose letterforms, try the candidate names and hold the comparison button to see the original forms. The TTF download contains the font used for the selected preview. Save a JSON profile to restore the same preferences or build a matching web font. The name menu changes only the specimen heading.

These are renamed trial subsets of **Inter** and **Source Sans 3**. The pilot uses existing letterforms. It does not establish a new original family or an accessibility benefit.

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
| `inspect` | Read the two registered source adapters and four feature definitions |
| `plan` | Resolve a profile to concrete tags and a short ID without writing files |
| `build` | Validate the source digest and selected forms, emit a static TTF, WOFF2, JSON and font license, then report paths and hashes |
| `check` | Build all 32 TrueType configurations in memory and compare each with 21 HarfBuzz reference cases |
| `proof` | Perform the same checks and create the offline demo in the output directory |

Use `--profile` to substitute a settings file saved by the demo. For example, the sample profile resolves to `1101`. The digits mean barred I, tailed l, single-storey a and slashed zero, in that order. Each digit is 1 for yes and 0 for no. The profile deliberately excludes the reader's text. The short ID is meaningful only alongside the base and this version of the catalog.

Commands print JSON. Expected input and verification failures exit with status 1 and an error object. Bad command-line syntax uses argparse and exits with status 2. Run `plan` before `build` if inspecting changes. Builds replace matching generated filenames within the output directory. There is no publication step.

For the optional browser test, use a Python environment with Playwright and FontTools and a Chromium executable at `/usr/bin/chromium` on Linux. Run `python3 tests/browser_check.py` after `proof`. It renders the generated document in memory and blocks external traffic. It checks mobile and desktop layouts, comparison controls, restoring settings, private text exclusion, and actual TrueType downloads.

## Design notes

The [catalog](catalog.json) records pinned sources, axes, positive cases, unchanged controls and adapters. The adapter tuple is the OpenType tag, the requested Boolean that activates it and the expected glyph when active. A tailed l uses cv05 in Inter and is already the default in Source Sans 3. Changing the base keeps the reader's intent.

The Python pilot subsets a Roman variable font, pins its axes, retains the layout closure and remaps Unicode entries for validated single substitutions. It compares exported glyph indices, clusters, advances and offsets with a reference that enables the corresponding features on the unmodified subset. The WOFF2 check decodes the compressed file before shaping. General contextual shaping, color layers, layout classes and interpolation need dedicated source-level implementations. Do not use this mapping approach for those cases.

The font includes basic Latin text and selected accents and symbols. Missing characters can trigger fallback. Settings can change the width of text. Browser tests do not establish rendering equivalence in every application. The pilot builds at weight 400 and pins Inter's optical size to 14.

## Sources and licensing

| Original | Upstream file | License |
|---|---|---|
| Inter 4.001, Rasmus Andersson and contributors | [Google Fonts blob 047c92f](https://github.com/google/fonts/tree/main/ofl/inter) | [Inter OFL](vendor/inter/OFL.txt) |
| Source Sans 3 3.052, Paul D. Hunt and contributors | [Google Fonts blob d259aa4](https://github.com/google/fonts/tree/main/ofl/sourcesans3) | [Source Sans 3 OFL](vendor/ss3/OFL.txt) |

The fonts and their derivatives use SIL Open Font License 1.1. Keep their license and copyright notices with redistributed files. Adobe reserves the name “Source”. Trial menu names use `PW Lab`, a base ID and the profile ID. The software's public license and product names are pending decisions.
