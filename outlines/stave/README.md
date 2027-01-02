# Stave

A private all-caps architecture festival study. Two masters share clipped
corners, round opposing shoulders, a low spur on the Q and a marked zero.
The trial asks whether someone can change a detail after leaving Glyphry.

From the repository root with Glyphry on PATH, the typography dependencies
from [CI](../../.github/workflows/glyphry.yml) and a new destination

```sh
trial=$(mktemp -d)/stave
python3 -B outlines/stave/draw.py "$trial"
python3 -B outlines/endpoints.py "$trial" Stave Cuts
python3 -m venv "$trial/tools"
other="$trial/tools/bin/python"
"$other" -m pip install fontmake==3.12.2 fonttools==4.61.1 ufoLib2==0.19.1
"$other" -B outlines/stave/reopen.py "$trial"
python3 -B outlines/stave/check.py "$trial"
python3 -B outlines/stave/strokes.py "$trial"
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

## Stroke balance

An owner flagged the dark waist of S and the light lower-right corner
of D. The [drawing program](draw.py) specifies a flat diagonal and a
clipped corner. The earlier revision tried to lighten S. There is no
record of an intended weight mismatch between D and O.

| Static cut | S diagonal | D stem | D lower-right cut | O lower-right cut |
|---|---:|---:|---:|---:|
| Regular | 109.2 | 64 | 45.3 | 55.9 |
| Medium | 128.3 | 86 | 72.8 | 76.7 |
| Semibold | 149.3 | 108 | 101.1 | 98.6 |
| Bold | 168.6 | 130 | 128.7 | 119.5 |

Distances are in font units on the exported contours. Measure perpendicular
to the outer straight edge from the midpoint of the opposing segment.
The D keeps a 112-unit outer cut and a 56-unit inner cut in both masters.
O varies its inner cut with weight. D is about 19% thinner there than O
in Regular and about 8% thicker in Bold. Compare S, D, O and H together
and in words before changing anything. These ratios describe this design.
They are not universal targets for diagonal strokes.

### Reopen the measurements

[The replay](strokes.py) draws the sections on the exported cuts, downloads
Strokes.html and reopens the comparison. A separate FontTools calculation
intersects the normal through the midpoint of each selected edge with the
opposite line. Both endpoints agree with the SDK within 0.000001 font unit
on all 16 sections, including the H stem. Its width matches D’s stem in
every cut. The S diagonal goes from 1.71 times that width to 1.30 times.

For a fresh comparison with no pinned selections, run

```sh
glyphry strokes "$trial/Cuts/Regular.ttf" "$trial/Cuts/Medium.ttf" \
  "$trial/Cuts/Semibold.ttf" "$trial/Cuts/Bold.ttf" --letters SDOH \
  --proof balance.html
