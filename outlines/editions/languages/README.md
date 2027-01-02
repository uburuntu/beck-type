# Crema name cards

Carry a finished label design into new writing systems. This uses the
[reopened lowercase revision](../), including its independent ж and
1,192 existing adjustments. The expanded master adds 131 mappings.
The earlier 150 keep their outlines and metrics, and the reopened
font matches the approved bytes.

From the repository root, with the [workflow](../../../.github/workflows/glyphry.yml)
dependencies and release binary on PATH, run the two studies in order.

```sh
python3 -B outlines/editions/replay.py editions
python3 -B outlines/editions/languages/study.py editions cards
```

## What to inspect

- **draft.png** shows the Greek pen drawings and selected accents on the
  Latin letters. The first ϊ overran the right by 20 units. A later ĩ
  failed on both sides by about 16 and 45. Both now have narrower marks.
  The other letters share reusable accents and body drawings.
- **exact.json** lists the 78 cases in which the chosen edges would bring
  accents too close. Ta at −206 leaves only 27.15 units if copied to Tâ.
  The closest points on each drawing are in font coordinates from the
  first origin.
- **adapted.png** and **adapted.json** compare the pending sheet with
  the combined proposal. The [edge recipe](sides.json) opts the horn
  out of the right side of ơ. With explicit `--adapt`, Tâ uses −183.
  Of 1,574 pairs, 1,496 copied exactly. Each adjusted gap clears 44 units.
  All 38,904 supported combinations clear a separate 1-unit check.
- **en.html, ru.html, el.html and vi.html** are private reading sheets.
  They embed the font and raw text. Keep them local. The words are
  now regression copy. No human responses were collected.

## Evidence and limits

[The reader check](readers.py) prints 250 synthetic name and place or
name and surname combinations per language. It adds VIỆT, MỘC, Việt and
Mộc, then tries each in NFC and NFD. These samples are separate from
the fitting copy. Of 1,004 strings, 523 have different spellings in
the two forms. HarfBuzz produced the same glyphs, origins and advances
for both forms and matched the SDK advances. Each renderer independently
produced identical nonblank pixels for the two spellings at 32 px.
All ink fit a 41 px line.

On Linux, Chromium 151.0.7922.34 selected only Crema on the 2,008
lines. Adding an unsupported @ triggered fallback and the SDK rejected
the sample. The largest width error was under 0.017 CSS px. Pillow
with Raqm 0.11 and FreeType 2.14.3 stayed within 0.065 px.
The two renderers are not expected to antialias identically.

[The same-ink control](study.py) checks Зоя, Эоя and 3оя against
Port Picnic, its licensed Pixelify base, revised Pip Orchard and Crema.
The first two fonts yielded one reading in each, the other two yielded
three. FreeType rasterizations at 16, 32 and 64 px confirmed the
outline check. An equal outline can be intentional. No conclusion
about native fluency, complete language coverage or preference follows.

## Check genuine mark attachment

[The stack trial](stack.py) reopens the same design and adds three
ordinary SVG panels for a circumflex, an acute and a dot below. See
[the six positions](positions.json) and [sample strings](stacks.json).
All 281 earlier mappings and metrics stay unchanged. The three new
marks have zero advance. No precomposed x or q shortcut exists for
these stacks. For x̂́, the two origins are (110, 311) and (140, 521)
in font units. The total advance stays 497.

Inspect `stacks.png` at 22, 64 and 118 px. `mark=0` moves the circumflex
and its dependent acute. `mkmk=0` moves only the acute. Glyphry and
HarfBuzz agreed on every tested position, Chromium rendered three
different lines and the source package reopened to identical bytes.
These checks cover the specified Latin and Cyrillic sequences.
They do not imply general mark support on other letters.

## Extend a hand placement

The [next recipe](more.json) adds an acute to 16 Cyrillic vowels and
a dot below eight Latin letters on the reopened project. The six earlier
positions stay exact. Try [the samples](accents.json) in marks.html.
The [replay](stack.py) checks all 24 new placements against FontTools
BoundsPen and HarfBuzz. Measuring control points instead of actual
quadratic extrema would understate the gap on э by seven units. An
earlier group attempted to place dots below aeiou. All five already
have precomposed drawings and the proposal now identifies them together.

Open accented.html from that replay and type Kṛṣṇa. The precomposed
characters are absent from the direct map. The first sketch therefore
reported U+1E47 missing in khaṇḍa even as Chromium drew the word in
Crema. The proof now accepts the declared mark chain and its NFC or NFD
spelling when the same glyphs and positions come back. In both the sheet
and the packed project Chromium matched pixels and selected only Crema
for both spellings of Kṛṣṇa. The old font still raises a warning.

Try z followed by U+0323. Both characters are mapped but this combination
has no declared placement. The sample report includes unverified_marks
with the byte range and mark code. A shaper's ability to put ink on a
page cannot verify an attachment. The synthetic samples exercise selected
sequences only. This extension leaves the original stroke endings alone.

