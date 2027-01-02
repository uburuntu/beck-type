# Selvedge

A private, mixed-case serif study for an archive of handmade textiles.
The foot of an upright spreads into a short wedge. The sloping entry cut
of the lowercase stem reappears in the rising crossbar of e. The oval
counter leans slightly inside the bowl. Both designs cover English and
Russian, including the two dotted letters and both forms of short I.

Use the installed CLI on PATH and the typography dependencies from
[CI](../../.github/workflows/glyphry.yml). From the repository root, use
a new destination.

```sh
trial=$(mktemp -d)/selvedge
python3 -B outlines/selvedge/replay.py "$trial"
python3 -B outlines/endpoints.py "$trial" Selvedge Cuts
python3 -B outlines/selvedge/spacing.py "$trial"
```

Open masters.html to inspect corresponding points, then Cuts/weights.html
to compare the four static cuts and the variable font. Regular.html and
Bold.html are separate editable handoffs. The [drawing program](draw.py)
is the creator's source. The exported SVGs remain editable without it.
The rights notices apply to private review only.

## What the first proofs missed

One creator using a private Linux installation outside the checkout
reached four readable lines in 23 seconds. Nine letters hardly proved
a family. A fifth line contained an undrawn н. The missing letter held
up the weight proof until the sample was narrowed.

A reflection reversed a bowl, a tight arch crossed itself in Bold and
one generator error emptied both output sheets. Of the first 30 groups,
eight failed the original master check. Aligning unique cyclic starts
and removing redundant straight points recovered five. Redrawing b, d
and k resolved the rest. Matching point counts alone would also have
missed the detached foot of R and the hairline gap in 6. Enlarging the
digits to 256 px revealed the break. The final sheet fits 129 drawings
to 147 characters. The alternate inventory zero replaces the plain oval
in each project independently. Both keep a 634-unit advance for all ten
figures.

The two restrained fits chose 632 and 665 pairs. Only 564 are shared.
Family export stages 101 nominal pairs on the first master and 68 on the
second. Compare the lists in the masters and weights reports. HarfBuzz
shapes every ordered pair of visible characters, including the ones
neither master adjusted. In 21,609 combinations at each of eleven settings
the advances agree within half a unit. Unhinted FreeType comparisons
include the space and the inventory stamp. Both endpoints matched their
standalone masters at 16, 28, 44 and 96 px.

## Check broken joins

The abbreviated [first sheet](broken.svg) preserves the bad leg of R and its reflected forms Я and я. The endpoint of the bowl in 6 misses the inside of the curve by 2.38 font units. The same gap appears upside down in 9. These were valid outlines. The [next pass](joined.svg) reconnects the legs and closes both bowls. Both sheets include a raised dot and punctuation as controls.

```sh
glyphry init check Selvedge --outline --empty
glyphry sketch check outlines/selvedge/broken.svg --strict --proof inspect.png --patch blocked.json
glyphry sketch check outlines/selvedge/joined.svg --strict --proof joined.png --patch ready.json
```

The first sketch should exit 1 with five warnings and no patch. Compare the outlined gap and detached red piece above the repertoire with the corrected proof. The [CLI regression](../../crates/glyphry-cli/tests/sketch.rs) checks both versions. Neither rule added a warning in a separate survey of ten projects covering the two Selvedge, Stave and Cotyl cuts, Drowse Display, Shoal, Crema and Lintel. This is a small set of known designs. Review intentional stencils separately.

## Which words need space?

Both masters start at a target of 108 units and a floor of 44. Each
complete 14,745-pair scan cleared the floor. The hand-tuned control
uses [58 edits](manual.json) chosen after seeing the earlier proof and
optical diagnostics. The [English](en.txt) and [Russian](ru.txt) lists
contain 100 words each. None appears in the fitting labels. The two
counts per cell are gaps under 55 and over 150 in 993 adjacent pairs.

| Fit | Regular | Bold |
|---|---:|---:|
| Sidebearings only | 228 / 49 | 229 / 48 |
| Manual | 228 / 17 | 229 / 10 |
| Nearest gap | 887 / 0 | 892 / 0 |
| Optical | 341 / 0 | 417 / 0 |
| Restrained | 228 / 0 | 229 / 0 |