```

In Regular, choose the inner edge of the lower-right cuts in D and O.
Choose the inside left edge of H **above** the crossbar. Select H as
the reference. Check the corresponding sections in every cut before
saving a comparison. The midpoint of H’s outer left edge measures a
stem in Regular. In the other cuts the line runs along the crossbar to
the far side. The linked comparison leaves these three cells blank
because the opposite segment has changed. A shared segment number alone
cannot establish a visual correspondence.

### Compare two inner cuts on D

Run `python3 -B outlines/stave/corner.py BASE NEW_DIRECTORY FONTMAKE_PYTHON`
after the family build above, with Inkscape and Poppler available. The
[trial](corner.py) compares the original with a halfway change and a cut
matched to O at both ends. The matched version increases Regular's
inner cut by 15 units and decreases Bold's by 13. This brings the four
measured D sections from 45.25, 72.83, 101.12 and 128.69 to 55.86,
76.72, 98.65 and 119.50 units. The outer contour stays in place.

Both versions kept the outlines for the other 41 mappings and the
advances, mark placements and approved pairs through seven sampled
weights. The matched edit also reopened and compiled from the UFOs
with fontmake. Chromium used the intended static cut in all three
columns. The original and matched Inkscape PDFs embedded the four cuts
and had identical word boxes.

Two independent agent readers saw the actual glyphs in different
column orders. Both read the small words across all four weights and
found no clear preference for D. Both pointed instead to the darker
join of the Bold R in ORDER. Keep the D adjustments as alternatives
while reviewing that join in print and at reading size.

### Open the Bold R join

Run `python3 -B outlines/stave/leg.py BASE NEW_DIRECTORY FONTMAKE_PYTHON`
with the same tools. The [trial](leg.py) moves just the inner point where
the Bold R leg leaves the bowl. The moderate move is 18 units and the
more open version moves it 34. At a horizontal section 28 units below
the bowl, Bold's diagonal measures 127.91 units in the original, 111.72
in the moderate version and 97.33 in the more open version. The baseline,
counter and Regular contour stay intact.

The same two readers saw the variants in different orders. Each preferred
an opened joint in large Bold. One chose the moderate version for its
steadier leg. The other chose the more open version for the space under
the bowl. Neither could rank the smaller word samples. The moderate edit
also rebuilt from the UFOs and printed with the same word boxes as the
original. Both private kits reopen to identical static and variable
fonts.

The same replay prints `River-Arcade.pdf` from the four embedded static
cuts in Chromium. The pages show the open join, original and moderate
join in that order, with the same headline and small Bold caption. All
three have identical word positions apart from the page number. Inkscape
printed the tabular times, but Poppler extracted replacement characters
for their digits. The Chromium PDF preserved all four strings with
tabular figures enabled. Geometric text rendering kept both columns
aligned in the exported PDF.

The Bold A counter in the exported cut retained at least one pixel of
50% relief against a filled control in FreeType 2.13.2. This held at four
horizontal positions from 10 to 32 px at the eight tested sizes. At
24 px, it retained eight or nine such pixels. This supports keeping the
current shape in the print comparison while a type designer judges the
three headline options and tries a revision in a publication.

### Keep the opened R through a spacing revision

Use the moderate opening for the private publication candidate. It
resolves the crowded join while retaining more of the Bold diagonal
than the larger opening. Reopen that kit and change just Bold TO from
−24 to −20. The earlier spacing trial found two tight intermediate
settings after a three-unit move. The four-unit move clears 36 units at
every integer setting from 400 to 700.

```sh
python3 -B outlines/stave/revision.py "$trial" "$trial/Publication" "$other"
```

Pass `--kit` with an existing moderate handoff to start from that file.
`Stave-Review.html` carries the two editable masters, four static cuts
and the continuous axis. The replay checks all saved outline pages,
1,600 ordered pairs and the five font digests through the second handoff.
A separate edit to the Bold UFO kerning file reproduces the new TO and
all other mapped outlines, approved pairs, mark placements and tabular
figures at seven weights with fontmake.

### Revise the poster and print a pocket programme

The [publication replay](publication.py) keeps the River Arcade layout
through new dates, two new viewing windows and a revised venue name.
The [A5 walking programme](walk.svg) carries the same family, dates and
times into a smaller print format. Comparing the same revised copy with
both fonts isolates the position change to the right edge of TOWERS.
A separate HarfBuzz and Shapely scan found no TO gaps below
36 units at 2,401 settings spaced one eighth of a weight unit apart.

```sh
python3 -B outlines/stave/publication.py "$trial/Publication" "$trial/River-Arcade"
```

This replay uses Chromium, Inkscape and Poppler. Chromium prints the
variable-font poster as a spacing control. Both PDFs in the publication
bundle use the named static cuts. The poster's horizontal word positions
match the variable control within 0.1 PDF point, and the static export
avoids Chromium's Type 3 glyph bounds warning in Poppler. The replay
verifies the embedded fonts, aligned times and copyable text.
Inkscape prints the same editable layouts from the static and variable
cuts respectively. Its PDF preserves the ink but loses the Unicode
values for the tabular digits, so the review bundle uses the Chromium
PDFs. The private ZIP includes those PDFs, the editable SVGs and the
reopenable family kit.

Pass `--rsvg /path/to/rsvg-convert` to print a second set of searchable
PDFs with librsvg on Linux. The native export uses an isolated Fontconfig
alias for the schedule text, enabling the same tabular figures without
changing the editable SVG or font files. Both programme columns aligned
and all four times copied correctly in librsvg 2.60.

Unpacking the ZIP and reopening its HTML kit reproduced all five font
binaries. At phone and desktop widths, Firefox and WebKit on Linux
matched the headlines and times to the restored fonts loaded separately.

The publication replay establishes that the family can survive this
revision. Independent type design review and adoption in another
person’s publication remain open.

### Rebuild the blind publication review

Run the [blind review replay](review.py) from the original Stave
projects made by `draw.py`.

```sh
python3 -B outlines/stave/review.py "$trial" "$trial/Blind"
```

The private `Stave-Design-Review.zip` contains the revised poster and
A5 programme in three coded sets with editable HTML family kits. Each
kit reopens to its five font digests. The comparison prints both formats
from the named static cuts. The replay holds TO and tabular figures
fixed, verifies the R change across the family, and checks that the word
positions on both proofs agree outside the coded page number.
Keep `review-key.json` with the coordinator. Pass it as `--key` to
repeat the letter assignment for an existing reviewer.

For C47, record the independent type designer's preference or tie and
the detail that drove the decision. For adoption, record which kit the
recipient kept, what changed in a later edition of their own
publication, and a proof or editable source that shows the change.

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

## Reopen both ends of the axis

The glyph coordinates and advances matched, but FreeType produced different
pixels in 319 of 336 unhinted comparisons between the standalone masters
and the matching family cuts. FontTools normally marks static instances as
potentially overlapping. This changed rasterization. The compiler now
preserves the existing flags. The exporter separately checks each cut for
actual contour intersections before handing it back.

The [endpoint test](../endpoints.py) compares every mapping at 16, 28, 44
and 96 px in Regular and Bold. It checks bitmap origins, dimensions, advance
and all coverage bytes. All 336 readings now match on Linux. This test
does not predict hinted rendering or compare the appearance of other cuts.

## Inspect corresponding points

Before applying either sheet, run the first command on two valid SVGs and
an outline project with the intended page. For the accepted Stave projects
above, use the second command.

```sh
glyphry masters type --sheets light.svg heavy.svg --proof draft.html
glyphry masters "$trial/Regular" "$trial/Bold" --proof accepted.html
```

Pick a contour, then a command or an endpoint. The centre shows the
interpolated shape or an overlay if the two lists disagree. Look for a
joint that spills past a stem, a counter that closes or a point travelling
towards the wrong corner. The raw sheet comparison ignores separate page
edits. Repeat on the projects before exporting.

The tool checks 25%, 50% and 75% without compiling. Its report includes
any starting point and straight-line adjustments made on staged copies.
An issue at an endpoint includes the contour, command and local position
where the command lists first diverged. Examine nearby points too. All
41 Stave characters besides space passed this check. The [browser
replay](check.py) tried each at five positions at phone and desktop widths.

## Check the gap between named weights

TO in TOWERS passes a 36-unit test in both masters. The bevel on O
approaches the crossbar of T as weight increases. The closest points
move as both outlines and the pair adjustment change. Read the enlarged
detail and the word before deciding whether to change it.

```sh
glyphry clearance "$trial/Cuts/Variable.ttf" --all-pairs --min-gap 36 --proof All.html
printf '%s\n' '["TO","ST","AA"]' > focus.json
glyphry clearance "$trial/Cuts/Variable.ttf" --samples focus.json --min-gap 36 --proof Close.html
python3 -B outlines/stave/clearance.py "$trial" "$trial/Review"
```

The seven-location scan of 1,600 pairs flagged six just in the interior.
Five, including AA, dipped by less than one unit. TO measured 47.38
in Regular and 38 in Bold. At 625 it measured 35.11. Focusing on TO
at every integer setting found a tighter point.

| Bold TO | Smallest sampled gap | Weight | Integer weights below 36 |
|---|---:|---:|---:|
| −24, original | 33.90 | 610 | 104 |
| −21 | 35.78 | 622 | 2 |
| −20 | 36.46 | 599 | 0 |

The [replay](clearance.py) edits copies. Moving Bold TO by three units
passed the original scan but still missed at 609 and 622. The four-unit
change preserved all seven control curves at 301 locations, including
the slight dip in AA. HarfBuzz found no other pair changes across 1,600
ordered pairs at seven weights and all four static cuts. Regular stayed
byte-identical. This is an experimental threshold. It says little about
the optical balance of TOWERS or what happens at fractional weights.

For an independent check with HarfBuzz, FontTools and Shapely

```sh
for stage in Original PlusThree PlusFour; do
  dir="$trial/Review/$stage"
  uv run --script qa/axis.py "$dir/Cuts/Variable.ttf" "$dir/Focus.json"
done
```

The first implementation truncated normalized coordinates. At weight
450 this shifted the second origin of AT by one unit. Clearance now
uses the same axis mapping as label inspection. All 7,224 placed pairs
matched HarfBuzz origins. Gap differences stayed below 0.001 units
using HarfBuzz contours and 0.003 using FontTools contours. The
[check](../../qa/axis.py) assumes simple nonintersecting contours.
