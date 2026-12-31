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

## Read what happened

Check the SVG at 100% and the JSON on stdout. A successful command can
still describe an incomplete label.

| Evidence | Next check |
| --- | --- |
| `missing_direct` lists a code point | Check shaped output. A base and mark can compose into a supported letter. Formatting controls can be unmapped. |
| `shaped_missing` or a red frame | A glyph ID is zero. Check the source or delivered subset. |
| `unrendered` or an orange frame | The listed glyph indices have no drawable outline. Check the target renderer for bitmap or color support. |
| `script_conflicts` | Inspect those UTF-8 byte positions. A single grapheme has conflicting script requirements. The base kept its script. |
| `mark_review` | `beside_base` means the mark has no horizontal overlap with its letter. For `check_clearance`, inspect the gap above or below it. |
| `unchecked_marks` | These byte ranges contain combining sequences outside the geometric check, such as stacked or attached marks. |
| All glyphs draw | Check placement and the font actually used by the target browser or game. |

The SVG draws outlines at 16, 32 and 64 px without raster hinting. It
contains visible artwork even though the input text is not embedded.
Use synthetic text for shared evidence.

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
