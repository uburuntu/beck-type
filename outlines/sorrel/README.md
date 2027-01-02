# Sorrel

A fresh creator worked outside the checkout with the installed Linux
tool and skill from 143d1c5. The entire creative brief was a sentence.

> Design an original warm, low-contrast sans for a bilingual community cookbook, with English and Russian recipe paragraphs that stay easy to read at 17 px on a phone, clear fixed-width quantities and a distinctive hand-drawn zero.

The agent could draw and measure with local tools. No earlier projects,
conversation, network, installed designs or reference artwork were supplied.
The accessible tools and supplied skill were already in place when timing
began. The experiment allowed 27 minutes. The agent finished in 17 min 51 s.

| Elapsed | Observed by the creator |
|---|---|
| 49 s | First PNG at 17 and 64 px with noon 200 and молоко 200 |
| 4 min 55 s | Both alphabets and ten fixed figures |
| 6 min 15 s | First complete recipe proof with all 12 labels |
| 6 min 34 s | First font with 192 mappings |
| 7 min 51 s | First phone layout in Chromium |
| 9 min 19 s | Independent seeded zero |
| 10 min 51 s | Reworked figures and 255 mappings |
| 13 min 01 s | Spaced handoff reopened |
| 13 min 21 s | First proof of revised e and relatives |
| 13 min 57 s | Final handoff reopened |
| 16 min 53 s | Full clean rebuild matched |

## Reproduce the accepted edit

Use a fresh destination, the Glyphry CLI, and the Python dependencies
from the typography job in [CI](../../.github/workflows/glyphry.yml).

```sh
trial=$(mktemp -d)/sorrel
python3 -B outlines/sorrel/replay.py "$trial"
python3 -B outlines/sorrel/read.py "$trial"
```

Open Revision.html for the raised arm and wider opening. The replay
starts from the [refined artwork](refined.svg), adds the [seed](seed.svg)
and [pair fit](fit.json), reopens Control.html and changes [one definition](arm.svg).
The resulting Handoff.html contains the original designer’s revised font.
Both font digests match the trial. Nine mappings changed. All 157 earlier
labels retained placement. These include labels already seen during design.

