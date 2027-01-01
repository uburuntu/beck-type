# Drowse

A sleepy cat alphabet for English and Russian titles. The ears sit on a
few broad strokes, with two white cuts for eyelids. [The drawing program](draw.py)
outputs editable paths and a shared part named `nap`. The text is synthetic.

## Make a first proof

With a release build on PATH and the project Python environment active,
start in this folder. The first command that draws a proof deliberately
returns 1. Inspect the PNG and JSON before continuing.

```sh
glyphry init type Drowse --outline --empty --page -230 930 --space 254
python3 draw.py --first > art.svg
glyphry sketch type art.svg --cutout white --hide nap --tabular 0123456789 --samples words.json --sizes 28,68 --refresh desk.png --patch title.patch
```

The first pass shows 69 of 70 panels. The missing Л is visible in ЦАПЛЯ
and ЛАПЫ. A tiny contour near x=92.46, y=569.00 appeared at a curved
stroke cap. Giving the stroke a horizontal tangent removed it. I raised
the ears, widened the eyelid cuts and dropped the face from the side of
C and С. Its ears had broken the silhouette at small sizes.

Look at Ш, Щ and Ц. The last two bars finish 61 and 55 units above Ш.
Here Щ models an intentional offset and Ц a misplaced bar.
Both looked distracting next to Ш in this drawing. The replay keeps
a version with both offsets and a corrected Л. It compiles, and the
measurement still asks for review. The aligned version keeps the tails.

```sh
python3 draw.py > art.svg
glyphry sketch type art.svg --cutout white --hide nap --tabular 0123456789 --samples words.json --sizes 28,68 --refresh desk.png --patch title.patch
glyphry apply type title.patch
```

## Fit the title

```sh
glyphry optical type --samples spacing.json --proof spacing.png --patch fit.patch
glyphry spacing type fit.patch --samples spacing.json pairs.html
```

The first model tightened 37 of the 50 pairs and left little air
around the I in LITTLE. Reducing the influence of distant edges and
raising the change threshold left 28 suggestions. The closest gap in
LT went from 279 to 60 units. TA and ТА went from 255.48 to 64.28.
SLEEP 08:55 is guarded. The proof compares both versions at 24 and
64 px. Try applying the proposal on a copy. The replay checks every
pair again after changing the eyelids. It also checks that the
[Moon Café](../toovo/) joins and six other manual pairs stay put.

## Evidence and limits

On 1 January 2027 the local Linux release build at `0bd4c10` took
0.316 s to show the first PNG and 0.317 s for the corrected candidate.
These are single warm command times excluding setup, drawing and review.
One artwork generator, two sketch runs and no custom build, screenshot,
spacing or specimen helpers were needed to reach the first valid font.
That version exposed the bars by eye. The measurement was added afterward.
This was a new brief executed by the implementing agent. It supplies no
independent preference, reader transcription or speed comparison with M1.

From the repository root, use a fresh directory to replay the work.

```sh
python3 -B outlines/drowse/replay.py /path/to/new-directory
```

[The regression](replay.py) rebuilds all three variants, cuts a diamond
out of Cyrillic С alone, reopens the handoff and thickens the shared
eyelids. The reopened TTF matches the original. The later edit changes
ten characters and protects the other 72 mappings, including space.
All ten figures retain 630-unit advances. An intervening edit must
reject the patch and preserve the previous export. This tests source
continuity on one machine. Independent editing remains a separate trial.

## A wink on the second letter

After replay.py, use its accepted type folder and a fresh destination
with the typography job's browser and HarfBuzz dependencies installed.

```sh
python3 -B repeats.py /path/to/replay/type /path/to/winks
```

Open repeats.png. The first O in GOOD keeps its sleeping eyes. The second
folds one ear and opens an eye. The third O in ООО dozes again. The
illustration code draws four alternate pages for eight characters.
Glyphry stores those drawings separately from Unicode mappings. The
normal spacing still applies to the second O before Y in HOOOY and the
repeated Cyrillic О before Т. In Chromium six lines changed pixels with
`calt` toggled. The seventh control stayed identical. All seven kept
their text and width. HarfBuzz and Glyphry also checked five repetitions
of every alternate and a mixed-script control.

The packet reopened byte for byte. Removing the Cyrillic О alternate
left Latin O, T, М and Н alternating. All 82 direct mappings retained
their outlines and advances. A stale proposal and a wrong-width page
failed. The [CLI test](../../crates/glyphry-cli/tests/sketch.rs) checks
an alternate that collides only after the second A in a kerned triple.
No reader preference was measured.