I kept the restrained fit for both masters. It closed the wide pairs
and stayed closer to the original rhythm. On shuffled 30 px sheets
I also liked tighter settings in some words, especially in Regular.
At indices 1, 5, 8, 13, 19, 28, 34, 39, 52, 62, 75 and 86 on each
sheet, 23 of 48 choices included the restrained fit. Of those, 18 were
indistinguishable from at least one other option. Ordinary optical won
12 choices outright, including eight in Regular. This is a single
creator's reading after seeing the measurements. Reader preference,
native review and professional judgment remain open.

## Pass on a change across the family

After the original replay, open the two masters as a single handoff.
Save the source download as Phone.json in the trial directory.
The [phone test](../check_family_kit.py) does this in CI.

```sh
glyphry pack "$trial/Regular" --weights "$trial/Bold" "$trial/Family.html"
glyphry unpack "$trial/Family.html" "$trial/Restored"
python3 -B outlines/selvedge/revise.py "$trial" "$trial-revised"
```

In [this revision](revise.py) the tip of the middle arm becomes a small
shuttle point. Check FLEECE and Ёлочка at 20 and 56 px in Regular.png and
Bold.png. Open the two revision overlays for the earlier flared terminals.
Each sheet has three matching path fragments. One group maps to two letters.
Revised.html reopens both projects without the editing script.

The [approval](revision.json) specifies E, F, Е and Ё and protects exact
ink bounds. The revision keeps all other 144 mappings, the inventory zero,
every pair and placement in 208 labels. The checks include all four static
exports and independent instances of the variable at 400, 475, 500, 550,
600, 625 and 700. Each comparison uses its own earlier cut as the control.
The two reopened masters also clear the original pair floor. Equal positions
in a shaped line leave browser layout and the appearance of the new detail
at reading size to review.

## Keep editing in another tool

After the phone revision, try the [Designspace fork](fork.py) with
ufoLib2 0.19.1, fontmake 3.12.2 and FontTools 4.61.1 in a separate
environment. Use the normal trial environment for verification.

```sh
"$other" -B outlines/selvedge/fork.py "$trial-revised"
python3 -B outlines/selvedge/verify_fork.py "$trial-revised"
```

Here `other` points to the separate Python executable. Open Fork.html
to see the effect of shortening the tip in Bold by 24 units. Regular
keeps its point at x = 492. At 550 the tip passes from 500 to 488.
The original handoff and SVGs stay untouched. To continue from the
shorter cut, keep Independent/Family.designspace and its two UFOs.

At each of seven settings, [the comparison](verify_fork.py) checks
all 148 mappings before editing, four tip positions after rounding,
208 protected labels and 21,904 ordered pairs in HarfBuzz. The rebuilt
font uses two GPOS lookups where the original uses one. The positions
still agree. This test does not require identical binary packaging.

## Catch a rotating sign

The first textile table displayed a small dark knot between the thread
counts. At the endpoints × had 12 straight edges in the same order.
The first corner in Regular belonged two steps later in Bold. At 550
every contour remained valid but the crossing almost disappeared.
[FontTools interpolatable](replay.py) independently finds the same
two-point offset in the submitted drawings.

For rings of 3 to 256 matching commands the [staging step](../../crates/glyphry/src/outline/weights/align.rs)
also tests cyclic shifts against the squared travel of endpoints and
controls. The chosen shift brings average squared travel down to at most
one sixteenth of the starting value and below one quarter of the next
choice. The proof marks these changes. Check intentional rotation by eye.
Only × moved in this trial. Stave and Drowse had no new alignments.

The submitted projects keep the original starts. FontTools finds no
correspondence issues in the staged cuts. The multiplication sign spans at
least 480 units in both dimensions in all four static fonts. The old
family handoffs still reproduce their saved cuts with the original
command-based staging. Repack their projects to get the corrected cuts.

## Read a woven specimen

The [catalogue](catalogue.html) takes its lettering from the reopened
cuts and the conventional edit. The [weave program](weave.js) uses the
same intersection rules for six simulated cloth surfaces and the diagrams.
The collection and dimensions are fictional. Build after both revisions.

```sh
python3 -B outlines/selvedge/catalogue.py "$trial-revised"
python3 -B outlines/selvedge/visit.py "$trial-revised"
```

