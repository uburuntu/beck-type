# Proof the Orbit Ticket exports

Run from this folder with the repository's Python environment. Keep the three exports in order. The first uses the original pages. The second replaces `art/u004F.svg` with [split.svg](split.svg) for both Latin O and Cyrillic О. The third keeps that edit and replaces `art/u0030.svg` with [diamond.svg](diamond.svg) for the digit zero.

```sh
python3 -I check.py first.ttf letter.ttf revised.ttf
python3 -I shop.py revised.ttf shop.svg --png
```

Use fresh output names. Drop `--png` to skip Inkscape. [shop.py](shop.py) sets the two titles, symbols, card numbers, prices and figure row in [saturn.svg](saturn.svg) using HarfBuzz positions and outlines from the supplied font. Supporting labels use installed DejaVu Sans and DejaVu Sans Mono. The illustration and lettering are original to this private study. No distribution rights are assumed.

## What survives each edit

The original lettering study built three independent TTFs with Inkscape and FontTools. [check.py](check.py) records each mapped glyph's advance, left bearing and the first 16 hex digits of SHA-256 over FontTools 4.61.1 SVGPathPen commands. All 25 mappings match at each stage, including the blank space. The drawn paths agree even for ◆, where the earlier font repeated the starting point. A different contour order can fail this check even if the ink looks the same. Font metadata is outside the comparison. The study used weight 650 and the Glyphry drafts use Regular 400.

The check also verifies a 1000-unit em, cap height 720 and line metrics. HarfBuzz places the shop runs and all 625 ordered pairs without kerning. Each digit advances 748 units. Eleven prices, including **1050.80** and **1111.11**, must match the study's FreeType widths at 16, 32, 64 and 139 px. For a failure example, pass the second font twice to leave out the diamond in zero.

In a separate visual check, Inkscape 1.4 rendered each original page and its exported contours at 1000 px high. Summing absolute alpha differences and dividing by total original alpha gave a maximum of 0.5662% across 22 pages in each of three stages. The split O measured 0.1663% and the revised zero measured 0.1926%. At 960 × 600 the final shop render matched the study's shop pixel for pixel on the same system.
