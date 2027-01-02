# Two editions

**Crema** is a warm, sloped pen for monthly coffee labels. **Lintel**
uses a narrower, higher-contrast nib for an architecture journal. Try
them at 22 and 54 px. Both are original private studies. The drawing
program reuses Drowse’s capital skeletons, aligns the Cyrillic bars and
uses FontTools pens for the new proportions. Lintel has its own a, I,
R, M, G, З and several lowercase forms. Both include the full English
and Russian alphabets in both cases, figures and practical punctuation.

## Try a direction

Run these from this folder with a release build on PATH and the
[workflow dependencies](../../.github/workflows/glyphry.yml) available.

```sh
glyphry init type Crema --outline --empty --page -245 990 --space 246
python3 -B draw.py Crema > draft.svg
glyphry sketch type draft.svg --samples words.json --cutout white --hide flick --tabular 0123456789 --proof draft.png
glyphry bearings type draft.svg --target 120 --set Crema.json --cutout white --tabular 0123456789 --samples words.json --sheet fitted.svg --proof sides.png --patch fit.json
```

The first Lintel drawing had three broken panels at curved ends in
Л, л and у. Its thin terminal dots were hard to see. I rounded those
three caps, squared the other flat ends to reach the baseline and
deepened i and j dots. The corrected sheet and Crema both have 132
panels, 149 drawings counted by character and a separate space.
The fitted version changes 100 groups in each design. Inspect the
straight and round controls. Both sets keep the carved ж fixed.

After approving the sides, compare spacing at the intended sizes.
Use 96 units for Lintel and 120 for Crema. Inspect the report and
words before accepting anything. The full sweep is for this study.
Use a much smaller limit or specific words for a first review.

```sh
glyphry apply type fit.json
glyphry optical type --samples words.json --target 120 --threshold 32 --min-gap 44 --all-pairs --limit 8192 --sizes 22,54 --proof fit.png --patch proposed.json
glyphry spacing type proposed.json --samples words.json review.html
```

The fitted slanted H has physical sides of about 60 each. At equal
heights the gap in HH is almost 147. Calibrating from those stems
suggested thousands of extra changes. I kept the original targets
and raised the threshold after seeing the training labels.

## Replay from scratch

```sh
python3 -B replay.py /path/to/new-folder
```

