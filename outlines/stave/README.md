# Stave

A private all-caps architecture festival study. Two masters share clipped
corners, round opposing shoulders, a low spur on the Q and a marked zero.
The trial asks whether someone can change a detail after leaving Glyphry.

From the repository root with Glyphry on PATH, the typography dependencies
from [CI](../../.github/workflows/glyphry.yml) and a new destination

```sh
trial=$(mktemp -d)/stave
python3 -B outlines/stave/draw.py "$trial"
python3 -m venv "$trial/tools"
other="$trial/tools/bin/python"
"$other" -m pip install fontmake==3.12.2 fonttools==4.61.1 ufoLib2==0.19.1
"$other" -B outlines/stave/reopen.py "$trial"
python3 -B outlines/stave/check.py "$trial"
# Optional on Linux with Inkscape and Poppler
python3 -B outlines/stave/print_test.py "$trial"
```

The two Glyphry projects remain editable. Repeat just the export after an
SVG revision, choosing another destination. Open weights.html locally.

```sh
glyphry weights "$trial/Regular" "$trial/Bold" "$trial/Another" \
  --samples outlines/stave/poster.json --tnum
```

## What changed on the way to print

- The first S crossed itself. The importer located the edge near SVG
  (404, 529). Closing the diagonal onto the shoulder restored both masters.
  After a five-weight review I narrowed the feet of Regular W, softened
  the dark waist of S and retuned M and R. I used the all-pairs optical
  report against HH to fit eight additional pairs, including TO and ST.
- Two real shaping discrepancies surfaced. The pinned Rust parser lost
  the variable adjustment on explicit pair records. At 700, AT stayed at
  −34 instead of −25. Sparse class rows work in both engines. This export
  choice does not fix third-party binaries with that format. Independently,
  fontmake left the generated mark lookup out of Latin. Explicit language
  systems in features.fea restored it. UFOs use PostScript winding so the
  default fontmake build restores the exact TrueType direction.
- The first PDF clipped OPEN HOUSE. Measuring its ink from 42 to 5,124
  units put the title at 147.5 px across the 750 px column. Inkscape with
  an isolated font directory embedded all four static cuts. The Poppler
  raster now checks both margins. Inspect print.png and Stave.pdf locally.

## What survived

The SDK checks every mapped outline at 400, 475, 500, 550, 600, 625 and
700 against the two masters. A rotated contour start that collapses at
550 fails before any family appears. The slider has seven different
renderings. Chromium selected Stave for 121 lines of additional copy and
matched HarfBuzz widths within half a pixel at 80 px with geometric precision.

In a separate environment, ufoLib2 extended just the tail of Bold Q by 28
units. fontmake rebuilt the original and edited Designspaces. HarfBuzz
verified all 42 mappings before the edit and the 41 unaffected mappings
after it, including identical advances and outlines. Regular Q stayed put.
The tail extension measured 7, 14 and 21 units at the three quarter steps.
All 24 pairs, two acute placements and ten tabular alternates survived.
Static vs variable comparisons allow one unit of rounding.

This is a one-way handoff of quadratic outlines. Keep the accompanying
RIGHTS.txt with the fork. The event, text and use are synthetic. No
independent design review, professional endorsement or later adoption
has been recorded.
