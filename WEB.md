# Deliver one web face

For original Glyphry outlines, see [the owner review](#owner-approved-original-outlines).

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

## Return a redraw to a working page

Start with a complete kit previously built with `glyphry web` from a
static repair project. For example, the [Fathom Flora](arcade/fathom/)
project is named `sub`. Its first kit uses the **lantern zero**.
The artist has now accepted the **hooked seven** in the project.
The recipient saved the new drawing beside the working recipe and listed
it in `preview_files`. Run these commands from the repository root with
the [web dependencies](#deliver-one-web-face) installed.

```sh
python3 arcade/fathom/build.py signal.html --keep dive
glyphry web-update dive/working/recipe.json dive/sub 7 review
glyphry compare-text dive/first/font.woff2 review/font.woff2 'O01-700 107-701'
glyphry web review/recipe.json replay
diff -r review replay
```

Name the changed characters together, once each. For example, use `07`
to take both drawings from the unmodified build to the second revision.
Check the separate `ttf` and `woff2` comparisons. For the seven alone,
both should report only `"redrawn":["7"]`, with no metric differences.
The `kit` object holds the normal delivery report. The `working_copy`
summary lists new and edited files and reports if the incoming recipe
changed. Review this against your page’s linked files and test strings.
A later `web` export with the same settings should reproduce every file.

- Keep the original `report.json`, `base.ttf`, `OFL.txt`, `font.woff2`
  and `font.css` intact. Put styling in a separate listed file. List
  `index.html` if you have edited the generated page.
- The command checks the project’s TTF against a fresh compilation.
  It verifies the named redraws in both formats, including the new
  outlines after subsetting. Names, layout tables, metrics, other glyphs,
  CSS and coverage must survive. Keep every earlier `keep_features` tag.
  Use a new `web` export if you intend to change coverage, layout,
  family or other protected properties.
- The new kit retains the current bytes of all listed files, including
  earlier edits. It refuses to drop a previously listed asset. Only the
  `source_sha256` value changes in the recipe. The original project and
  working kit stay untouched.
- New links and game strings are your responsibility. Glyphry reads the
  manifest and samples you supply. Test the result in the browser with
  the real page, language and feature settings. [June Port’s alternate
  zero](meridian/june/#see-the-edited-zero-on-a-page) hides a redraw
  even when the underlying character is present.

## Check linked files in a browser

An edited page can reference a file that never made it into the kit.
In a handoff trial the new page loaded the correct font but lost
`new.css`. Text intended for 10 px appeared at 54 px. The
[optional browser check](tools/check_page.py) detected the failed
request on both desktop and phone.

Run this only on **trusted** pages. The check executes their scripts.
Use Python with Playwright 1.48 or later and its Chromium browser,
or pass `--chromium /path/to/chromium` to use an installed executable.

```sh
python3 tools/check_page.py review
```

The test loads the current `index.html` in an offline context. Only
files listed in the report's `preview_sha256` plus the standard page,
stylesheet, WOFF2 and license are served. A file next to the recipe
still needs to be listed to load. Inspect `loaded`, `blocked`, `errors`
and the fonts Chromium used for text. A blocked resource or reported
browser error gives a nonzero exit. Add missing local files to
`preview_files`, re-export in a fresh directory and check that copy.

This is an initial load check. It uses the report as a file list and
does not verify its digests. Test later interactions and dynamic labels
separately. The presence of a web font on one element cannot rule out
fallback on another. For an example, see the
[Rescue Signal playthrough](arcade/fathom/check.py).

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

## Owner-approved original outlines

Use this separate route only for original private Glyphry outline projects
with the standard draft notice. It accepts neither an arbitrary TTF nor an
adaptation of an OFL font. It never changes RIGHTS.txt, the project TTF or
the existing OFL recipe. No command publishes a file.

1. The owner supplies a JSON object with three strings. Use `attribution`
   for the full credit or copyright line, `intended_use` for the specific
   site or deployment and `terms` for the complete terms. They must cover
   building and retaining the private TTF and embedding the full WOFF2
   for that use. Use line feeds inside the terms only.
2. Run `glyphry web-review regular terms.json > review.json`. To review a
   variable family add `--bold bold` and optionally `--tnum` before
   redirecting. This compiles from the SVG sources and writes no kit.
3. Have the owner inspect the design, terms and use. The review records
   the exact input fingerprints and five output digests. It starts with
   `approved` set to false. When the owner approves that exact review,
   have them or their authorized representative return a copy with only
   `approved` changed to true. Keep it as a separate approval.json.
4. Run `glyphry web-original regular approval.json new-kit`. Repeat
   `--bold bold` for the variable face. The exporter rebuilds and checks
   all five outputs before installing into a fresh directory.
5. Run `glyphry web-check new-kit --approval approval.json` and inspect
   `new-kit/web/index.html` locally. Keep approval.json and base.ttf
   private. Keep font.css, font.woff2 and TERMS.txt together. Respect
   the recorded terms. Deployment is a separate decision.

A revised SVG, changed terms or a toolchain that changes any output
requires another review. Without a separate approval, web-check checks
only the kit's internal consistency. Neither check can establish identity,
authority or legal sufficiency. Keep the owner's record independently.

[The test fixture](outlines/owner/replay.py) simulates the decision on
generated geometric shapes only. It compares static and variable output,
including CSS, notices, names, advances and rendered browser selections.
It also exercises a stale source, an edited scope, a licensed input,
a swapped approval, a stray file and five changed outputs. Use the
typography job's dependencies and a fresh directory to repeat it.

```sh
python3 -B outlines/owner/replay.py /tmp/local-owner-trial
```
