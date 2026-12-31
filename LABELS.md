# Proof a whole label

Use the actual string, including spaces, punctuation and combining marks.
Glyphry shapes one horizontal line using one font. It never silently fills
a gap with another family. Inspect and SVG proof use the same positions.

```sh
glyphry proof vendor/inter/roman.ttf 'Повтор Mā́ra' score.svg
glyphry inspect vendor/ss3/roman.ttf 'Player Љуба' --language sr
glyphry proof /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf 'سلام 12:34' clock.svg --direction rtl
```

The first two examples use fonts from this checkout. For the third,
supply a locally installed face covering Arabic and European digits.
Use a new filename for each proof. Pass the same flags after the SVG
path in `glyphry preview` to review a pending edit.

[![North Quay ferry tickets in English, Arabic and Hebrew](labels/tern/tickets.png)](labels/tern/)

[Build the Tern Line ticket desk](labels/tern/) and choose **Compare
labels**. Change the direction and watch the position of the clock and
fare. The live row uses a locally installed font. The outlines keep their
original shapes even when the browser cannot find that font.

## Set a label in your own illustration

Get the report and the actual curves in one call. In Rust use
`glyphry::label::paths`. For a 48 px title at (20, 80) on an SVG canvas,
this Node example prints the group that goes inside the illustration.

```js
const { execFileSync } = require("node:child_process");
const { glyphs, paths, upem } = JSON.parse(execFileSync("glyphry", [
  "paths", "vendor/inter/roman.ttf", "Повтор Mā́ra", "--axis", "wght=620"
]));
const s = 48 / upem;
console.log(`<g transform="translate(20 80) scale(${s} ${-s})">`);
for (const g of glyphs) {
  const d = paths[g.id];
  if (d !== null) console.log(`<path transform="translate(${g.x} ${g.y_offset})" d="${d}"/>`);
}
console.log("</g>");
```

The JSON adds one local path per distinct glyph ID at the selected
variation settings. Keys are decimal strings. Glyph IDs are local to
the font. A null value means a blank, including a covered cell in a
ligature. The x coordinate already includes the horizontal offset and
preceding advances. Flip y once at the group level. Keep the visual order
and move all glyphs in a cluster together on a curve.

Try [a curved title](outlines/fizz/booth.cjs) or [a specimen with repeated
letters](outlines/knotbit/specimen.cjs). For each call, supply one line of
1–256 Unicode scalars. A missing shaped glyph or a visible letter with no
outline fails the call. Diagnose it with `proof`. Check the font license
before sharing a drawing that includes its outlines.

## Compare two exports

A drawing change and a spacing change are different questions. Use
`glyphry compare` for direct mappings, outlines, widths and left bearings.
Use `compare-text` on the actual labels to catch kerning, ligatures or
mark placement. Both take TTF or WOFF2 input.

```sh
glyphry compare arcade/pip/PipOrchard.ttf arcade/pip/revised.ttf
glyphry compare-text arcade/pip/PipOrchard.ttf arcade/pip/revised.ttf 'Алёна 00'
printf '%s' '["O!","Алёна 01","00 11"]' | glyphry compare-text arcade/pip/PipOrchard.ttf arcade/pip/revised.ttf --samples -
```

Use `--samples labels.json` for a local JSON array of nonempty strings.
For private samples, redirect a local file into `--samples -`. Keep the
original labels in order. The report uses zero-based indices and UTF-8
byte ranges. It does not repeat the strings, but the measurements may
still identify a label. Keep the report private too.

Each `advances` pair gives the old and new total in font units. The two
`line_metrics` records include the selected ascent, signed descent, line
gap and any OS/2 Windows clipping metrics. Both fonts use the same
explicit flags and their own defaults elsewhere. A matching report
checks line metrics and the visual sequence of cluster spans, advances
and offsets, even when several glyphs share the same cluster.

- An aligned entry in `changes` points to the glyphs whose own advances
  or offsets moved. A single width change can push every later letter.
- A `different_clusters` entry reports the first structural change,
  such as a ligature splitting in two. Further positions may no longer
  correspond.
- A line-only change gives `matches: false` and an empty `changes` list.
  In the direct drawing comparison, differing line metrics are reported
  separately and do not alter the expected character sets.
- A mismatch exits 1 with a JSON report on stdout. An incomplete label,
  unsupported setting or different em size gives an error on stderr.
  Pair this check with the artwork check and a visual proof. Glyph IDs
  may change in a web export. An alternate with equal spacing can pass.

[The spacing controls](tools/check_spacing.py) include disappearing
kerning, compensating shifts, a changed offset, a ligature and a
renumbered WOFF2. [Knotbit](outlines/knotbit/) compares 13,689 pairs.

## Pick an instance and a drawing

Inspect the exact TTF or WOFF2 you plan to use. An empty sample is
enough to find the axes and the list of available feature tags.

```sh
glyphry inspect vendor/inter/roman.ttf ''
glyphry proof vendor/inter/roman.ttf 'Лунная медуза 11:00' plate.svg \
  --axis wght=900 --axis opsz=32 --feature tnum=1 --feature zero=1 --language ru
glyphry inspect meridian/base.ttf '0' --feature aalt=2
glyphry proof meridian/base.ttf 'x != 0 -> 1' operators.svg --feature calt=0
```

An axis controls a continuous design choice, such as weight (`wght`) or
optical size (`opsz`). The `axes` map gives `min`, `default`, `max` and
selected `value` in design units. Unspecified axes use their defaults.
A browser can change optical size automatically with text size. To compare
the three proof rows against one browser instance, set
`font-optical-sizing: none` and the same explicit axis values in CSS.