Open Catalogue.html offline. Choose a plate, turn the swatch over and
select the cloth to magnify individual threads. Switch between English and
Russian. Under Compare lettering try the flared arm, the shuttle or the
shorter point. The last cut comes from fontmake and only has a variable
version. At 400 the two pointed tips coincide. Compare them at 700.

The [layout trial](visit.py) checks the positions of individual words
across revisions in Chromium. Two page widths, three plates, two languages,
four fixed weights in two revisions and seven variable settings in three
revisions give 348 layouts. It checks actual font selection on each
plate at 500. The first printed swatch covered its caption. Dimensions
now appear in the footer. The two PDFs each contain three pages. A
separate check with pdffonts found all four static cuts embedded, with
no fallback fonts. Rendering with pdftoppm confirmed the captions and
figures. Desktop editing, physical printing, professional review and
adoption are separate questions.

## Print the cards in Inkscape

Use the revised project folder with Baseline and Reopened from the
[catalogue trial](#read-a-woven-specimen). This separate Linux check
needs Inkscape, Fontconfig, Pillow, Playwright Chromium and Poppler.

```sh
python3 -B outlines/selvedge/cards.py "$revised/Cards.svg"
python3 -B outlines/selvedge/desktop.py "$revised"
```

[Cards.svg generation](cards.py) uses the catalogue's actual warp, weft
and repeat to draw the upper band of each of six bilingual A4 sheet
labels. The 48 live text elements remain editable with the four returned
static cuts available. [Printing](desktop.py) uses private font directories
for earlier static, returned static, returned variable and combined cuts.
Return/Cards.pdf is the static result. No system font installation is needed.

Inkscape 1.4 with Cairo 1.18.4 embedded all four static cuts. Poppler
recovered all 119 words and symbols in each export. At 2,970 px page
height, the revised static ink changed in all 16 words containing E, F,
Е or Ё and nowhere outside their boxes. The horizontal edges of the word
boxes were identical. The variable-only run used Cairo subset names
for the three heavier settings and shifted some word edges by up to
0.0038 pt. With both sets present, this installation chose the statics.
Use one set at a time in production. This tests one Linux print pipeline.
It leaves physical printing, other desktops and independent professional
review open.

## Extend the catalogue to Vietnamese

Begin with both versions from the [phone revision](#pass-on-a-change-across-the-family).
Use the same separate Python interpreter for fontmake as in the
[Designspace fork](#keep-editing-in-another-tool).

```sh
book="$trial-vietnamese"
python3 -B outlines/selvedge/edition.py "$trial-revised" "$book"
"$other" -B outlines/selvedge/fork.py "$book"
python3 -B outlines/selvedge/verify_edition.py "$trial-revised" "$book"
python3 -B outlines/selvedge/catalogue.py "$book"
python3 -B outlines/selvedge/visit.py "$book"
```

The [new sheet](accents.py) reuses the actual letter bodies. It gives
lowercase tone marks room above the breve and circumflex. Capitals set
the two marks beside each other. The dot below is a small diamond.
Reopened.html carries the revised drawing and all 284 mappings. Try
typing Nhành thông, Đà Nẵng and MẪU VẢI. The inventory needed 24 extra
composition rules for 116 mixed spellings. Disabling ccmp in HarfBuzz
broke equivalence for 24 of them.

Compare First/Gaps.html and Reopened/Gaps.html. The first version passed
the original sketch rules. It missed the 44-unit pair floor 83 times in
Regular and 14 times in Bold. GĐ fell to 32. Moving the bars on Đ and đ
and narrowing the accents on I and i cleared all 54,409 tested pairs at
both ends. Of 1,060 flagged pairs across the first variable, 79 missed
by more than a unit. All 1,003 remaining flags in the revision have minima
above 43.66. Treat them as small shortfalls. The [fit](edition.py) retains
every earlier pair and the independent inventory zero.

[Verification](verify_edition.py) compares the four static cuts and seven
variable instances against each earlier version. All 148 old mappings
survived each extension. In Letters.html the shuttle reached E, F, Е, Ё
and eleven new relatives. Fork.html shows the effect of shortening the
point in Bold. At 400 the independent edit leaves all 284 mappings alone.
At the other six weights exactly those 15 change. The HarfBuzz positions
for all 80,656 ordered pairs agree in the two revisions and both fontmake
builds at all seven weights.

The third language adds 174 layouts for 522 in total. Check Catalogue.html
offline and compare the three pages of Catalogue-vi.pdf. Each of the
three PDFs embedded just the four Selvedge cuts in a local Poppler check.
The text is a synthetic editorial proof. Native reading, translation
quality and suitability for a real collection need independent review.

## Print a second language beside Vietnamese

Run the [desktop check](#print-the-cards-in-inkscape) on the expanded
family. Use `en-vi` for English alongside Vietnamese or omit the last
argument for the original English and Russian columns.

```sh
python3 -B outlines/selvedge/cards.py "$book/Cards.svg" ru-vi
python3 -B outlines/selvedge/desktop.py "$book"
```

All 128 words and symbols in Russian and Vietnamese survived the four
exports. The English and Vietnamese sheet retained 129. Word edges moved
less than 0.004 pt in the variable runs. In the static revision, ten words
changed in the first sheet and twelve in the second. No pixels outside
those words changed. The word boxes must stay at least 4 mm inside the
edges of each card and below the woven band. Try replacing Nhành thông
with Nhành thông dài in the SVG. Poppler still extracts the complete
title but the check catches dài beyond the edge of the card.

## Catch a change away from Regular

After [extending the catalogue](#extend-the-catalogue-to-vietnamese), check
the two fontmake builds directly. With no axis selected, both files show
the same drawings. At 625 the point on E moves from 504 to 486. The second
command should exit 1 and list 15 unexpected redraws.

```sh
old="$book/Original.ttf"
new="$book/Short.ttf"
glyphry check "$old" "$new" "$book/Same.json" --samples "$book/Labels.json"
glyphry check "$old" "$new" "$book/Same.json" --samples "$book/Labels.json" --axis wght=625
glyphry check "$old" "$new" "$book/Change.json" --samples "$book/Labels.json" --axis wght=625 --language vi --feature tnum=1 --proof "$book/Tip.html"
```

The third command checks the intended change. At 475, 500, 550, 600, 625
and 700 the same fifteen drawings changed without shifting the 137 samples
or moving the edges of the ink. At 400 the first plan still applies.
All seven direct comparisons agree with the independently saved instances
on the changed set. A non-integer point in a variable font can round to a
whole unit in a saved static cut. Use the direct proof for the exact
position at the chosen location.

For one repeatable check, use All.json from the verification run. It
groups the seven locations into two expected outcomes and includes the
language and tabular setting. Open All.html and follow Ễ from Bold back
to Regular. The [action regression](axis_review.py) uses the earlier
four-letter edit and incorrectly protects the 475 drawing. It checks
that the review opens at 475, the six other checks still run and the
summary keeps the supplied words private.

```sh
glyphry check "$old" "$new" "$book/All.json" --samples "$book/Labels.json" --proof "$book/Review.html"
```

## Read four cuts at 17 px

Use the [Sorrel labels](../sorrel/vietnamese.py) unchanged. They were
held out of the Selvedge fitting and the catalogue. Each one combines
a synthetic name with a dish, in mixed case or capitals.

```sh
for cut in Regular Medium Semibold Bold; do
  python3 -B outlines/sorrel/vietnamese.py "$book/Reopened/Cuts/$cut.ttf" "$book/Reading-$cut"
done
```

Chromium reported Selvedge Medium and Selvedge Semibold under the legacy
family names. The [reader](../editions/languages/readers.py) checks the
embedded family and PostScript names on each line and forces a separate
fallback control. All four cuts rendered the 1,000 labels in both engines
with identical NFC and NFD pixels within each engine. Two labels were
already identical as strings. At 17 px, advance errors against HarfBuzz
were under 0.069 px in FreeType and 0.016 px in Chromium. These measurements
do not predict clipping at other sizes or recognition by a reader.

## Separate the tilde from the roof

The 625 overlay revealed a tiny connection in Ễ. In both masters the
tilde had also joined the roof of Ẫ and Ỗ. `crowded_accent` needs two
separate contours to measure. The new [inspection](../../crates/glyphry/src/outline/sketch/joins.rs)
checks a different case. For a letter with two above marks in its
canonical decomposition it looks for two named source parts occupying
one upper contour after the union. The finding includes both names.
A single hand-drawn mark or a flat TTF without the parts gives this
check no evidence. A join can be deliberate. Use an exception with a
reason after inspecting it.

The historical First build now has three `fused_accent` warnings in
each master. The [regression](../../crates/glyphry-cli/tests/sketch.rs)
keeps the patch blocked under strict review, including after opening
a gap of just five units. One separate Crema language study had nine
joins involving a hat or bowl and an acute or grave. Nine other projects
kept their earlier lint reports. These are visual review prompts.

Moving both marks apart changed six reviewed pairs involving Ư and Ẫ
or their relatives. Moving just the tilde right by 48 units kept all
5,603 Regular and 6,160 Bold pairs. Both revised editions clear strict
review. To [isolate the change](separation.py), recreate a joined copy
from the accepted family. Compare Separate.html at seven weights. The
three redraws keep their true ink bounds and leave all 281 other
mappings unchanged.

```sh
python3 -B outlines/selvedge/separation.py "$book" "$book/Joined"
"$geometry" -B outlines/selvedge/separation.py "$book/Reopened/Cuts/Variable.ttf"
```

For the second command use a Python environment with the dependencies
in [axis.py](../../qa/axis.py). Sampling every integer from 400 to 700
gave 903 HarfBuzz outlines. The closest gap was 47.04 units in Shapely.
Check the marks separately at the intended size and on the actual device.

## Check the same labels across the weight axis

Use the [reading script](reading.py) after verifying the Vietnamese
edition. It needs Pillow with Raqm, Playwright Chromium, HarfBuzz,
FontTools and a local Glyphry CLI.

```sh
python3 -B outlines/selvedge/reading.py "$book" "$book/VariableReading"
```

The test measures all 1,000 strings at each of seven variable weights
from 400 to 700. At 17 px the original and decomposed forms gave the
same pixels within each renderer. Maximum advance differences against
fractional HarfBuzz widths were under 0.077 px in FreeType and 0.016 px
in Chromium. The browser check inspects the selected font for each line
and requires fallback on a separate unsupported control.

Tight bitmap cells gave a different answer at other sizes. At 625,
544 labels crossed the top at 14 px, 262 at 16 px, none at 17 px and
185 at 18 px. Shortening upper marks reduced some counts but increased
the peak loss on Ổ at 16 px from 15 to 56 of 255. Keep the original
heights. With FreeType 2.14.3 a single extra pixel above the line covered
all measured losses at 12, 14, 16, 17, 18, 20, 22, 24, 26, 28, 32 and
34 px across all seven locations. No label crossed below. See 625.png
for magnified pixels. These are local crop measurements. Recheck the
settings of any production renderer.

## Follow the eye of e through a handoff

A fresh agent received only the editable Vietnamese edition, the catalogue
and the installed CLI. The brief asked for one visible change in Bold while
protecting Regular, the unusual zero, figure columns, advances and spacing.
In about six minutes the recipient tried three counters and preferred
the middle width at 75 px. They found little difference at 16–21 px.
The new white space spans 194 units instead of 158. It changes the inner
outline while leaving the crown and outer edge in place.

The recipient had to change the path twice. The shared e reached the
Russian е and the accented Latin letters, but ё had its own shifted copy.
[Replay the edit](eye.py) after the [third language](#extend-the-catalogue-to-vietnamese).

```sh
python3 -B outlines/selvedge/eye.py "$book" "$book-eye"
```

Shared.svg first replaces that copy with a local reference, keeping its
five-unit shift, two diamonds and narrower advance. The standalone Bold
TTF stays byte-identical. Open.svg changes the counter in just one place.
Review.html shows 14 changes at each of six heavier positions and none
at 400. The four static cuts and variable file from Revised.html matched
the recipient's five fonts byte for byte. Independently, HarfBuzz retained
the positions of all 80,656 ordered pairs at seven weights and the
[reading trial](#check-the-same-labels-across-the-weight-axis) passed
on the returned variable.

Compare font bytes using the font's sha256. The source_sha256 in a
[preview or apply report](../../crates/glyphry/src/outline/edit.rs)
covers the artwork being written. The [project fingerprint](../../crates/glyphry/src/outline/source.rs)
in masters covers the whole source. The two identifiers differed even
when the reopened directory was identical.

This is a source-level repair for one known drawing. The next test is
creating and moving such references from accepted pages without a
one-off script. See [C49](../../qa/LARGE-OUTLINES.md).
