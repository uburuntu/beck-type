# Nori Aquarium

A fictional Pacific field guide in English and Russian. Use Left and Right
to change species. Click the large portrait or focus it and press Enter
to say hello. The octopus waves back. Pause freezes the scene, and visitors
who prefer reduced motion start with a still illustration.

[![Nori’s pixel octopus beside the English field notes, with type controls below](desktop.png)](desktop.png)

[See the Russian mobile plate](phone.png)

## Build and visit

From the repository root, build the CLI and activate the [locked Python
environment](../../WEB.md). For a single offline HTML file, run

```sh
python3 meridian/nori/replay.py --standalone Nori-Aquarium.html
```

Open the new file in a browser. The page embeds the artwork, both
languages, the WOFF2 and the license. Select **Inter Variable** to
download the notice. To work with editable files, choose a fresh directory.

```sh
python3 meridian/nori/replay.py --binary target/debug/glyphry --keep nori-proof
python3 -m http.server 8000 --bind 127.0.0.1 --directory nori-proof/kit
```

Open [the aquarium](http://127.0.0.1:8000/). The page uses local files
only. Try Black 900 at optical size 32, then switch just the optical size
to 14. The letterforms change while the CSS size stays fixed. Turn off
the single-storey form on **Flapjack** or **Лунная медуза**. Compare the
slashed zeros and the width of the ones on the clock.

## Why this recipe

The [recipe](recipe.json) preserves both axes of the vendored
[Inter Roman](../../vendor/inter/roman.ttf) without an intermediate font
conversion. The nine weight names run from Thin 100 to Black 900. Optical
size spans 14 to 32. Nori is the CSS alias. The face retains the Inter
name and travels with its [OFL notice](../../vendor/inter/OFL.txt).

All three measured profiles retain 164 direct mappings, including the
Russian alphabet, and explicitly request `cv11`, `tnum` and `zero`.
The budget applies to the WOFF2 alone.

| Layout | WOFF2 bytes | Result at 60,000 bytes |
| --- | ---: | --- |
| all | 86,340 | Over by 26,340 |
| code | **58,096** | Fits with 1,904 spare and keeps contextual clock punctuation |
| text | 52,796 | Fits but drops `calt`, changing the colons and dash |

## Check the actual face

The replay stages the untouched TTF and notice, compares the plan with
the export, reopens the named instances and rebuilds the whole kit byte
for byte. It runs `inspect` with `--language en` and `--language ru` on
the original TTF and delivered WOFF2. The six headings, hours and prices
must match in clusters, advances, offsets and ink bounds. The retained
output includes `plan.json` and `positions.json`.

```sh
target/debug/glyphry inspect nori-proof/kit/font.woff2 'Лунная медуза' \
  --language ru --axis wght=900 --axis opsz=32 --feature cv11=1
```

For the optional visual check, use a Python environment with Playwright
and a system or Playwright Chromium. All browser requests resolve from
the freshly built kit in memory.

```sh
python3 meridian/nori/replay.py --browser --keep nori-browser
python3 meridian/nori/replay.py --browser --standalone aquarium.html --keep nori-offline
```

Chromium reports which face drew the text. The check compares all nine
rendered weights, changes and restores the optical size, CSS size and
OpenType settings, and exercises navigation, portrait responses and pause.
It writes `desktop.png` and `phone.png` to each output directory. Both
checks run with networking disabled. The single-file check supplies only
the embedded HTML at an in-memory URL and verifies the downloaded license.
The two runs produced identical images in Chromium 156 on Linux.

## Make another edition

Edit [guide.js](guide.js) for the two languages and controls,
[wildlife.js](wildlife.js) for pixel art, and [index.html](index.html)
or [theme.css](theme.css) for layout. The recipe lists these four files
under `preview_files`. To keep edits made directly inside an exported
kit, run `target/debug/glyphry web nori-proof/kit/recipe.json nori-next`.
Keep the four files, `font.css`, `font.woff2` and `OFL.txt` together
for display. Retain the complete kit for future revisions.