The artist enlarged the interior of the zero after seeing just two strongly
covered pixels in one 17 px render. The redraw reached three in all four
horizontal phases. The creator reported that the best overlap between З and
3 fell from 89.6% to 65.2% after redrawing the numeral. The [rotated readings](#three-rotated-reviews) below
still found confusion between the two characters.

The creator declined the proposed 24-unit opening of oo and 165-unit
tightening of Гр. They kept oo, chose −122 for Гр after seeing Груша, and
set TA and ТА to −75. They wrote a helper to expand edge groups and relax
pairs near accents. The resulting 2,055 adjustments cleared a 30-unit floor
on all 49,600 pairs assessed. The scan excludes mixed-script letter pairs.

The artist also wrote drawing and revision scripts, report summaries, a
proof cropper, browser layout and verification helpers. The first f and j
extended past their pages. An unchanged zero was rejected. A missing ø
was caught by checking sample coverage separately. Assuming that every
mode had the same JSON fields caused two helper errors. The first quantity
column aligned the ends of units, leaving the actual numbers staggered.

## Keep quantities together

The creator’s blank U+00A0 drawing failed. After the trial, a second
reopening added [three spaces](../#set-space-widths) through the manifest.
Inspect Added.html and reopen Reader.html. The same 157 labels and all
earlier drawings survived. The ten digits still advance 560 units each.

[Recipe.html source](recipe.html) adapts the designer’s soup reader. The
returned font supplies figure spaces for quantity padding, narrow no-break
spaces before short units and ordinary no-break spaces before minutes.
At 320 px the first implementation left 12– at the end of a line and 15
minutes on the next. The recipe now protects the whole range. A separate
72 px control lets Chromium split 200 ml with an ordinary space and checks
both no-break spaces keep it together.

[The browser trial](read.py) checks four serving counts in both languages at
320, 360, 390 and 740 CSS px. It verifies 160 aligned amounts, 64 unbroken
durations, selected fonts and page width. These are Linux Chromium
emulations. No physical phone, native reading, print or adoption result
is implied. Keep fonts and proofs private with the accompanying notice.

## Read the rejected fit

The original optical trial used the 192-character font. To isolate spacing,
this [comparison](spacing.py) uses exactly the same 255 refined drawings in
all six versions, before the revised e. Use the same trial folder as above.

```sh
python3 -B outlines/sorrel/spacing.py "$trial" "$trial-spacing"
```

The [original labels](fitting.json) and [tuning](tuning.json) reproduce the
creator’s two contested suggestions. The other automatic methods use the
same 56-unit minimum and 14-unit threshold. The nearest and full fits
exceeded the 8,192-pair proposal limit. Each took two passes with the
first batch held fixed.

These are counts of gaps below 55 and above 150 in 1,249 occurrences in
[100 English](en.txt) and [100 Russian](ru.txt) words absent from the
fitting and protection lists. The full scan covers 49,600 ordered pairs.
Distance sums the absolute difference in kerning from the designer across
the 1,249 occurrences. It measures agreement with one designer.

| Fit | Adjustments | Below 55 | Above 150 | Distance | Full scan below 30 |
|---|---:|---:|---:|---:|---:|
| Plain | 0 | 25 | 23 | 4,102 | 130 |
| Designer | 2,055 | 7 | 17 | 0 | 0 |
| Nearest | 16,306 | 2 | 0 | 67,350 | 1 |
| Optical | 9,969 | 0 | 22 | 15,503 | 1 |
| Restrained | 7,062 | 0 | 33 | 14,305 | 1 |
| Tuned | 4,971 | 0 | 15 | 7,070 | 30 |

Tuning suggested +24 on oo and −165 on Гр. It treated TA and ТА
differently because the sample contains only the Latin pair. The designer
matched both by hand. The restrained fit left Гр alone and chose −67 for
both capital pairs. It did worse on the wide gaps here than in Selvedge.
The designer’s settings are closer to no kerning than to any automatic
method. Open en.html and ru.html at 17 px for blinded comparisons before
looking at the key. See the [rotated reviews](#three-rotated-reviews) for a subset.

All automatic versions left a 25.68-unit gap in _j. The tuning also
excludes unseen lowercase to uppercase pairs. Twenty-nine of those fell
below 30. A clean sample cannot replace a separate full scan.

The separate opening pass in the replay keeps the six comparisons
unchanged. It now includes punctuation even where the optical profile
has no common rows. The _j proposal adds five units, bringing the closest
curves to 30.03. All 30 proposed changes together cleared the 49,600-pair
scan on the preview font. The [small regression](../../crates/glyphry-cli/tests/sketch.rs)
keeps a deliberate _j join and a protected score untouched. The same
drawing next to a digit still needs a manual decision.

## Reuse pair choices

The original helper expanded groups and corrected for clearance in
several passes. After the trial, [a grouped file](fit.json) captured
the resulting absolute choices in 236 rules for 1,919 pairs and 136
individual adjustments. It is 9,548 bytes versus 28,448 for the original
literal list. The two proposals matched byte for byte. The replay checks
the original control and revision font digests after this change. The
groups are one possible way to organize the approved results. They do
not establish which letters must always share an edge.

Try changing the cap A adjustment before T on a fresh copy. To keep a
local decision on ÀT, list it in keep. An existing conflicting value
makes the SDK stop and identify the rule and pair before writing a patch.

## Compare with a conventional build

A second fresh agent got the same brief, model, 27-minute limit, empty
work directory and local Python tools. This time the agent used FontTools
directly without Glyphry or the skill. Neither trial had network access
to look for extra packages. The trials ran one after the other. Elapsed
times come from creator records and include looking at proofs.

| Checkpoint | Sorrel with Glyphry | Kovrik with FontTools |
|---|---:|---:|
| First image | 0:49 | 0:59 |
| Basic font | 6:34 | 6:28 |
| Bilingual phone view | 7:51 | 7:49 |
| Shared revision | 13:21 | 10:28 |
| Revised handoff | 13:57 | 14:48 |
| Finished checks and notes | 17:51 | 17:13 |

Kovrik's first basic font lacked ½. The next had 228 mappings at
6:50. The final has 285, including selected fractions, and 711 pairs.
A fresh build from the supplied UFO using the creator’s own compiler
matched the TTF byte for byte (a37416313fa). Between the first complete
draft and final, Glyphry counted 57 additions and 157 redraws, an
adjustment to Ф metrics and no change to the independent zero.

The creator implemented overlap removal with FontTools intersections,
winding and splitting. Coincident edges in д and л broke the first pass.
The creator also wrote a UFO exporter and compiler and separate proof,
spacing and validation helpers. Sorrel needed its own group expansion
and proof helpers. A typical connected FontTools workflow could install
additional packages. Different designs, drawing orders and coverage
make this one pair of trials a poor basis for any speed claim.

## Read the frozen fonts

[Generate](reader.py) the sheets privately with the original two final
TTFs, Noto Sans Regular 2.004 and the Sorrel and [Cotyl](../cotyl/)
spacing directories. The conventional font is a private trial artifact.
The script checks the font digests of the compared treatments against
the reports and the PostScript names actually selected by Chromium.
The first 27 strings have no recipe context. Recipe 1 uses 17 px,
recipe 2 matches the outline height of x to Sorrel's 8.755 px.
Each font appears once in each column per sheet. The word sheets
compare three distinct layouts of identical drawings per row at
17 px for Sorrel and 22 px for Cotyl. Sampling just words that change
overrepresents the effect of spacing on running text.

```sh
python3 -B outlines/sorrel/reader.py review Sorrel.ttf Kovrik-Regular.ttf NotoSans-Regular.ttf sorrel-spacing cotyl-spacing 1741 --rotate 0
```

Give the reader only the seven PNGs in images. Keep key.json separate.
Ask for literal readings of codes.png first, then preferences for warm,
readable cookbook text in each passage and even spacing per word. Allow
ties. Save codes.json as an object keyed by 1A through 9C. In choices.json
use the other six sheet basenames without extensions as keys. Each value
is one string with A, B, C or = per row in order. Put both in review.

```sh
python3 -B outlines/sorrel/results.py review
```

For two more independent sessions, generate new directories with rotations
1 and 2 and pass all three directories to [the scorer](results.py).
These rotate the fonts, keeping strings fixed so each face sees each
challenge. Blindness here means withholding identities, prior reviews
and keys. Similar agents can share perceptual biases.

### Three rotated reviews

Three fresh agents saw only the seven images at original size. They knew
which rows used Cyrillic. Each transcribed the first image before seeing
the passages or spacing sheets. They used Chromium 151.0.7922.34 images
with seed 1741 and rotations 0, 1 and 2. All three selected Kovrik on
**all six passages** over Sorrel and Noto Sans. They cited warmth,
stroke weight, the foot on l and breaks around quantities. Sorrel left
18 at the end of a line. All three faces stranded “serving” in one
passage. These are six comparisons repeated across three sessions.
They do not establish a preference for a particular toolchain.

| Rotation | Literal matches | Missed face on З vs 3 | A / B / C choices across 48 words | Ties |
|---|---:|---|---|---:|
| 0 | 24 / 27 | All three | 0 / 11 / 3 | 34 |
| 1 | 25 / 27 | Kovrik, Sorrel | 6 / 12 / 4 | 26 |
| 2 | 25 / 27 | Kovrik, Noto Sans | 15 / 11 / 4 | 18 |

Seven of the nine strings mixing З and 3 failed. All 72 other readings
matched. The modified Sorrel numeral has a flat top and a diagonal, and
the overlap score improved. Neither observation predicts recognition.
Test new spellings with context and record what the reader actually sees.

| Spacing at use size | Plain | Hand | Optical | Ties |
|---|---:|---:|---:|---:|
| Sorrel English, 17 px | 3 | 10 | 2 | 21 |
| Sorrel Russian, 17 px | 4 | 11 | 3 | 18 |
| Cotyl English, 22 px | 4 | 7 | 4 | 21 |
| Cotyl Russian, 22 px | 6 | 5 | 7 | 18 |

Each row above combines three decisions on each of twelve words.
Counting each word once, at least two readers agreed on seven hand
settings in Sorrel, one plain, no optical and thirteen ties. Three
words split three ways. In Cotyl, two hand and two optical settings
won a majority, fifteen tied and five split. The middle column got
34 of 66 outright choices. The scorer compares all three pairs of
treatments at each fixed column across rotations. Of 432 such checks
only one was pixel identical, Hand and Optical on Visor in column B.
A visible pixel change can still be too slight to favor a setting.

All three chose the hand setting of Turnips. Its advance changes by
−59 units from plain, compared with −107 for optical. In Клюква
the artist added 34 units, optical added 140 and two readers favored
the artist. In Cotyl two preferred the tighter optical Кувшинка.
Keep optical fitting optional. Try calibrating how much to open and
tighten from a creator’s own examples and check unrelated pairs.

These are agent impressions from the same model family. Human reading,
native review, physical phones and continued use remain open.

## Enlarge the half

One reviewer found ½ small in all three faces. Try the [UFO export](../#edit-a-static-master-elsewhere)
on the reopened Reader project. The [independent edit](fraction.py) uses
ufoLib2 on a separate copy. It lowers the base of the 1, shortens its
foot, broadens the upright, steepens the slash and raises the 2. Compare
the two fonts at 17 px and enlarged before accepting a change.

[Continuous verification](../check_ufo.py) takes the isolated fontmake
Python executable, a fresh output directory and the replay directories
of Sorrel, Drowse repeats and Crema language cards. The comparisons use
FontTools 4.61.1, fontmake 3.12.2 and ufoLib2 0.19.1.

The untouched rebuilds preserved all 258, 82 and 284 mappings respectively.
HarfBuzz agreed on glyph IDs, clusters, advances and offsets for all
153,944 ordered pairs across the three faces. Drowse still alternates
eight repeated letters. Crema's first rebuild shortened ко́т by 52 units.
The default ufo2ft kern writer skipped the combining acute and applied
от across it. The exported writer settings now keep both widths at 1,532.
Tests include real stacks without precomposed shortcuts.

A first test fed HOOOY and КОООТ to HarfBuzz as one Latin run. It missed
the Cyrillic kerning in the independent build, which separates lookups
by script. The replay now uses the SDK's actual script runs for whole
labels and HarfBuzz for pairs.

Open Sorrel/Half.png in the fresh output. Only ½ changed in Larger.ttf.
Its advance and all 257 other mappings stayed fixed. HarfBuzz matched
the 66,564 pairs again, and all 162 labels retained positions. The new
shape remains a separate design proposal awaiting a reading trial.

## Transfer spacing across scripts

Use the initial projects from [the packet](../cotyl/) and the cookbook,
a fresh destination and the same command as the typography job.

```sh
python3 -B outlines/calibrate.py cotyl sorrel calibrated
```

The [experiment](../calibrate.py) starts with the accepted outlines,
Cotyl’s 95 earlier manual settings and no Sorrel kerning. It measures
the same practice text and uses the artist’s final choice for each
pair that received a suggestion, including a deliberate zero when
there was no adjustment. This reconstructs decisions from a finished
font. Neither creator used the new tool during the original trial.

The [calibrated pass](../#calibrate-spacing-from-reviewed-pairs) uses
a list of 64 pairs in Cotyl and 137 in Sorrel. The percentages learned
for opening and tightening differ substantially.

| Face | Capital tighten | Capital open | Lowercase tighten | Lowercase open |
|---|---:|---:|---:|---:|
| Cotyl | 53 | 67 | 52 | 66 |
| Sorrel | 55 | 20 | 54 | 35 |

All three proposal methods receive the same pending nonzero settings.
Only the calibrated version also protects the reviewed zeroes. Measure
the result on the earlier 200 unfamiliar words per design, excluding
**every pair present in practice text or initial settings**. Count each
remaining occurrence, summing absolute differences in units from the
designer’s choice. Lower is closer. The fixed percentages are those
in the original tuning files.

| Face | Occurrences | Start | Full | Fixed percentages | Calibrated |
|---|---:|---:|---:|---:|---:|
| Cotyl | 774 | 2,280 | 6,568 | 1,119 | 879 |
| Sorrel | 702 | 2,018 | 9,837 | 3,837 | 838 |

Counting distinct pairs once gave the same ordering on 410 Cotyl and
391 Sorrel pairs. All advances and outlines matched. The 19,705-pair
Cotyl scan met the 40-unit minimum. The 49,600-pair Sorrel scan found
31 gaps below 30. A separate opening pass on a copy cleared the scan
without changing a reviewed pair. Explore Read.html in each folder for
the original comparisons before opening those gaps.

### What happens with one script

Keep only the examples from one language. Compare against the other
100 words with the same initial settings. Exclude all initially set
pairs. No words are supplied during the fit, so the fixed recipe now
uses 55 percent throughout, except skipped lowercase to uppercase pairs.

| Face | Examples → target | Occurrences | Start | Fixed | Calibrated |
|---|---|---:|---:|---:|---:|
| Cotyl | 33 English → Russian | 535 | 1,728 | 756 | 1,320 |
| Cotyl | 31 Russian → English | 558 | 836 | 522 | 289 |
| Sorrel | 62 English → Russian | 553 | 2,000 | 2,447 | 945 |
| Sorrel | 75 Russian → English | 696 | 2,102 | 3,216 | 766 |

The English examples in Cotyl gave zero strength to lowercase tightening.
The Russian ones gave it 52 percent. Keep both options available and
review each script before accepting the result. The designs and their
spacing had already informed this experiment. Agreement with these two
artists cannot establish preference or predict how a new face will read.

## Read a letter or a numeral in context

[Rebuild Sorrel](#reproduce-the-accepted-edit) first. Keep the reports,
sample list and fonts with the organizer. The numbered PNGs are the only
files the readers need. Give each new reader one rotation at the original
size. Request a literal transcription in order, preserving case, script,
punctuation and any mistakes. Accept `null` for unreadable cells. Do not
reveal the target characters, alternatives or earlier answers.

```sh
out=$(mktemp -d)/recognition
python3 -B outlines/sorrel/context.py "$trial" "$out"
# Each reply has a sheet ID and a readings array, as in glyphry tally.
python3 -B outlines/sorrel/context.py "$out" reply0.json reply1.json reply2.json
```

The [trial](context.py) restores the [first rounded numeral](round.svg)
from the creator's initial sheet in one copy of the final project. The
second keeps the approved flat top. The third drops the approved 3 by
175 units to start at x-height. The other numerals still sit on the
baseline. This conspicuous mismatch tests the effect of vertical position.
It would need a separate design review as part of a full figure set.

Each of 63 strings appears in each version once across three rotations.
All advances and sample positions match. Only the 27 cells containing a
numeral 3 have different outlines. Read results by context. An accurate
reading of a name or quantity can come from familiarity with its spelling.
The deliberate substitutions test whether the same reader notices a
digit inside a name or a letter inside a quantity. The seven groups have
nine examples each. They include invented names and controls without
either character. A correct transcription is evidence about one spelling,
size and reader. It cannot establish native fluency or general readability.

### What the readers actually copied

Three fresh agents each read one unlabeled 17 px sheet without the key,
a list of alternatives or an opportunity to enlarge the image. The table
counts exact strings, with nine per cell. No reader skipped a string.
Each string appeared in each version for a different reader. The version
names below identify the digit design even on lines without that digit.

| Context | Round | Flat | Descending |
|---|---:|---:|---:|
| Code containing З | 0 | 0 | 0 |
| Code containing З and 3 | 0 | 0 | 0 |
| Ordinary name | 6 | 5 | 8 |
| Ordinary quantity | 9 | 5 | 0 |
| Digit in a name | 1 | 1 | 0 |
| Letter in a quantity | 0 | 0 | 0 |
| Neither character | 9 | 9 | 9 |
| Total out of 63 | 25 | 20 | 17 |

All replies preserved string lengths. Across rotations the readers copied
89 of 108 uppercase З as 3. Of 27 actual threes per design, they read
19 rounded, 10 flat and zero descending ones as digits. They read 26
descending figures as lowercase з. The 27 correct controls and 54 missed
mixed codes show how strongly the result depends on the sample set.
Even the identical names varied across readers. The earlier short strings
were much easier. Keep the dropping numeral as a failure control. For a
new design try changing the letter as well as the numeral, with a visible
reference alphabet for unfamiliar forms. Test human reading separately.

## A Vietnamese cookbook chapter

Before the new creator saw the brief, we set aside twenty synthetic names
paired with twenty-five dishes, in mixed case and all capitals. That gives
1,000 distinct labels. The strings in [vietnamese.py](vietnamese.py) are
combinations of a small vocabulary. They test reuse across neighbours,
case and spelling. They cannot establish language coverage.

```sh
python3 -B outlines/sorrel/vietnamese.py revised/Sorrel.ttf readings
```

Use the dependencies from [the Crema study](../editions/languages/).
At 17 px the [same reader](../editions/languages/readers.py) checks the
font selected for every line, both spellings, pixels inside the line box
and advances against HarfBuzz. With Noto Sans Regular as a control and
`--control "Aא"` to require fallback on a separate line, all 1,000 pairs
matched within each renderer. For 998 the two spellings differ in bytes.
The largest advance differences were 0.069 px in FreeType via Raqm and
0.016 px in Chromium, rounded up.

The creator's first combined master had 338 drawing groups across the
three languages. Its 84,085 bytes fit the size budget, but the CLI capped
a sheet at 256 groups. The designer used a separate sheet for 102 new
drawings. The [updated reader](../../crates/glyphry/src/outline/prepare/sheet.rs)
accepts 512 groups within the same 256 KiB and counts source lines in
one pass. Replaying that original combined master kept all 258 earlier
mappings including the custom zero. Packing, reopening and exporting the
sheet recovered every byte. All 360 mapped drawings and metrics agreed
with the split export. Check kerning and shaped words separately.

### Reopen and fit the chapter

A separate creator used the private wheel at db64351, the installed
skill and Reader.html alone. The first line took 1 min 43 s. All 102
additions exported in 2 min 37 s. A shared revision exported after
5 min 17 s. The [drawing program](vowels.py) reproduces the initial
and final additions. Use the directory from the original Sorrel replay.

```sh
python3 -B outlines/sorrel/chapter.py "$trial" "$chapter"
```

Open First-review.html and Revised-review.html. The creator's first
strict proof passed on db64351. The new `crowded_accent` rule measures
gaps of 4.17, 8.43 and 9.36 units inside Ẵ, Ắ and Ằ. These are rounded
quadratic outlines. The creator independently estimated 4.26, 8.44 and
9.36 by sampling curves. Strict review now holds the first proposal and
passes the revision. Ten comparison builds raised no new warnings.
They covered Crema before and after its language extension, Lintel,
Cotyl, Sorrel before the extension and after the spelling repair,
Shoal, both Selvedge masters and Puffin Pocket.

Open First.png and Revised.png to compare actual pixels. FreeType placed ink beyond a [tight line crop](../../qa/TYPE-DESIGN.md#check-a-tight-line-crop).
We told the creator about the 17 px risk and withheld the actual
1,000 labels. The revision moved capital tones to the side, reshaped
the breve and made room below ỵ. Here are the affected label counts.

| Version | 16 px | 17 px | 18 px | 24 px | 32 px |
|---|---:|---:|---:|---:|---:|
| First | 573 | 50 | 462 | 0 | 0 |
| Revised | 573 | 0 | 430 | 0 | 0 |

At 17 px Chromium and FreeType rendered all labels within the box
after revision. Both spellings matched within each renderer. The worst
advance error against HarfBuzz was under 0.096 px. The inherited Å
still extends a pixel high on its own. It was outside the brief.

Both exports match the creator's split files byte for byte. Combined.html
regenerates 337 groups from one sheet and retains the independent zero.
Both versions preserved 157 earlier labels, all 2,055 pair adjustments
and the three special spaces. The revised font adds 4,183 pairs. Keep
the native-language judgment open. Check partially composed input
separately. Chromium substituted another font in 28 of 116 extra
spellings including ă followed by U+0323.

### Handle partly composed input

Try the [alternate spellings](mixed.py) on the reopened chapter.

```sh
python3 -B outlines/sorrel/mixed.py "$chapter" "$mixed"
glyphry attach "$chapter/Returned" --samples "$mixed/forms.json"
```

The 146 ordinary letters and tone combinations all worked. The SDK
found 116 other spellings, including a vowel already bearing a tone
followed by U+031B. Those same 28 gaps appeared independently in
HarfBuzz, FreeType and Chromium. Chromium used Liberation Serif for
the whole cluster on this machine.

We reused the horn and dot below in two new panels and applied the
[canonical pairs](../#compose-an-intermediate-spelling) in `mixed.recipe`.
With `ccmp` disabled the font supplies every drawing, yet 24 spellings
still differ in layout. With it enabled all 116 match their NFC glyphs,
positions and pixels in the two renderers. The 360 earlier mappings,
157 protected labels and 2,000 recipe lines kept their metrics. Compare
Before.html, Disabled.html and After.html. Composed.html is a separate
editable follow-up to the creator's handoff.

We exported the static UFO and used the included fontmake instructions
with `--keep-overlaps`. All 116 spellings and 2,000 label placements
survived. The default overlap filter rejected quadratic segments on !.
These checks cover this input set and the specified shapers. They cannot
establish arbitrary Vietnamese mark support or native reading quality.
