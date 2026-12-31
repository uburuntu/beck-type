# Deliver one web face

Build `cargo build --locked`, then `uv sync --locked`. Activate the
environment in each shell so isolated python3 sees FontTools, uharfbuzz and Brotli.

```sh
. .venv/bin/activate
export PATH="$PWD/target/debug:$PATH"
glyphry web meridian/expanded.json my-kit
glyphry inspect my-kit/font.woff2 'Łukasz'
glyphry web my-kit/recipe.json another-kit
```

Start with an OFL face whose terms permit redistribution and subsetting.
Check attribution and reserved names yourself. Use a static Regular 400
TTF or a single variable weight axis spanning 400–600. The operation keeps
internal names, all layout features by default and license metadata and restricts variable
weight to 400–600. Place base.ttf and its OFL.txt next to your JSON recipe.
Copy [the example](meridian/full.json), setting both digests with
`sha256sum base.ttf OFL.txt`. Family sets the CSS alias. Required is a
string of mandatory **direct** mappings. Use synthetic examples because
the recipe travels with the kit. Ranges are inclusive decimal codepoint
pairs. An empty list retains all mappings. The compiler reports upstream
gaps separately from omitted ranges. It decodes the WOFF2 and compares
the reopened map before generating CSS. Verify shaping separately per
script, including decomposed input and a known missing letter.

Serve the kit over local HTTP. Some browsers block file URLs. From the
same shell, run the following and visit <http://127.0.0.1:8000/> to edit
preview text. Stop the server with Ctrl+C.

```sh
python3 -m http.server --bind 127.0.0.1 --directory my-kit 8000
```

Keep font.css, font.woff2 and OFL.txt together for deployment. Include
`<link rel="stylesheet" href="./font.css">` then specify the recipe family
on the intended elements, including code and form fields. Keep the entire
kit privately for future edits. Build each change into a new directory.

See the [Sprout Log handoff](sprout/) for a second creator's static
Regular kit with customized preview, installation steps and font checks.
The generator never overwrites an existing destination.

## Fit a byte budget and retain the page

Set `max_bytes` to the maximum allowed size of font.woff2 alone. Add
individual letters or symbols outside your ranges with `include`. Each
must exist in the source. The [Lantern Bay recipe](meridian/lantern/greek.json)
uses both fields and carries a hand-drawn map through a Greek extension.

```sh
mkdir map
cp meridian/base.ttf meridian/OFL.txt map/
cp meridian/lantern/greek.json meridian/lantern/index.html meridian/lantern/chart.css map/
glyphry web-plan map/greek.json
glyphry web map/greek.json coast
```

Check `ready` even if the planning command succeeded. A required character
in `source_missing` needs another source or new artwork. If it appears in
`excluded_by_ranges`, widen the range or add that character to `include`.
With coverage in place, `web-plan` actually builds and reopens each layout
in memory. Compare `bytes`, `remaining`, `over_by` and `omitted_features`.
Decide which shaping behavior matters for the project before exporting.
The exporter refuses to exceed the cap, even by one byte.

Use `"preview_files": ["index.html", "chart.css"]` to keep hand edits.
Only listed files travel with the generated kit. Paths are relative to
the recipe directory and may contain subfolders. Supply regular files
without symlinks. The compiler reserves the kit's generated filenames
except for index.html. It records each file's digest in `preview_sha256`.
Omit index.html for a fresh generated preview. Edit your custom files in
`coast` and run `glyphry web coast/recipe.json coast-v2` for a new copy.
Review custom pages before opening them. The compiler copies their bytes
unchanged, including any scripts or external links.

[![Night shift, a radio notebook with a variable font for the code and callsigns](meridian/radio/desktop.png)](meridian/radio/)

[Try the Night shift notebook](meridian/radio/). A second creator used the
installed guide to fit 1,363 characters, the slashed zero and code
ligatures under 74,000 bytes. Turn the dial with the arrow keys. The
browser check toggles each setting and confirms that both the change and
the restoration are visible.

## Choose OpenType features

The optional `layout` field selects which features the subsetter should
keep. The default is `"all"`. Supplying a profile explicitly also reports
`features` and `omitted_features` from the decoded WOFF2 and the source.
A retained tag can cover fewer letters than in the original. Check your
own strings, language and feature settings after delivery.

| Layout | Features requested | Full Meridian · 1,363 mappings |
| --- | --- | ---: |
| `all` | All source features | 79,832 B |
| `code` | FontTools defaults, required script features and slashed zero | 72,940 B |
| `text` | The code selection without contextual alternates (`calt`) | 58,444 B |

The compact profiles can omit stylistic sets, character variants and
other optional features. For JetBrains Mono, `text` keeps the slashed
zero and accent placement in the tested labels. It changes how code
such as `->` and `!=` looks. If the source requires `calt`, the compiler
rejects `text`. To show the alternate zero, request
`font-feature-settings: "zero" 1` in CSS on the relevant labels. Check
that the selected font provides it.

[Run the profile comparison](meridian/profiles.py) with
`python3 meridian/profiles.py`. It checks the decoded fonts at weights
400, 500 and 600, including code operators, localized forms, individual
marks and stacked accents.
