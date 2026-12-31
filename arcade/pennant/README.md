# Pennant Bay · Kite Cup

[![Kite Cup poster with a checkered kite above Pennant Bay](poster.png)](phone.png)

[Turn the poster into a phone ticket](phone.png). The kite shares the
corners and little fins of the **E** and **T**. Can you find the dot
inside **0** beside the launch time? Russian **О** has an open counter.

## Open the poster offline

From the repository root with the [arcade setup](../README.md), choose
a fresh directory and a new output file.

```sh
python3 arcade/pennant/replay.py --keep bay --poster cup.html
```

Open `cup.html` and resize the window. Both layouts use four embedded
TTFs totaling 33,048 bytes. The [poster](poster.html.in) uses live SVG
text. To use a CLI on your path, append `--binary glyphry`. Omit
`--keep bay` to discard the working copies after the check.

## What changed

1. **[Draw](draw.json)** starts from a single space in each style.
   Regular sets the shapes. The [rules](cuts.json) spread ink one cell
   to the right in Bold and shift entire rows in Italic. Bold Italic
   starts from the corrected Bold. Look at how the four versions of
   **K** meet at the elbow.
2. **[Refine](refine.json)** adjusts that joint in Italic. Cyrillic
   **К** follows it. The artist gives Cyrillic **Е** a separate drawing
   in Italic and increases the advance of **I** in Bold. Bold Italic
   inherits the extra space.
3. **[Revise](revise.json)** changes **A C E F K T** in Regular. Five
   linked Cyrillic letters follow. Of the 33 corresponding drawings
   in the other styles, 22 need new ink. All advances stay fixed.

| Style | Redrawn in the last pass | Unchanged among the eleven |
| --- | --- | --- |
| Regular | A C E F K T А Е К С Т | None |
| Bold | C E F T Е С Т | A K А К |
| Italic | A C E F T А С Т | K Е К |
| Bold Italic | C E F T Е С Т | A K А К |

The [replay](replay.py) compares each preview with the applied result,
checks links and spacing in the source and runs a clean build. All four
fonts match the versions made in a separate trial by a Codex agent who
drew the poster and lettering. Each style covers 77 characters including
all English and Russian capitals and ten tabular digits.

## Why a heavier stroke needs a second look

[![Two-cell expansion closes gaps in the Russian capitals](trial.png)](trial.png)

Look at **Ш Щ Ф** in the second row. Expanding the upright strokes by
two cells filled the gaps. Compare the [one-cell test](small.png) and
the [corrected repertoire](final.png). The hand-cut Bold **Ш** is
13 cells wide, with two clear gaps. The rule would have given it
11 cells. See [how to review joins and keep a local drawing](../FAMILIES.md#update-related-styles).

## Make another edit

Use the accepted project in `bay/family` with the same `cuts.json`.
After previewing and applying your change, build another copy.

```sh
python3 arcade/pennant/build.py --binary target/debug/glyphry --project bay/family new.html
```

With Playwright and Chromium, check both layouts in an offline browser.

```sh
python3 arcade/pennant/check.py cup.html --screenshots views
```

The [browser test](check.py) checks which font drew each of 19 text layers
per layout, including the title shadows. It checks ink bounds, collisions
and network requests. The festival is fictional. Keep the
[private design draft](source/RIGHTS.txt) with its notice and verify
ownership and permission before sharing.
