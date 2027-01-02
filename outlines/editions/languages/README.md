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