## Read a second thousand labels

Run the [second trial](second.py) after study.py, using the same cards
directory as above and a new destination.

```sh
python3 -B outlines/editions/languages/second.py cards second
```

The later editor starts with accented.html. Three [mark panels](breathings.svg.inc)
supply the Greek smooth and rough breathings and perispomeni. A short
[recipe](breathings.json) puts each breathing 41 units above the letter
and leaves 30 units before the next mark. The existing 284 mappings stay
unchanged. Polytonic.html reopens to the identical TTF. Inspect Reading.png
at 20, 42 and 80 px. In ἶ and ἷ the same narrow iota carries three glyphs
including two zero-advance marks. Disabling either mark or mkmk changes
the positions. This is selected coverage. The engine also allows some
combinations that would be inappropriate in written Greek.

The second set of labels is a synthetic cross product. Each script group
has ten first entries and 25 second entries. The strings are separate
from the fitting and [proof copy](breathing-samples.json). They are now
regression samples. Several words recur within a group. The labels do
not represent 1,000 different people or 1,000 independent readings.

| Sample group | NFC differs from NFD | Largest Chromium error in px | Largest FreeType error in px |
|---|---:|---:|---:|
| Latin transliteration | 250 | 0.0160 | 0.0677 |
| Russian | 130 | 0.0162 | 0.0569 |
| Greek | 250 | 0.0159 | 0.0330 |
| Vietnamese | 234 | 0.0159 | 0.0435 |

Both renderers used the same versions and 32 px setting as the first
trial. Width differences from HarfBuzz are rounded up. In each renderer
the two spellings produced identical pixels without clipping. Chromium
selected only Crema on 2,000 lines and a fallback on the @ control.

Open Signs.html for [14 comparisons](nearby.json) at four sizes and four
horizontal phases. Only Latin p and Cyrillic р remained identical. At
17 px, ἆ and ἇ shared up to 97.1% of their ink. Most of that ink belongs
to the same base letter. Review the breathing itself at reading size.
No native speakers have verified these spellings or judged the design.

## Check spellings together

Pass only the original inputs to the exported font. One run checks the
input, composed and decomposed spelling of each label wherever distinct.

```sh
glyphry inspect final/Crema.ttf --samples el-input.json --language el
```

The [two-renderer check](readers.py) also compares these results against
HarfBuzz on every line. The second thousand labels produced 1,864
spellings across the four lists. Of those, 778 lacked at least one
direct mapping. Every spelling shaped without missing outlines, agreed
in placement with its canonical forms and stayed inside the line metrics.
The standalone report flags potential clipping using glyph boxes.
The browser and FreeType checks inspect real pixels independently.
Use a single literal label with `glyphry inspect` to see each position.

Add `--proof spelling.html` for the private inspector. Filter by
**Mark position**. Click a highlighted mark to read its vertical gap,
horizontal overlap and centre offset from the base or previous mark.
Choose **Whole line** to see the neighbours. Compare the input with
NFC and NFD at reading size. The upper view uses only the inspected
outlines. In the lower view, the [browser check](spelling.py) verifies
Crema on both spellings of ἄνθρωπος and another face for an unsupported
@ control. The HTML includes the entire font and supplied labels.

## Catch a misplaced acute

The previous 1,000 labels passed. In **ἄ** the acute nevertheless sat
to the right of the breathing at mid-height. The composed and decomposed
spellings agreed, and both used the wrong position. A missing mark seat
can leave a complete, apparently supported word.

Run the [wider check](scan.py) after the second set of labels. Pass the
directory containing Polytonic.html and an unused destination.

```sh
python3 -B outlines/editions/languages/scan.py "$second" "$check"
glyphry inspect "$second/final/Crema.ttf" --samples "$check/extended.json" --language el
```

The check selects the 121 lowercase characters in Greek Extended with
a nonzero combining class in their canonical decomposition. **65** lack
coverage. Of the 56 complete spellings, 19 invite review. Fourteen have
an acute following a breathing. Four put a separate accent on ϊ or ϋ.
One is ῤ. The last four accented vowels require identifying a precomposed
base inside a longer sequence.

Run `glyphry attach "$second/final" --samples "$check/extended.json"`
to group the 19 warnings by drawing. The replay discovers the same
seven combinations as the hand study among 29 pairs. The default draft
clears all 19 geometric warnings in preview and preserves the 22
existing placements. We kept the hand-selected gaps in the study.

Open Stacks.html for the control and a study with [seven extra
placements](positions-el.json). All 287 mappings retained drawings and
metrics. Only those 19 labels changed position in the 56. All 2,000
earlier lines from the second trial kept their positions. The replay
checks 148 measurements per export against HarfBuzz and FontTools.
Turning off either mark or mkmk triggers a warning on ἶ, ἆ and ὦ.

The study puts the acute above the breathing. A traditional side-by-side
arrangement could need another drawing and trigger a geometric warning
even when deliberate. Seek native review before deciding on the design.
The 65 missing spellings remain outside this study.
