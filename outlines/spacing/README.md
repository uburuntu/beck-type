# Fit a bilingual game heading

[![The TA in START tightens by three pixels at 24 px. The timer and score do not move.](desktop.png)](phone.png)

The gap after **T** split the word **START** in a trial with all kerning
removed. A fresh designer agent brought the letters closer in both
**START** and **СТАРТ**. The same adjustment shortened **КАРТА 04** by
three pixels at 24 px. The table flags the moving digits in red. Two
protected score labels stayed still.

## Try it with your own text

[Install Glyphry](../../README.md#develop-glyphry). Start with a copy
of the accepted [Knotbit](../knotbit/) project or substitute an outline
project of your own. Knotbit already has 275 adjustments. The pictured
exercise starts from an unfitted copy.

```sh
cp -R outlines/knotbit/fonts puzzle
glyphry build puzzle
glyphry spacing puzzle --samples outlines/spacing/labels.json review.html
```

Open `review.html` offline. Select **TA**. Use the slider or arrow keys
for a coarse adjustment. Shift with an arrow moves one unit. Enter an
exact value to set a wider range. Press **B** to check the original.

- Each occurrence changes together. Check the other labels below, then
  use **Pin & next** to keep a deliberate choice while the page stays open.
  Latin **TA** and Cyrillic **ТА** are separate pairs even when their
  drawings share SVGs. The selected pair shows both Unicode numbers.
- Compare at 16, 24 and 36 px. On a small screen, **Show end** scrolls
  both versions. The previews follow the selected letters.
- [Guarded labels](labels.json) lock their text. If any digit or tabular
  character in one of them moves from its original horizontal position,
  [saving is blocked](guard.png). Use Undo or reset the responsible pair.
  A change of −65 before a clock and +65 after it can leave the width
  unchanged while moving all four digits.
- Choose **Review edits** to inspect the full list, then **Save patch**.
  The filename includes the first eight characters of the source digest.
  Save it as `pairs.patch` in your working folder to use the commands below.

The HTML contains the font and your examples. Keep it private. The
download includes the source digest and the previous and proposed values
of changed pairs. It omits sample text, pins and Undo history.
To resume with new examples before applying, run

```sh
glyphry spacing puzzle pairs.patch --samples outlines/spacing/labels.json again.html
```

## Save examples for optical fitting

Open **Review pins** under the previews. Compare the separate Latin
and Cyrillic rows. Remove any choices you would prefer to reconsider.
**Save tuning file** downloads the listed pairs and values, including
deliberate zeroes. The list excludes guarded pairs, deliberate joins
and punctuation. Keep this separate file private too. Individual pairs
can reveal parts of a label.

[Calibrate spacing](../#calibrate-spacing-from-reviewed-pairs) with
`--tuning fit.json`. For edits awaiting approval include the patch with
`--review pairs.patch`. The optional `expected` array records one signed
value per pair in the same order. The SDK stops if a value differs. It
cannot tell whether the shapes, target or minimum gap have changed.
Read new words before accepting any suggestions.

The [browser test](replay.py) exports six choices including two zeroes,
keeps a seventh guarded pin out and checks the same fit before and
after applying the patch. Omitting the pending edits fails.

## Check the actual game

The score guard runs in the page. Keep a separate list of labels to
check against the compiled candidate. Compare the whole label to
catch changes outside the digits as well.

```sh
glyphry preview puzzle pairs.patch 'START СТАРТ' next.svg
glyphry preview puzzle pairs.patch --fonts candidate
glyphry compare puzzle/Knotbit.ttf candidate/Knotbit.ttf
glyphry compare-text puzzle/Knotbit.ttf candidate/Knotbit.ttf 'СЧЁТ 012:38'
python3 arcade/snail/build.py try.html --font candidate/Knotbit.ttf
```

Open `try.html` and play a round. If you want to keep the candidate,
run `glyphry apply puzzle pairs.patch`. The TTF digest should match the
preview. The edited source lives in `puzzle/outline.json`. Regenerate
the review after any other edit. An older patch will fail if another
pair, a drawing or the project settings have changed.

## Give an agent exact values

```sh
printf '%s\n' '{"TA":-131,"ТА":-129}' > values.json
glyphry kern puzzle values.json > other.patch
```

Each integer sets the adjustment in font units, with 1,000 units to the
em. Negative numbers tighten, positive numbers loosen. Use `null` to
remove an existing adjustment. Omit unchanged pairs. Preview the result
as above. An in-progress patch can be opened in the same page with
`glyphry spacing puzzle other.patch other.html`.

Pass one to 64 samples as a JSON array, or omit `--samples` for a starting
set. Use `--samples -` to read from standard input. The page supports
direct horizontal runs of up to 32 characters. Use precomposed Latin,
Cyrillic or Greek letters with one script per label. For mixed scripts,
combining marks and substitutions see [label proofs](../../LABELS.md).
Use the target app to judge legibility and possible collisions.

## Repeat the checks

With the Glyphry dependencies, Python Playwright and Chromium installed,
run from the repository root

```sh
cargo build --locked --bin glyphry
python3 outlines/spacing/replay.py --proofs views
```

The [browser replay](replay.py) removes the existing adjustments in a
temporary copy, edits four pairs, resumes with different labels and compares
the compiled TTF with the preview. HarfBuzz checks all 13,689 mapped pairs.
The browser checks live positions against native kerning across 14 labels
at three sizes. Use the screenshots to review the design. Numerical
agreement checks placement alone.
