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
Check attribution and reserved names yourself. By default use a static
Regular 400 TTF or a single variable weight axis spanning 400–600.
The default restricts weight to that range. To use the full source
design, [preserve the axes](#keep-a-variable-face-intact).
The compiler keeps internal names, license metadata and, by default,
all layout features. Place base.ttf and its OFL.txt next to your JSON recipe.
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

## Keep a variable face intact

Set `"variations": "preserve"` for a full variable design or a static
weight such as 700. This skips weight instancing. The compiler checks the
reopened axis records, named instances and mapping curves byte for byte.
The profile's `axes` map lists each minimum, default, maximum and hidden
flag. The CSS advertises the source weight and width ranges. Static
weights, widths and italic or oblique styles use the face metadata.
Variable `ital` and `slnt` axes are currently unsupported.

The [aquarium recipe](meridian/nori/recipe.json) uses these fields together.

```json
{
  "variations": "preserve",
  "layout": "code",
  "keep_features": ["tnum", "zero", "cv11"],
  "max_bytes": 60000
}
```

Run `glyphry inspect base.ttf 'a 01'` for the available axes and features.
`keep_features` adds four-character tags to any profile. Each must exist
in the source and in the final selection. The compiler rejects duplicates
and dropped tags, even if the size target was met. A tag can remain after
some of its substitutions are removed. Check the text you intend to use.

Apply the choices on your page. This example pairs a single-storey **a**
at the heavy end of Inter with a clock in tabular figures.

```css
h1 {
  font-family: 'Nori', sans-serif;
  font-weight: 900;
  font-optical-sizing: none;
  font-variation-settings: "opsz" 32;
  font-feature-settings: "cv11" 1;
}
time {
  font-family: 'Nori', sans-serif;
  font-weight: 500;
  font-optical-sizing: none;
  font-variation-settings: "opsz" 14;
  font-variant-numeric: tabular-nums slashed-zero;
}
```

Match those settings in a [proof](LABELS.md). For a browser using
`font-optical-sizing: auto`, verify the effective optical size separately.

```sh
glyphry proof kit/font.woff2 'Flapjack octopus' display.svg \
  --axis wght=900 --axis opsz=32 --feature cv11=1
glyphry proof kit/font.woff2 '11:00 – 20:00' clock.svg \
  --axis wght=500 --axis opsz=14 --feature tnum=1 --feature zero=1
```

[Check actual delivery](tools/check_delivery.py) with
`python3 tools/check_delivery.py target/debug/glyphry`. It compares the
outlines, advances, offsets and clusters with the source at default,
intermediate and extreme coordinates. A control drops two alternates to
verify their effect. Add `--full` to include broader character ranges.
Add `--browser /path/to/python` with Playwright and Chromium installed
for the optional [CSS replay](tools/check_delivery_browser.py). It checks
the actual rendered fonts, stretch, automatic optical size, alternate
digits and weights in a network-disabled browser context.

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
rejects `text` unless you explicitly keep `calt`. To show the alternate zero, request
`font-feature-settings: "zero" 1` in CSS on the relevant labels. Check
that the selected font provides it.

[Run the profile comparison](meridian/profiles.py) with
`python3 meridian/profiles.py`. It checks the decoded fonts at weights
400, 500 and 600, including code operators, localized forms, individual
marks and stacked accents.