`normalized` is the signed integer coordinate used for shaping and drawing.
Divide by 16,384 to recover the normalized value after the font's axis
mapping. `hidden` indicates an axis designers typically leave out of menus.
The current implementation handles linear axes and version 1 of the
OpenType axis mapping table (`avar`).

`available_features` lists the font's substitution and positioning tags.
`features` gives the explicit requests for this label. Zero disables a
feature. Positive integers can select different alternates. In the bundled
JetBrains Mono, `aalt=1` and `aalt=2` pick different zeros. The feature
named `zero` can produce a slash in one typeface and a dot in another.
Compare the ink. A listed tag can still have no effect on a particular
script, language or string.

Use each tag once. Unknown tags, out-of-range coordinates and feature
values outside 0–255 fail before the proof file is created. Use the same
flags for `inspect`, `proof` and `preview`. One selection applies to the
whole line. The font's digest stays the same across calls. Keep the
settings with the digest to reproduce a proof.

## Read what happened

Check the SVG at 100% and the JSON on stdout. A successful command can
still describe an incomplete label.

| Evidence | Next check |
| --- | --- |
| `missing_direct` lists a code point | Check shaped output. A base and mark can compose into a supported letter. Formatting controls can be unmapped. |
| `shaped_missing` or a red frame | A glyph ID is zero. Check the source or delivered subset. |
| `unrendered` or an orange frame | The listed glyph indices have no drawable outline. Check the target renderer for bitmap or color support. |
| `covered_blanks` | Some code ligatures reserve blank cells under another glyph. Check the drawing across the listed glyph indices. |
| `script_conflicts` | Inspect those UTF-8 byte positions. A single grapheme has conflicting script requirements. The base kept its script. |
| `mark_review` | `beside_base` means the mark has no horizontal overlap with its letter. For `check_clearance`, inspect the gap above or below it. |
| `unchecked_marks` | These byte ranges contain combining sequences outside the geometric check, such as stacked or attached marks. |
| All glyphs draw | Check placement and the font actually used by the target browser or game. |

The SVG draws outlines at 16, 32 and 64 px without raster hinting. It
contains visible artwork even though the input text is not embedded.
Use synthetic text for shared evidence.

The check for covered cells is geometric. It looks for a run of unencoded
blank substitutions and an adjacent unencoded drawing that covers at least
a third of each cell horizontally. An empty mapped letter still receives
an orange frame. Compare with `--feature calt=0` on a font that supports it.

## Read the order and spacing

`runs` and `glyphs` are in visual order. A run records the original
`bytes`, the corresponding range in `glyphs`, the four-letter script code,
direction and bidirectional level. Both ranges exclude their end. For
`سلام 12:34`, the digits occupy the left side of the line, still in order.
The run containing them starts at byte 9. Use UTF-8 byte indices, including
in JavaScript where the string index itself counts UTF-16 units.

The shaper can merge several characters or put several glyphs in a single
cluster. Use each glyph's `byte` and exclusive `byte_end` to recover the
logical cluster. Use `grapheme_bytes` for text selection. Keep the original
string when displaying or editing it.

The glyph's `x` includes `x_offset`. Positive `y_offset` moves the origin
upwards. `ink`, when present, is the positioned left, bottom, right and
top of the outline. For a 32 px label, multiply these numbers and each
`advance` by `32 / upem`. A mark with zero advance can still extend
beyond its base. A clean glyph count cannot tell you where it landed.

For example, try `glyphry inspect arcade/port/PortPicnic.ttf 'Оле́г'`.
The acute maps correctly but lies entirely over the next letter. The
review compares ink bounds for simple Latin, Cyrillic and Greek pairs
with one separately shaped above or below mark. It skips stacks and
precomposed glyphs. Overlapping bounds call for review and can be
intentional. [Forest Express](arcade/stress/) walks through a repair,
including optical corrections and the browser comparison.

## Choose context

- Append `--language sr` for Serbian forms, for example. Supply one BCP 47
  tag for the whole label. The font must implement the corresponding forms.
- `--direction auto` uses Unicode paragraph detection. It skips text inside
  directional isolates. `first_strong` includes those characters. In a
  Chromium trial, a leading isolated Hebrew gate made HTML `dir=auto`
  choose RTL even though the enclosing Unicode paragraph was LTR. Check
  computed direction and supply `--direction rtl` or `--direction ltr`
  explicitly when comparing. `bidi_controls` locates these controls by byte.
- Use one line, up to 256 characters for SVG. The toolkit declines line
  breaks, control characters and directional boundaries inside a grapheme.
  It does not wrap paragraphs, select other faces or model nested HTML.
  Paired punctuation and shared script characters use surrounding context.
  Unusual script combinations still deserve a visual check.

## Check against HarfBuzz

Run the [independent comparison](tools/check_layout.py) with the [locked
Python dependencies](WEB.md) active after `cargo build --locked`.

```sh
python3 tools/check_layout.py target/debug/glyphry
python3 tools/check_layout.py target/debug/glyphry --dejavu /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
```

The nine bundled cases include accents after Cyrillic, Greek forms, a
Serbian language change and isolated punctuation. The additional ten
use DejaVu Sans, including Hebrew and Arabic labels. The comparison sets
HarfBuzz run boundaries, script and direction independently, checks the
glyphs, UTF-8 ranges, advances and offsets, then reads the SVG transforms.
It also removes one outline from a temporary test font and checks the
orange warning. Full Unicode conformance remains untested.


[Variation comparisons](tools/check_opentype.py) independently check
selected glyphs, advances, origins and SVG drawing commands. Bounds can
differ by one design unit when engines round interpolated coordinates
differently. Add `--sweep` to check 573 selections across four fonts.

```sh
python3 tools/check_opentype.py target/debug/glyphry
```