## Inspect a small cut

Run `python3 -B detail.py /path/to/replay/type /path/to/detail` with
freetype-py 2.5.1 alongside the typography dependencies. The script
revises a copy. Before and after PNGs show five shared groups. The
reading sheet tests the revised detail in five more labels.

At 24 px, the eyes faded while the letters stayed legible to this
author. I moved each eye 7 units outward and opened the cut from 20
to 44 units. The trial preserved all 82 advances and changed ten
letters. Each column counts failing horizontal positions out of 40
(two eyes on five drawings, four positions). FreeType 2.13.2
independently rendered the TTF with and without each eye and measured
the strongest changed pixel. A failure means a difference below
128 on a 0–255 scale. Tiny-skia measures the corresponding mask.

| Size | Glyphry before | FreeType before | Glyphry after | FreeType after |
|---|---:|---:|---:|---:|
| 16 | 40 | 40 | 16 | 21 |
| 24 | 30 | 29 | 0 | 0 |
| 32 | 0 | 0 | 0 | 0 |
| 48 | 0 | 0 | 0 | 0 |

The similar counts at 24 px hide nine individual disagreements before
revision. Inspect in context. At 16 px a 50-unit cut performed better
(5 and 11 misses) but looked more like an open eye at display size.
Keep the original narrow version as a separate drawing direction. A
reader may prefer the sleepy expression even when it is harder to see.

## Six widths at once

The [detail trial](detail.py) also produces a comparison in one
invocation. From the unmodified type directory's parent, with
`detail` containing the trial outputs

```sh
glyphry sweep type choices --part nap --attribute stroke-width \
  --values 20,25,32,38,44,50 --sheet detail/deeper.svg \
  --from type/art/sheet.svg --samples detail/short.json --sizes 24,64
glyphry sketch type --review choices/05.json --samples detail/words.json --proof check.png
```

The starting sheet moves the eyes apart. The comparison changes only
their stroke width after that. A local release run took 1.15 seconds for
all six widths, two bilingual labels and a separate accepted control.
At 24 px the successive miss counts were 30, 16, 2, a rejected shape,
0 and 0. The 38-unit cut collapsed near x 365.76, y 458.82 on MМ. Its
row has a diagnostic and no patch. The trial applies option 05 to a copy,
checks the reopened font against the comparison's digest and rejects
option 06 as stale. Timings are observations from one Linux workspace.

## One design at two extremes

The 44-unit detail still faded at 16 px. Increasing the stroke further
made eyes break through the outline on A and M. The stroke expansion
also produced different numbers of curves at the extremes. I drew the
eyelids as six explicit quadratic segments each, added a little cheek
around the cut and moved the faces on T and O up 10 and 7 units. Both
masters use the same points in the same order. Changes stay confined
to ten letters including the Cyrillic equivalents.

After replay.py, choose a new directory and run the following.

```sh
python3 -B sizes.py /path/to/replay/type /path/to/study
cd /path/to/study
glyphry sizes Text Display another --samples signs.json
```

Open Cuts/sizes.html offline. Drag the slider or compare all four cuts
at the same magnification. With explicit settings, 12 points corresponds
to 16 CSS pixels. The upper line can also use browser automatic sizing.
Applications differ in how they map text size to the optical axis. Use
an explicit opsz value when the exact drawing matters.

| Cut at 16 px | Glyphry misses | FreeType misses |
|---|---:|---:|
| Display | 40 / 40 | 40 / 40 |
| Text | 0 / 40 | 0 / 40 |

Preserving the standalone rasterization revealed three weak positions
at 48 px in the original Display cut. One belonged to O and two to T.
FreeType measured 125–126 out of 255 against a threshold of 128 in
the standalone font, static export and variable endpoint. The earlier
static export set an overlap flag that changed the coverage. Of ten
small adjustments, extending the cut two units upward worked well at
32 and 48 px. Both cuts now pass in both engines at those sizes. At
24 px Display still misses 15 positions in Glyphry and 21 in FreeType.
The test checks counts at four sizes against the static cut and each
variable endpoint using a separate control with one eye filled in.

The variable font interpolates from Text at
12 pt to Display at 72 pt, with static Subhead at 24 and Headline at 48.
The SDK checks all 82 mappings and 28 pairs at seven settings. In
Chromium at 72 pt the same three signs produced seven different images.
Default browser rounding changed a line by up to three pixels despite
unchanged advances. Setting geometric precision in the proof kept the
line lengths fixed. We checked the custom font on 24 lines across
static and variable settings. This is a raster test. At 16 px two
light marks may still read as a single opening to a person.