Open each private `en.html` and `ru.html` locally. The file includes
the fonts. Keep it with the project. The [review protocol](../../qa/TYPE-DESIGN.md#reading-sheets)
distinguishes reader feedback from a scripted interface check.

In order, the inputs are the fitted advances alone, the optical proposal,
a manually adjusted control and the nearest-gap control. The manual values
are choices by the implementing agent after looking at training proofs.
The comparison uses the same outlines and advances throughout. Both
automatic passes use a 32-unit threshold and a 44-unit minimum on edited
pairs. The nearest-gap pass aims for 44 even on straight-sided letters.
No eligible pair was truncated. Every edited pair was checked again
after approval.

| Face | Treatment | Edits | Changed EN / RU words | Median nearest gap EN / RU | Gaps over 150 | Gaps under 44 |
|---|---|---:|---:|---:|---:|---:|
| Crema | Initial | 0 | 0 / 0 | 96.93 / 95.03 | 48 | 7 |
| Crema | Optical | 1,192 | 61 / 59 | 92.22 / 84.37 | 0 | 4 |
| Crema | Manual | 58 | 39 / 22 | 95.85 / 93.80 | 28 | 7 |
| Crema | Nearest | 5,802 | 100 / 100 | 44.73 / 44.65 | 0 | 7 |
| Lintel | Initial | 0 | 0 / 0 | 77.32 / 76.26 | 33 | 21 |
| Lintel | Optical | 1,399 | 62 / 49 | 72.42 / 70.24 | 0 | 21 |
| Lintel | Manual | 58 | 40 / 22 | 76.00 / 76.00 | 10 | 21 |
| Lintel | Nearest | 3,395 | 95 / 94 | 44.51 / 44.62 | 0 | 21 |

The [100 English](en.txt) and [100 Russian](ru.txt) words were set
aside from the fitting labels and read after freezing all eight exports.
All remain regression copy. Counts describe occurrences of adjacent
letters. 150 is a descriptive cutoff for large holes in this study.
Neither cutoff establishes a universal ideal. There were no contacts.
Crema kept more air in the rounded letters under the optical proposal
than under the nearest-only treatment. Both proposals removed the large
holes. The under-44 cases were already close at their original advances.

On Linux, HarfBuzz via uharfbuzz matched every SDK advance. Chromium
151.0.7922.34 selected the expected embedded family on 3,200 lines
at two sizes. The largest discrepancy was under 0.016 CSS px.
See `results.json`, the audit files and the two-size PNG proofs after
replay. These observations do not establish preference or transcription.

## A second pass for narrow gaps

An additional copy of each optical version tested `--open-tight` with
a 44-unit minimum. This kept the four treatments above frozen.
Each pass moved only previously unset pairs, outward. Crema needed 57
and Lintel 309. Both all-pair checks then reported zero concerns over
15,337 combinations per face. Repeating the operation offered no changes.
The complete scan includes unsampled letters and punctuation. The counts
in the table above cover occurrences in the 200 words.

## What survived

A clean handoff reproduced both optical versions byte for byte. Opening
the lowercase counters and softening a shared flick in Crema exposed
a tiny contour near x=76, y=605 in л. One short straight lead-in fixed
it. The proof kept the other 131 panels visible. All 58 requested
lowercase mappings changed. The notched ж, figures, uppercase, advances
and 1,192 pairs survived. Lintel got a broader foot on page number 1,
preserving all advances and 1,399 pairs. A conflicting edit in ж
blocked both stale patches. This was a single-agent technical trial.
A new editor and independent readers are still needed.

## Fit a label or a column

After the replay, run the following on the **same** folder.

```sh
python3 -B frame.py /path/to/new-folder
```

This uses the reopened revisions. Sixteen new roastery names must fit a
300 px label and sixteen journal captions have 280 px. The reference
is the [vendored Inter](../../vendor/inter/) at its default weight.
Each pair is shown at equal outline height of x. Open the private
`frames/*-en.html` or `*-ru.html` files locally. Expose the key to see
which rows cross the rule.

| Revision | Starting size | Height of x | Overflows | Inter overflows | Largest setting EN / RU |
|---|---:|---:|---:|---:|---:|
| Crema | 48 px | 23.708 px | 6 | 3 | 43 / 44 px |
| Lintel | 32 px | 15.136 px | 0 | 1 | 35 / 38 px |

Chromium agreed on all 64 fit decisions with a maximum width difference
below 0.08 px locally. We tested each language and font at the suggested
size and one pixel higher. Every increase pushed a line over the rule.
Use 43 px for both Crema editions and 35 px for both Lintel editions to
keep the setting consistent. These limits depend on the copy. The trial
measures fit, leaving perceived size and legibility to reviewers.

## Typeset the editions

Run `python3 -B print.py /path/to/new-folder` after frame.py. Inspect
the HTML or PDFs in print/. Keep them local. Each uses the smaller
of the two language limits for the whole series. The sixteen labels
use four original illustrations. The two journal indexes use one
architectural study per caption.

Chromium selected the intended custom font for 96 label elements and
40 journal elements. Each text box stayed inside its container. All
sixteen prices occupied the same width. With Poppler, `pdffonts` showed
one embedded TrueType subset per publication. I inspected the four
Crema pages and two Lintel pages with `pdftoppm -png -scale-to 900`.
These are synthetic print proofs. Physical printing, language review
and the decision to keep either design remain open.

## Check a revision

The revised Lintel 1 has a longer foot. Its left bearing moves from 87 to 78 and its advance stays at 545. The [plan](revision.json) names both measurements. Every other mapping, drawing, advance, bearing and line metric must survive. Each [sample](revision-samples.json) must be complete in both fonts and keep the same cluster boundaries, offsets and advances. With the edition replay in `$trial`, run

```sh
glyphry check "$trial/Lintel/optical/Lintel.ttf" "$trial/Lintel/reopened/Lintel.ttf" outlines/editions/revision.json --samples outlines/editions/revision-samples.json
python3 -B outlines/editions/regression.py "$trial/Lintel"
```

[Disposable copies](regression.py) exercise an omitted edit, a missing Ж, a shifted 7, a changed 1 advance inside the approved metric set, altered clipping bounds and a kerning change without a drawing change. When Ж and 1 both break, sample 0 is incomplete, samples 1 and 4 shift by two and one units and the advance check fails independently. Passing the tests does not judge the new shape. Compare the two proofs at reading size.

## Give close strokes more room

The first optical pass closed the wide triangles well. It could also overcorrect at a deep recess. In [Shoal](../shoal/), the optical estimate for re was 150 units. The nearest curves were 89 units apart. Matching nn pulled the letters 45 units closer and left less than 46 between the strokes. Hand tuning left about 80.

Try `glyphry optical type --method restrained --samples words.json --proof new.png`. It uses the same case and script controls, or your chosen reference. While tightening, it stops when either the optical gap or the nearest curves reach the target. The physical bound is rounded up. A closer pair stays put. Widening still uses the optical estimate. All the earlier safeguards apply. This method is optional.

After both the editions and Shoal replays, run the [comparison](restraint.py) from this folder. Supply a new output directory.

```sh
python3 -B restraint.py /tmp/editions /tmp/shoal /tmp/restraint
```

The first test repeats the earlier 600 word settings across the three designs, including the examples used to diagnose overcorrection. Across 2,978 adjacent pairs, both optical methods closed all 114 gaps over 150 units. Standard fitting introduced 223 gaps under 55 units. Restrained fitting introduced none.

Freeze the method and the three proposals. Next try the same 100 new [English](music-en.txt) and 100 new [Russian](music-ru.txt) concert words in each font. They share no words with the earlier lists or spacing samples after case folding. Each face has 1,114 adjacent occurrences. For each occurrence, measure the absolute difference between the closest curve distance and the distance in the hand-tuned version. The last two columns show that mean in font units.

| Design | Optical edits | Restrained edits | Initial gaps over 150 | New gaps under 55, optical | New gaps under 55, restrained | Optical difference | Restrained difference |
|---|---:|---:|---:|---:|---:|---:|---:|
| Shoal | 1,791 | 412 | 20 | 93 | 0 | 7.32 | 1.47 |
| Crema | 1,192 | 460 | 45 | 48 | 0 | 7.93 | 2.20 |
| Lintel | 1,399 | 445 | 34 | 125 | 0 | 7.82 | 2.88 |

Both methods removed all 99 gaps over 150 in the new copy. The hand controls are sparse. Many ordinary pairs therefore reward a method that leaves the initial fit untouched. Neither this measure nor the cutoffs establish a reader preference. Use the music-en.html and music-ru.html sheets for a separate reading trial with fresh readers.

Twenty gaps below 44 units remain across the new settings. For the complete alphabets, the separate opening pass still needs to widen 57 pairs in Crema and 309 in Lintel. Applying those proposals in preview clears both full scans. Shoal starts clear. These extra corrections are excluded from the comparison.

## Finish the stroke on both sides

The owner saw little tails glued to unrelated letters. A fresh designer
agent received only the original Crema handoff and the installed tool
and skill from 17f36d3. The first useful visual proof took 46 seconds.
The designer reviewed eleven corners and one inconsistent distribution,
then reopened a private study after 5 min 28 s. The [replay](turn.py)
preserves the original and reproduces two of the proposed endings.

The designer kept a slight turn where a second downstroke closes a
deep lower bowl or cup. Both edges of that stroke turn before the lift
in Latin a, d and u and Cyrillic а. Eight other letters return to plain
ends. The gesture is about one pixel beyond the plain stem at 22 px.
The unrelated notch in ж stays. This is one interpretation of the brief.
The original edition has not changed.

```sh
python3 -B outlines/editions/turn.py "$editions" "$turn"
```

Both versions cleared strict outline review. The longer taper left
34.13 units in uX and 34.55 in uA. Open Taper-gaps.svg to see them
first. Of 15,337 ordered pairs at a 45-unit minimum, 84 had a concern
before the edit. Both proposals removed ten. The taper introduced 18
and the shorter turn introduced none. The 74 remaining concerns in
Turn-gaps.svg all existed before the change.

Open Labels.html to see 140 further labels using 20 phrases and seven
quantities. All placements survived the short turn. Exactly 12 drawings
changed. All 1,192 kerning settings stayed intact. The smallest right
bearing increased from 7 to 16 units. The designer preferred the
shorter turn after comparing it with a plain ending. A clean outline
check alone could not pick the preferred design.
