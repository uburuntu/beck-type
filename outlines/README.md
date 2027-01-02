# Draw a display face in SVG

You can use an illustration editor or generate the paths in code. Keep the
page as part of each drawing. Its width sets how far the next letter moves.
The whitespace on either side of the path sets the spacing you see.

See how [Leaflet](leaflet/) went from a painted seed packet to
[15 meadow puzzles](../arcade/nectar/). For a rounder display face,
try [Knotbit](knotbit/) in [Snail Mail](../arcade/snail/).

[Install Glyphry](../README.md#develop-glyphry) and start a private draft.

```sh
glyphry init flare "Flare" --outline
glyphry build flare
glyphry proof flare/Flare.ttf "A 00" before.svg
glyphry propose flare 0 flare/diamond.svg > zero.json
glyphry preview flare zero.json "A 00" proposed.svg
```

Compare the two SVGs at 16, 32 and 64 px. To keep the diamond, run
`glyphry apply flare zero.json`. It replaces `flare/art/zero.svg` and
exports the checked font. The SHA-256 of the font should match the preview.
To keep the old drawing, leave the proposal unapplied.

To see how close two letters should sit, open the [pair editor](spacing/)
with `glyphry spacing flare pairs.html`. Use it with a sample from your
game once the project covers all the letters in that sample.

[Check for touching edges in a proposed drawing](spin/) or [leave
just enough room beside a curve](toovo/). The sample file works with
`spacing`, `clearance` and `compare-text`. Only the ink check can find
a new contact when every glyph position stays fixed.

## Start a typeface from scratch

[Install Glyphry](../README.md#develop-glyphry). In an empty folder, save the
SVG from `glyphry sheet --help` as `lamps.svg`. It draws L and shares one
stem between Latin I and Cyrillic І. Replace the SVG and sample words
with your own when you’re ready.

```sh
glyphry init lamps Lamps --outline --empty
echo '["LIL","ILL"]' > words.json
glyphry sketch lamps lamps.svg --samples words.json --refresh desk.png --patch first.json
```

Open `desk.png`. Fix the marked drawings together and repeat the sketch.
Use a fresh patch name if one already exists. Add `--cutout white` if
white paint erases ink. Check both `complete` and `samples.complete` in
the JSON. A valid font can still lack a letter your reader will type.

Once you have a complete proposal, try the font in a browser with
`glyphry sheet lamps first.json --samples words.json --proof first.html`.
Open `first.html` locally. Read the words at 24 and 64 px. Choose
**Enlarge** and use the left and right arrows to [inspect every drawing](#review-the-silhouette),
even after a clean strict sketch. Leave the filters on **All** and
**All parts** where available.

If you like it, run `glyphry apply lamps first.json`. This writes
`lamps/Lamps.ttf` and keeps the source editable. Keep private drafts local.

### Which command comes next?

- **Redraw the sheet.** Use `glyphry redraw lamps --sheet before.svg`,
  edit a copy and pass the copy to `sketch` with `--from before.svg`.
  Use `board` to inspect raw artwork and `sheet` for the compiled result.
- **Grow beyond one sheet.** One project has one master SVG, up to 512
  drawing groups and 256 KiB. A group can serve several characters.
  `--from` identifies the previous master. A revision must account for its
  existing groups. Append new groups there or [add individual pages](#add-new-characters).
- **Set spacing.** Use [kerning classes and exceptions](#set-related-pairs-together)
  with `glyphry kern lamps pairs.json > spacing.patch`. Review the patch
  before applying. Keep the rules file alongside the source.
- **Check pairs outside the sample.** After fitting, run
  `glyphry clearance lamps --all-pairs --min-gap 32`. Choose a gap for
  your design. If the scan finds crowding, try [opening tight pairs](#open-tight-pairs)
  and inspect the words again.

For separate [SVG pages](#bring-a-drawing) named `tee.svg` and `vee.svg`,
prepare up to 256 pages per batch in a new directory. Use one `--add`
per new group. The example assumes T and V have no mapping yet.

```sh
glyphry prepare lamps ready tee.svg vee.svg --unite
glyphry propose lamps --add T ready/tee.svg --add V ready/vee.svg > more.patch
glyphry sketch lamps --review more.patch --proof more.png
```

Review the new letters, then run `glyphry apply lamps more.patch`.
Keep the original pages too. A raw master SVG omits those separate
drawings, so [pack the project](#hand-off-an-outline) for another editor.

## Several letters on one sheet

[Alder Bark](bobbin/) shares glints and cuts across a bilingual title.
[Sunwheel](sunwheel/) uses a smaller drawing grid and keeps a hand-cut
digit while changing fourteen letters. Both projects use ordinary SVG
definitions and local references. Try `glyphry sheet --help` for a two-letter
example. To see what the next edit will affect, filter the offline sheet
proof by part name. Select a drawing for the exact Unicode characters,
metrics and an overlay of the compiled versions.

[![A shared detail changed in twelve drawings while the heart in О stayed in place](bobbin/review.png)](bobbin/)

## Sketch a sheet

For a PNG you can read immediately, try the two-letter example from
`glyphry sheet --help`. Save its SVG as `lamps.svg` and run

```sh
glyphry init lamps Lamps --outline --empty
echo '["LIL","ILL"]' > words.json
glyphry sketch lamps lamps.svg --refresh desk.png --samples words.json --sizes 24,64
```

Edit the SVG and repeat the last command. Only `--refresh` can replace
a previous sketch PNG. Use `--proof new.png` for a separate image.
The report distinguishes failures during resolution, painting, geometry
checks, fitting the page and shaping pairs. Inspect the local panel line,
crossed sides, excess in font units and the actual shaping runs. Invalid
drawings have red cells. A failed candidate returns status 1, leaves the
project alone and writes no patch. A fatal sheet or file error returns
a diagnostic on stderr and leaves any old image in place.

Use `--hide spot` to compare against a second line with references to
`#spot` removed. Repeat for other shared details. Both lines keep the same
positions. Check `image.blank_without_parts` when a detail forms an entire
glyph. Use `--cutout white` if white erases ink. Look at the JSON for
sample coverage and clipping. A plus sign marks a line cut short at the
right edge. The PNG contains up to twelve samples. All supplied lines
are checked, including ones beyond the image. The LABELS header shows
how many passed. Red line numbers mark unsupported labels. If the first
gap has a missing code point the header shows it. Check `samples.complete`
and the one-based `samples.incomplete` list before signing off. The
top-level `complete` describes the build. Missing labels alone do not
block a partial alphabet. Keep private samples and proofs local. The TTF contours are drawn without platform hinting.

Use `glyphry sketch lamps lamps.svg --try-font --proof type.html --samples words.json`
to type with the same font used in the sketch. This private HTML embeds
the font, rights notice and supplied labels. An incomplete sheet lists
omitted drawings, sample numbers and unavailable layout features. Missing
characters show placeholders. Use the PNG or `inspect` for spellings that
depend on shaping across an absent Unicode mapping.

Choose **Browse at 250 px** in a browser proof to scan one page of
drawings at a time. Open a drawing for its full mapping and metrics.
The title preview stays available at 24 and 64 px.

When a contour collapses while combining objects, check which side
lost the segment. Adding an object can change the conversion grid for
earlier ink. The first reported contour and segment count from one on
that operand, after expanding strokes and transforms. Local SVG
coordinates are relative to the glyph page. Use them to inspect the
join even when the original command order changed during a union.

### Review the silhouette

Look where curves meet bars and where a stroke ends against itself.
A small notch or sudden bend can slip through strict review. In the
[sheet proof](#start-a-typeface-from-scratch), type a single letter in
**Title** and choose **256 px** to see the compiled shape up close.
Compare it with the source before moving a point.

Read the close-ups alongside the words. For a finish that should feel
drawn in one motion, trace both borders from the stem to the tip. Check
that the taper and direction make sense at the intended reading size.
State which strokes should end this way and compare the letters on both
sides of the divider. The presence of a shared part alone says little
about whether it belongs there.

`sketch` reports `outline_review.findings` on the final rounded contours.
Each finding includes the group, local `svg_bounds` in the 1,000-unit
page grid, measurements and a next step. `shown` lists the zero-based
finding indices that fit in the PNG. Read the JSON for the rest.

| Finding | What prompts a second look |
|---|---|
| `abrupt_terminal` | At least 35° of direction change at a transition between the contour and a small shared part near a round stroke end. Inspect the two borders in the enlarged join. |
| `terminal_distribution` | Two or more similar ends carry the same part and another lacks it. Compare the two sets before extending or removing the finish. |
| `hidden_layer` | Under 10% of a shared shape’s sampled edge survives where at least half is visible in another group. Red marks the source shape over the result. |
| `edge_projection` | A straight edge leaves its line by 1–24 units toward the outside and returns within 100 units. Look for a protruding cap or bowl. |
| `detached_foot` | A small separate shape and a taller body rest on the same baseline. Inspect where the diagonal or stem should meet the red foot. |
| `crowded_accent` | In a letter with a combining mark in its canonical decomposition, a detached shape above or below the body comes within 12 units of another exterior. Inspect both ends of the measured gap. |
| `fused_accent` | A letter decomposes to two marks above. Two separately named parts became one upper contour. Inspect both in the [Selvedge trial](selvedge/#separate-the-tilde-from-the-roof). |
| `rounded_turn` | A smooth join between quadratics gained a turn of at least 12° in the exported contours. Compare the magnified point with the source before deciding whether to adjust the controls. |
| `narrow_opening` | A gap of at most 12 units opens into a large counter. Check the enlarged gap at the join and at the intended reading size. |

The [break checks](../crates/glyphry/src/outline/sketch/joins/breaks.rs)
look at the final contours of letters and digits, including independent
pages. A detached piece must be at least 15% of cap height wide and 6%
tall, and at most 48% of the height of the taller body. Both start
within 7% of cap height of the baseline. A narrow opening must lead to
a counter of at least 2.5% of the square of cap height. The check
projects each vertex onto other segments of its outline and samples
the gap for white space. It can miss an opening between two curve
interiors. Stencil cuts may be deliberate. Inspect
[the five Selvedge cases](selvedge/#check-broken-joins) before deciding.

The terminal checks use the rightmost eligible near-vertical, round-ended
stroke near the baseline. They compare width, slope and height. They need
open strokes and local SVG instances on the source sheet. Visibility
compares positive shapes inside the same definition. A detail hidden in
every use can escape the comparison. Loose pages and independent redraws
still get the straight-edge check. These are prompts for judgment.

### Lint policy

Run every visual check while drawing. Keep exploring with a normal sketch.
Before handing off the work, run the same checks in strict mode.

```sh
glyphry sketch lamps lamps.svg --strict --refresh desk.png --patch first.json
```

| Result | How to handle it |
|---|---|
| Error | Correct the source. Invalid drawings, failed shaping and conflicts always prevent a patch. |
| Warning | Inspect the image and measurements. A strict sketch withholds the patch and exits 1. |
| Note | A recorded exception matches this finding. The JSON retains the evidence. The close-up no longer takes space in the PNG. |

The findings above and `lower_bar_spread` use the same policy.
In JSON, follow each `lint.diagnostics[].location` as a JSON Pointer in the
same report. Check `lint.blocked` separately from `complete`, which records
build validity. A truncated scan or unused exception also blocks strict
review. An incomplete proposal still cannot produce an installable patch.

To review every finding, including notes and warnings beyond the printed
close-ups, make an offline page. Keep it private. The page includes the
sketch, sample image and relevant outlines.

```sh
glyphry sketch lamps lamps.svg --strict --proof review.html
```

1. Open **Findings**. Compare the whole glyph with the detail, zoom and
   toggle the overlay. Use **Sheet** to see the words.
2. Leave a problem open for a redraw. For a deliberate detail, describe
   the effect and record the exception. An existing policy requires loading
   the matching file in **Policy** first. The page verifies the original
   bytes locally. It contains a digest and omits the private reasons.
3. In **Policy**, check obsolete exceptions and retire the ones that no
   longer apply. New policies default to strict review. Download a copy,
   inspect the diff, save it as `lamps/lint.json` and run the sketch
   again. Only the rerun can release a held patch. Closing the page
   discards unsaved decisions. Use a fresh path for each HTML proof.

The [browser test](editions/review.py) checks Crema’s twelve findings,
then carries an intentional bar offset through an unrelated edit. Moving
the bar again reopens the warning.

To turn on strict review for this project, start with
`{"version":1,"strict":true,"exceptions":[]}` in `lamps/lint.json`.
The CLI can request strict checks even if the project omits them.
The previous `--guard-outlines` spelling remains an alias.

For a deliberate shape, copy the **rule, group and fingerprint** of one
finding into an exception. Record the visual purpose. For example, replace
the placeholder below with the reported 64-character fingerprint.

```json
{
  "version": 1,
  "strict": true,
  "exceptions": [
    {
      "rule": "edge_projection",
      "group": "IІ",
      "fingerprint": "<copy from lint.diagnostics>",
      "reason": "The index tab points right on both forms of I in the wayfinding set."
    }
  ]
}
```

Changing the measured detail or redrawing its group reopens review.
Changing a sample or kerning pair leaves the decision alone. The report
gives the zero-based exception index for each note and lists stale entries
in `lint.unused_exceptions`. Remove obsolete decisions and inspect the new
proof. Keep rationale in version control and review changes like artwork.
Avoid granting an exception just to make a check pass.

The file is optional, local to the project root and limited to 256 KiB.
Unknown fields, duplicate decisions, unsupported rules and blank reasons
are errors. This policy covers `sketch` only. Builds, `apply`, spacing
and separate detail reports keep their own contracts. The reasons stay
local unless you [include review decisions](#share-review-decisions).

The [Drowse trial](drowse/) shows what to do with a raised lower bar.
When the font has at least two measurable bars in ШЩЦ or шщц, compare
their signed heights in the proof. A spread greater than 2.5% of cap
height prompts a review. The heuristic needs a straight underside near
the baseline spanning at least 32% of the drawing’s ink width. A curved
or angled bar may be absent. Intentional offsets remain valid.

When the drawing is ready, add `--patch first.json` to the sketch command.
Review the candidate with `glyphry sheet lamps first.json --proof first.html`
and use `glyphry apply lamps first.json` to accept. `candidate_sha256` is
the expected font digest. For the next revision, include `--from before.svg`
as in the [sheet workflow](#several-letters-on-one-sheet). Inspect an
accepted project with `glyphry sketch lamps --proof current.png` or any
existing outline proposal with `glyphry sketch lamps --review edit.json
--proof pending.png`. Both accept the same samples and sizes.

## Set sidebearings

Try the first sheet in an empty project. After a clean sketch, give
the straight letters a target gap and inspect the apertures and round
forms. Write exact exceptions in units or keep an entire drawing
fixed using the full group name and `[null,null]`.

```sh
echo '{"L":[null,28],"ж":[null,null]}' > sides.json
glyphry bearings type draft.svg --target 120 --set sides.json --tabular 0123456789 --sheet fitted.svg --proof fit.png --samples words.json --patch first.json
```

The fitted sheet has new advance values and local translations. It keeps
shared definitions, comments and board positions. A fresh build checks
every contour against the expected translation. Inspect the comparison
before applying `first.json`. Use `fitted.svg` as the next master.
To leave crowded sides room before pair work, add `--min-gap 44`. This
reserves at least 22 units on each automatically fitted side, even when
only a single unit is missing. Use it without `--target` to leave wider
sides alone. An odd minimum rounds up on both sides. Inspect
`below_floor` for manual exceptions and protected drawings such as
figures and punctuation. After applying, verify the actual gaps with
`glyphry clearance type --all-pairs --min-gap 44`. Repeat the scan
after kerning. See `glyphry bearings --help` for rounding and opt-outs.

## Draw for a range of sizes

When one detail works in a title but disappears at reading size, try
[a pair of optical masters](drowse/#one-design-at-two-extremes).
Use `glyphry sizes text display family --samples words.json` to check
the interpolation and compare the cuts in `family/sizes.html`. Use
`glyphry weights` for [a weight axis](stave/) instead. Both commands
leave the input drawings alone and include a separate UFO fork.

## Set related pairs together

Use the same values file with `glyphry kern` on an approved project or
`--kern` on a proposed sheet. In this example the first rule gives TC,
TO, VC and VO the same adjustment. TQ gets an explicit value and VQ
keeps its previous setting. The second rule adjusts four Cyrillic pairs.

```json
{
  "version": 1,
  "classes": {"round": "COQ"},
  "rules": [["TV", {"class": "round"}, -30], ["ТГ", "ОС", -26]],
  "pairs": {"TQ": -20},
  "keep": ["VQ"]
}
```

Use `glyphry kern --help` for conflict handling. Check the concrete edits
with `glyphry clearance` before approval. Keep the recipe with the drawing
source. The handoff carries the accepted pairs. For examples see the
[Puffin groups](../arcade/puffin/src/fit.json) and [Sorrel exceptions](sorrel/fit.json).

Use `"version": 2` to carry the editable recipe in the handoff. Read it
back with `glyphry kern type --recipe > fit.json`. Change a rule in the
copy, then propose with `glyphry kern type fit.json`. A rule owns the
pairs it set. A removed member releases its rule value. Choices in
`pairs` stay hand-set even when their value equals the rule. A plain
pair edit to a tracked pair pins it, including an explicit removal or a
same-value decision. The same-value decision changes the project digest.

If a kit has concrete values only, use `keep` or `pairs` to protect
earlier decisions. Use `adopt` to give a rule ownership of an existing
pair at the same value after reviewing it. For example, `"adopt":["VC"]`
requires a rule that supplies the accepted VC adjustment. Reopening a
tracked kit requires a Glyphry build that understands version 2.

### Open tight pairs

One narrow pair can hide in an alphabet even when all your sample words
look good. After accepting the first fit, use the same minimum for the
scan, the proposal and the second scan. Here 32 is an example in font units.

```sh
glyphry clearance type --all-pairs --min-gap 32
glyphry optical type --all-pairs --open-tight --min-gap 32 --limit 512 --patch open.json
```

If the proposal produced a new patch, check it before applying.

```sh
glyphry clearance type open.json --all-pairs --min-gap 32
```

Inspect skipped and deferred pairs. Existing adjustments, intentional
joins and protected figures may need individual decisions. Check those
in real words with `--samples`. An empty proposal can leave concerns.

## Ask for optical spacing

For a less aggressive fit try `--method restrained`. It uses the optical
target as a minimum on the actual curves when tightening. This protects
the closest strokes near an open shoulder. [Three comparisons](editions/#give-close-strokes-more-room)
include the cases where this helps and the narrow pairs left to review.

Once the advances look right in straight and round controls, try words.
[The Drowse samples](drowse/spacing.json) include a protected price.
See `glyphry optical --help` for the measurements, limits and controls.

```sh
glyphry optical type --samples spacing.json --proof fit.png --patch fit.json
glyphry spacing type fit.json --samples spacing.json review.html
glyphry clearance type fit.json --samples spacing.json --proof gaps.svg
```

Read each OLD line above NEW. Enlarge a pair in the offline editor.
Try a different target, discard individual edits or keep the source
unchanged. Only run `apply` with the version you approve. An empty
result has no patch. `--all-pairs` also tries unseen combinations.
Inspect the JSON for skipped pairs and any truncated results.

If a full pass is too strong, try a [tuning file](cotyl/tuning.json).
Use `--all-pairs --samples spacing.json --tuning touch.json` to give
unseen pairs less weight. Choose percentages from 0 to 100 for sampled
and unseen pairs. Zero omits that group. The optional
`skip_unseen_lower_to_upper` leaves unsampled transitions like eB alone.
A spelling such as eBay in the sample still gets the sampled setting.
Existing pair values stay fixed. The threshold applies after scaling
and the new gap is checked against the contours again. Compare
`full_adjustment` and `adjustment` and see `selection` for the two
counts. Try this with optical or restrained fitting. The [Cotyl
comparison](cotyl/#spacing-on-unfamiliar-words) illustrates the tradeoff.

For a longer test after fitting, try a separate list of up to 1,024
unfamiliar words with `glyphry clearance type --samples test.json
--min-gap 44 --proof detail.svg`. A stricter minimum on a label wins.
Declared joins stay intentional. JSON includes all occurrences. Above
64 labels the SVG selects up to 12 different details and shows their
one-based label numbers. An optical proposal and the interactive editor
still use at most 64 design samples.

### Calibrate spacing from reviewed pairs

Open **Review pins** in the [spacing editor](spacing/#save-examples-for-optical-fitting)
and save the tuning file as fit.json. Or write a list of deliberate
choices like the one below. Include pairs that you
decided to leave at zero. Every listed pair remains protected. A pair
absent from the project counts as zero, so check spelling and include
any pending values with `--review`.

```json
{"version":2,"reviewed_pairs":["To","Ta","Te","Го","Гр","oo","on","nn"],"skip_unseen_lower_to_upper":true}
```

```sh
glyphry optical type --samples practice.json --review edits.json --all-pairs --tuning fit.json --proof try.png --patch try.json
```

The [SDK](../crates/glyphry/src/outline/spacing/optical/tuning.rs)
measures potential changes with the same target, minimum and threshold as
an ordinary optical pass. List 3 to 2,048 distinct pairs of same-script
letters. Separate opening from tightening and distinguish a lowercase
first letter from other letters. Each eligible pair counts once. A group
needs at least three measurable suggestions. Groups without enough
evidence stay unchanged. Inspect `tuning.groups` and `tuning.skipped`.

For each group the SDK tries 0 through 100 percent of each safe proposal,
rounds to whole units and discards changes below the threshold. It picks
the smallest percentage minimizing absolute error against the reviewed
values. The error in the report is this estimate on the examples.
Each actual proposal must pass the clearance checks again, which can
require a larger opening. Check the [two-design trial](sorrel/#transfer-spacing-across-scripts)
before applying a setting learned on one script to another.

## Combine marks on the baseline

A successful sketch tells you what Glyphry could shape. In
`samples.lines`, a label can be `supported` even when `direct` is
false. Check `glyphry inspect FONT --samples words.json` for differences
between spellings. For a precomposed letter missing from the character
map, try a dedicated sheet group using shared base and accent parts.
Check the exported font with both spellings in your target browser.
A fallback can look plausible even if every word is readable.

Use `glyphry attach --help` for a conditional proposal with zero-advance
marks. The [Crema extension](editions/languages/#check-genuine-mark-attachment)
places a circumflex and acute on x without a precomposed glyph.
The stack must fit the base advance and the line. Compare with the
OpenType features off and on, then reopen the approved source.

Start from the words that look wrong. Run
`glyphry attach type --samples words.json` on an outline project.
Each `pairs` entry identifies two drawings confirmed against the shaped
glyph IDs, the one-based labels where they appear, which merit review
and whether this pair already has a position. A mark following another
above the same letter gets its own entry. Precomposed single glyphs
never yield a suggestion. Check `incomplete` and `unchecked_marks`
separately. The inventory reveals characters from your text.

To add placements while keeping earlier decisions, use a group recipe.
Copy the `draft` object from the report and adjust the starting gap of
35 units. It suggests seats when unassigned pairs overlap vertically or
miss horizontally. A pair with a `blocked` reason needs a separate
decision. For example, review the complete spelling when an isolated pair
already composes, or choose a different placement when the suggested seat
would extend past the line. The remaining draft still needs to pass
`glyphry attach type positions.json`. This checks actual shapes, line
height, fit and supported stacks. Add the same `--review art.json` to
both commands to include pending drawings.

```json
{"extend":[
  {"on":"аеу","marks":"\u0301","gap":55},
  {"on":"nrs","marks":"\u0323","gap":60,"shift":-6}
]}
```

Each mark is placed on each host in its group. The SDK centres the ink
bounds, adds the optional horizontal shift, and keeps the requested
vertical gap above (combining class 230) or below (220). Positive
shifts move right. Keep gap within 1–1000 and shift within ±1000 font
units. Other kinds of placement need the complete explicit list. The
proposal uses the accepted anchor for each existing mark. It rejects
repeated decisions and lists combinations already mapped to precomposed
forms. Use a full list for changes to earlier positions. Inspect the
spelling and adjust by eye before applying.

### Compose an intermediate spelling

When a letter is already accented, adding a second mark can fail even
though the fully decomposed text works. A Vietnamese **ó** followed by
U+031B needs the same drawing as **ớ**. To request that substitution,
supply this recipe to `glyphry attach` after drawing the individual
letters, combining marks and final letters.

```json
{"compose":["ó\u031b","ă\u0323"]}
```

Use `glyphry attach type --samples words.json` to find candidates. Its
`mixed` report tries alternate canonical decompositions of each mapped
NFC letter with two or three marks in the supplied words, including
intermediate letters and alternate mark orders. It checks each spelling
in isolation, skipping NFC and NFD themselves. Compare the reported
forms and their original one-based labels. Check `mixed.draw` and supply
any missing components before trying `mixed.recipe`. The recipe
includes earlier substitutions. It covers only two-character candidates.
[Recheck whole words](sorrel/#handle-partly-composed-input) after export.

The complete list replaces any previous canonical pairs. Omit it to keep
the list or supply an empty array to clear it. The SDK only accepts a
Latin, Greek or Cyrillic letter plus a nonspacing mark that normalize
to one NFC letter. Each mark has zero advance. Each substitution must
reproduce the target when shaped. Compare the actual words with
`glyphry inspect` and with the feature disabled using `--feature ccmp=0`.
A combining mark can be positioned on another base, but each combination
must use one method. A static UFO keeps the substitutions.
For a family, use the same set in both masters. The exporter checks each
pair against its NFC drawing at every sampled location and in each static
font. Both UFOs carry the rules alongside any tabular alternates. Include
partially composed spellings in the family samples. The exporter checks
the actual shaped lines, so an absent direct mapping can pass if the
result has the required ink.

## Hand off an outline

[![Puffin Pocket with its independent star over j selected](handoff.png)](handoff.png)

Make an offline type tester that doubles as the editable project. Try it
with the toy shop or the tram. Give each command a new destination.

```sh
glyphry pack toy-shop/font Puffin.html
glyphry unpack Puffin.html Winter
glyphry sheet Winter --proof accepted.html
```

Open your own **Puffin.html** to try a name. Find the **j** under hand
edits and search for **#button**. Save the source JSON if you only need
the editable files. It also works with `unpack`. To skip the type tester
use `glyphry pack toy-shop/font --source Puffin.json`.

[The SDK](../crates/glyphry/src/outline/handoff.rs) compiles from the
accepted artwork even if an older TTF is sitting alongside it. It stores
the master and any page that cannot be generated exactly, including
independent hand edits and named icons. Project settings, spacing, page
coordinates and the original notice travel with it. Handwritten notes,
work in progress, sample text, games and existing exports stay behind.
Keep those separately. The README in the restored folder uses the actual
measurements at handoff time.

Use the same version of Glyphry and the pinned compiler at both ends.
Unpack checks all inputs and recompiles in a staging folder. Compare
`source_sha256` between pack and unpack to check the artwork and settings.
The same field on a proposal report from `apply` refers to the replacement
artwork. For the exported TTF, compare `sha256` on all three commands.
[Tests](../crates/glyphry/src/outline/handoff/tests.rs) reject missing
artwork, altered notices, mismatched TTFs and occupied paths.

Both representations contain original artwork and metadata. Keep
drafts private. Check provenance before opening HTML. Unpack reads the
embedded data without running the page. The hashes verify consistency
and cannot authenticate the sender. Limits are 16 MiB for the editable
JSON and 64 MiB for the whole page.

See [Miri’s winter lettering](../arcade/miri/) and
[The Last Ferry](../arcade/ferry/) for two changes after handoff.
[Browser checks](check_handoff.py) exercise the sample, downloads and
controls at desktop and phone sizes.

### Share review decisions

By default, single-master handoffs keep the existing `glyphry-outline/1` data format
and omit `lint.json`. To include that file with its reasons, inspect
each exception first. Keep the resulting file private.

```sh
glyphry pack Studio --with-lint Review.html
glyphry pack Studio --source --with-lint Review.json
glyphry unpack Review.html Received
```

Both outputs use `glyphry-outline/2`. The same information appears in
the editable JSON download. Check the separate `lint.sha256` field in
the reports. An older client that cannot read this format needs a new
version or an ordinary handoff. An invalid policy fails before delivery.

Unpack validates the policy but leaves it inactive as
`Received/lint.received.json`. Inspect that file before renaming it to
`lint.json`. If you have already reviewed and trust the policy, restore
it directly into the active filename in a new folder.

```sh
glyphry unpack Review.json Trusted --with-lint
glyphry sketch Trusted --strict --proof review.png
```

Both uses of `--with-lint` require a policy. Recheck the restored project
before accepting any exceptions. Stale decisions and new warnings are
still reported. The policy never changes the compiled font.

### Hand off a family

Keep both source projects in a single private file. For a weight axis use the first command. For optical sizes use the second.

```sh
glyphry pack Regular --weights Bold Family.html
glyphry pack Text --sizes Display Optical.html
glyphry unpack Family.html Received
```

Open your own handoff to try words, inspect independent drawings and switch between each static cut and the corresponding variable instance. **Save both masters** downloads a source JSON file. Typed lines stay out of the download. The source-only CLI form is `glyphry pack Regular --weights Bold --source Family.json`. To include centered digit alternates, add `--tnum` after the second path. To share review notes, add `--with-lint` with a validated policy in each project. Both policies are inactive on a default restore.

Try the spelling that will actually reach the app. The handoff checks
alternate spellings in isolation at seven variable settings and all four
static cuts. If all agree with a mapped letter or its declared mark chain,
the original input stays visible even when a combining mark has no direct
mapping. Check the whole word in the app as well.

Check for `glyphry-masters/1` in `glyphry describe`. Keep both tools on compatible compiler versions. [Unpack](../crates/glyphry/src/outline/handoff/family.rs) rebuilds the two projects and all five family fonts in a temporary folder. A failed verification leaves no destination. The original masters remain the editable source. Changes in the Designspace under `Received/Cuts/Sources` stay in that independent fork. Review each endpoint and use `glyphry masters` before rebuilding the family.

[Browser checks](check_family_kit.py) exercise both file types on Selvedge, Stave with tabular alternates and Drowse with an optical size axis. The corresponding [failure tests](../crates/glyphry/src/outline/handoff/tests.rs) cover an altered second master, incorrect intermediate digest, altered specimen data and opt-in decisions.

### Match an isolated accent

An SVG union can switch the order of two parts. In the first Vietnamese
Selvedge sheet the grave of ì sorted before the stem in Regular and
after it in Bold. Check `glyphry masters Regular Bold --proof Parts.html`.
The staged match names each original `second_contour` in `alignment`.
Only incompatible command lists are candidates. Each part needs a unique
partner with matching commands, winding and overlapping bounds. The
combined control bounds must be clear of every other contour. Staging
leaves the original sheet and both accepted drawings untouched. Check
the [negative cases](../crates/glyphry/src/outline/weights/align.rs)
for counters, reversed winding and distant components.

### Follow a crossing inside one letter

```sh
glyphry masters Regular Bold --proof Contact.html
```

The private proof opens a failing drawing at the reported percentage.
Move the slider to compare the same local area and choose Return to
reported position to get back. The JSON includes `percent` for an
intermediate problem and `svg` when its local coordinates are known.

In the [moving dot regression](../crates/glyphry-cli/tests/sketch.rs)
a dot travels past a diamond inside a single glyph. The original family
passed seven binary samples. In an exported control, HarfBuzz and Shapely
found overlap at 57 integer weights from 410 through 466. The first
new witness was at 12.5%, or weight 437.5. An [additional test](../crates/glyphry/src/outline/weights/motion.rs)
fits a contact entirely between two whole percentages.

In the proof choose **Weight** under **Read as** and enter 437.5.
Switch to **Optical size** to see the equivalent position at 19.5 pt.
These are two ways to read the same slider. Each exported family still
uses a single axis. To compare letters at one position, enter the value
and change drawings. An interpolation issue selects its own location.
[Return to reported position](stave/check.py) restores the exact close-up
after exploring either side of the crossing.

The check follows corresponding quadratic edges on **different contours**
of the staged masters. When the control boxes stay in the same order
on x or y at both ends of a linear interval, the curves stay separated
inside it. The check subdivides uncertain edges and inspects actual
intermediate drawings where separation remains unresolved. It can
resolve positions down to one of 16,384 steps from the default master
to the other end. A work limit reports uncertainty and holds the export.
This grid describes the unhinted interpolation. A self-intersection
within a single contour can still slip between whole-drawing checks.
The independent compiled checks and the pair clearance test below
cover different failures.

New exports and family packs stop on a failure. Unpacking a previously
saved kit still checks its font digests and can recover the original
masters for repair. Inspect `interpolation_warning` in the result and
Cuts/report.json before using recovered cuts.

### Look between the cuts

A narrow spot can hide between two good masters. Start with the variable
file and a minimum in font units. Omit the minimum to look for contact.

```sh
glyphry clearance Cuts/Variable.ttf --all-pairs --min-gap 36 --proof Axis.html
printf '%s\n' '["TO","OT","ST"]' > Watch.json
glyphry clearance Cuts/Variable.ttf --samples Watch.json --min-gap 36 --proof Watch.html
```

Start with possible contact and gaps more than a unit short. Filter
smaller shortfalls separately to check for rounding. Both remain in the
report. Drag the slider or click the gap chart. The detail shows the closest points on the shaped outlines. The broad scan
checks endpoints, default, quartiles and standard cuts. Pass a JSON
array of strings to track up to 16 distinct adjacent pairs at every
integer location, including ones that pass. Both modes isolate pairs,
skip spaces and use default features on single-axis quadratic fonts.
Check marks and longer contexts separately. Repeat with the same list
after editing either master. The [Stave replay](stave/#check-the-gap-between-named-weights)
shows a revision that just passed the broad scan and still missed twice.

### Edit a static master elsewhere

Use the source directory or a project reopened from a pack. With a new
destination, run the following commands. The second needs fontmake in a
separate environment. Supply your own labels as a JSON string array.

```sh
glyphry ufo type Editor
fontmake -u Editor/Regular.ufo -o ttf --keep-overlaps --output-path Editor/Control.ttf
glyphry compare Editor/Original.ttf Editor/Control.ttf
glyphry compare-text Editor/Original.ttf Editor/Control.ttf --samples labels.json
```

Keep the rights notice and Original.ttf with the editable UFO 3 master.
The compiler reopens a fresh build of the accepted source. A stale TTF in
the input directory has no effect. The [fork](../crates/glyphry/src/outline/weights/UFO.md)
keeps quadratic contours, advances, kerning, anchors and repeat alternates.
Characters that shared a page now have separate glyphs. Subsequent edits
in one project leave the other alone. Continue with the SVG project if
you want to keep editing shared constructions or the lint policy.

The ufo2ft setting in lib.plist keeps an intervening combining mark from
being skipped for kerning. Check text with real mark stacks, repeat runs
and multiple scripts after an editor change. Other compilers may interpret
the source differently. See the [independent build](sorrel/#enlarge-the-half).

## Extend a drawing

In a working copy of a master, append new characters to the original
group in order. [Pocket Parade](spring/) changes `data-chars="i"` to
`data-chars="iі"` and redraws a shared part in one proposal.
For a loose page use `glyphry propose shop --share i і > shared.patch`.
Review before applying. Existing drawings cannot be merged this way.

```sh
glyphry propose shop --sheet next.svg --from before.svg > edit.patch
glyphry sheet shop edit.patch --samples names.json --proof compare.html
```

Compare `previous_samples.supported` and `samples.supported`. Lines are
numbered from one. A name can have no direct mapping for its accents and
still work. For each gap, the report gives the affected UTF-8 byte range
and missing codes. Verified mark chains can support both NFC and NFD
even with no direct mapping for the composed character. A sequence
of mapped characters with no verified placement can shape but still
produce `unverified_marks`. Only the offline proof contains the supplied names.
See [the Ukrainian train game](../arcade/karpaty/) for a complete replay.

## Arrange a master for an editor

A generator can put every glyph at its local origin. The font builds, but
opening that SVG in an editor piles the letters on top of one another.
Save a copy with each drawing in its own cell.

```sh
glyphry board shop letters.svg --sheet grid.svg --columns 8
```

The default is ten columns. Use 1 to 32. The layout reserves the full page,
raw ink and any cutouts with a common baseline per row. One CSS pixel equals
eight font units. Only the root viewport and the outer group translations
change. Existing paths, shared references, comments and internal transforms
stay intact. For custom board guides, remove the guide layer in a separate
copy or keep the original arrangement.

For an accepted design, save an exact reference as well.

```sh
glyphry redraw shop --sheet before.svg
glyphry board shop --sheet next.svg
# Edit artwork inside its group in next.svg, then save as Plain SVG.
glyphry sketch shop next.svg --from before.svg --strict --proof check.png --patch edit.json
```

Review the changes before applying them. Translating the outer group
repositions a drawing on the sheet. Translating the path changes the glyph.
Both commands list accepted edits to master drawings under
`independent` and pages absent from that master under `outside_sheet`.
The HTML board highlights affected panels. A raw master can still show
the old zero instead of the one you approved. Keep the project or use
`pack` to send the whole design. A full editor save may rewrite
unrelated paths or add unsupported attributes. Test an untouched save first.
The [Shoal editor trial](shoal/#move-a-path-in-inkscape) does both passes.

## Fit player names

To draw mixed-case names, choose the page edges when you start the
project. Try the [Puffin Pocket](../arcade/puffin/) settings.

```sh
glyphry init shop "Toy Shop" --outline --empty --page -120 870 --cap-height 685 --space 247
glyphry board shop letters.svg --cutout white --proof guides.html
```

A flat capital begins at y=15 and ends at y=700. A descender can go
170 units further down. The board resolves shared SVG parts and paints
the layers without compiling a font. Filter by part or by page overflow
and save that selection as an SVG for review. Arrows mark each crossed edge. Inspect the drawing or read the
panel’s `excess` in font units, measured before cutouts. Move the
artwork inside the group for a left overhang, or check the advance
for a right overhang. Moving the panel on the sheet has no effect.
Final checks measure the remaining silhouette after subtraction. After applying a sheet, `glyphry board shop` checks
the accepted master. Use `glyphry sheet shop --proof names.html` to try
the actual font, including independent redraws, kerning and accents.

The sheet report includes `forms`, a map from verified spellings with
combining marks to the matching mapped letter. For example, the
[Mothlight Fair](../arcade/fair/) ticket accepts a decomposed ệ when the
font shapes it like ệ. A second font with ệ but no ẹ can fall back on
that spelling. Test your actual font and renderer. This check covers
one mapped letter per cluster in Latin, Cyrillic and Greek.

For a first pass over an outline project, check every adjusted pair.
Then search for narrow gaps among other possible neighbors. Check real
names separately to catch overhangs and intended joins.

```sh
glyphry clearance shop --kerned --min-gap 26
glyphry clearance shop --all-pairs --min-gap 26 --proof closest.svg
glyphry clearance shop --samples names.json --proof words.svg
```

Add a proposal file immediately after the project path to check both
versions. `--all-pairs` includes repeated letters, digits and symbols.
It excludes spaces and pairs of letters from different scripts. The
`coverage` summary counts all supported combinations and those cleared
by horizontal ink bounds alone. The detailed lines include all adjusted
pairs, even removals, and every other pair requiring a contour check.
The SVG prioritizes up to twelve details. See `glyphry clearance --help`
for limits and [the toy shop results](../arcade/puffin/#check-the-name-tags)
for an example.

## Reproduce a TTF

Use the FontTools version listed by `glyphry doctor`. TTF builds of
outline projects always use the FontTools layout writer, including
when uharfbuzz is installed for web exports. The [game replay](../.github/workflows/glyphry.yml)
builds Snail Mail both ways and compares the complete pages.

Older builds with optional web tools could pack equivalent kerning
data differently. If an older TTF digest changes, keep the original,
compare all mapped drawings with `glyphry compare` and run
[`compare-text`](../LABELS.md#compare-two-exports) on the actual labels.
Review both results before updating a pinned digest.

## Bring a drawing

**Starting from finished artwork?** Use an empty project so even A and
zero take their widths from your pages. From the repository root try

```sh
glyphry init trial "First Snow" --outline --empty
glyphry propose trial --add 0 arcade/cafe/digits/0.svg --add 1 arcade/cafe/digits/1.svg --tabular 01 > numbers.patch
glyphry preview trial numbers.patch "0101" numbers.svg
glyphry apply trial numbers.patch
```

The empty canvas accepts `prepare` immediately. Start with `propose`
and `preview` to try a first font. Once a page is mapped, revisions
protect its advance. To draw a letter yourself, follow these steps.

1. Copy a page in `flare/art/` and open the copy in your editor. The starter
   uses 1,000 units per em. A y value of 0 sits at the top of capitals and
   700 is the baseline. The page extends from −50 to 750. Keep the ink
   inside the page. To make a wider letter, set the page width and the
   third number of the viewBox together.
2. Save one opaque, closed compound path in **Plain SVG**, or keep
   your brush strokes and shapes in a separate drawing. To merge overlaps
   and knock white highlights out of the ink, try
   `glyphry prepare flare ready sketch.svg --unite --cutout white`.
   Inspect `ready/sketch.svg` and use that copy in your proposal.
   [Compare two versions of a bubbly title](splash/).
3. Keep new drawings outside `art/` through review. Use one
   [`--add GROUP FILE`](#add-new-characters) per new page. The patch
   reserves a filename, registers the mapping and extends the required
   coverage on approval. Keep the originals in place until then.
4. For a revision, save the alternate outside `art/`, keeping the existing
   page width. Use the proposal workflow above. Recreate the proposal if
   any mapped drawing or settings file changed, even just its whitespace.
   Keep backups and use one writer at a time. Each file is replaced by
   rename. Two separate files can get out of sync if interrupted. Rebuild
   from the saved artwork after an interruption.

[Foamline's manifest](foamline/fonts/outline.json) shows where to set the
ascent, cap height, space and kerning. By default the descent is ascent minus
1,000 or the bottom edge of the page in font coordinates, whichever sits
lower. Set `"descent": -180` to reserve a specific depth below the baseline.
Use a positive `ascent` with room for marks above the capitals. The compiler
rejects ink outside those bounds and keeps Windows clipping metrics large
enough for all control points. A fixed CSS line height can still clip a
deep letter. Test `line-height: normal` or `1.2` at the intended size.
A pair `"TI": -10` brings those letters ten units closer. Keep tabular
figures out of kerning pairs. To share artwork across characters, use one
key like `"OО"` for that drawing. Both characters get individual mappings.
Use the full key in a proposal. To let them diverge, [detach one member](#give-one-character-its-own-page).

### Set space widths

Keep the number and unit together in a recipe with a no-break space
(U+00A0) or a narrow no-break space (U+202F). The application controls
line breaking. A matching blank in the font gives the separator its
designed width. Edit these fields of a copy of `outline.json` before building.

```json
{
  "space": 254,
  "spaces": {"\u00a0": 254, "\u202f": 140, "\u2007": 560}
}
```

The ordinary space is always present. The optional map adds other Unicode
space separators with integer widths from 1 through 4,000. This example
sets the figure space (U+2007) as wide as a fixed digit. These blanks
take no SVG pages and cannot take kerning pairs. They count toward coverage
and preserve positions in a label. A clearance scan skips the blanks.
Use the same characters in both masters when varying the widths.

**Scope.** One static Regular TTF. Each page has whole pixel dimensions and
a matching viewBox starting at x=0 and the project's `page.top`. Use one
solid path, optionally with `fill-rule="evenodd"`. Lines, quadratic and
cubic curves and elliptical arcs work. Close every contour with Z, including
holes. Keep to 32 contours, 2,048 path segments and 256 KiB per drawing.
Touching contours, crossings and details too small to preserve through
rounding can fail. The SDK checks the shape before and after conversion
to quadratic curves, then verifies the exported points and metrics.
Review delicate curves and spacing by eye at the intended size. The pixel
Studio edits grid projects and families.

## Add new characters

The [café timer](../arcade/cafe/) adds ten equal-width figures and a
narrower colon. Try a smaller batch from inside this directory, starting
with a copy of the original sign.

```sh
cp -R toovo/project sign
digits=../arcade/cafe/digits
glyphry propose sign --add 1 "$digits/1.svg" --add 7 "$digits/7.svg" --add : "$digits/colon.svg" --tabular 17 > time.patch
glyphry preview sign time.patch "17:11" preview.svg
glyphry spacing sign time.patch fit.html
glyphry preview sign time.patch --fonts game
```

To accept, run `glyphry apply sign time.patch`. The proposal extends
`required` and optionally `tabular` in `project.json`. A new tabular
character must have the same advance as all the others. You can inspect
its neighbors in the editor. For closer spacing, redraw the ink inside
its fixed page. The CLI rejects kerning on either side of that character.

New groups can share a page. [Island hopping](naxos/islands/) adds Latin P
and Greek Ρ together, then gives rho a separate drawing on the next visit.
Combine additions with ordinary redraws, `--detach` and a final `--kern`
file. Order the groups however you like. A patch cannot replace a mapped
letter via `--add` or overwrite a newly occupied filename.

A label with new characters has no original rendering. **Base** in the
editor and **Current + new drawings** in the clearance proof show the
existing artwork and spacing with the new letters at their natural widths.
For these comparisons, `baseline_additions` names the new characters and
`font_sha256` identifies this expanded comparison font. A guarded score
reports shifts relative to those origins. Verify the old labels separately
with `compare-text` against the approved TTF.

## Name an icon

Use readable names for private-use drawings. Try it with the first eleven
[Nightline](../arcade/nightline/) originals. From the repository root, run

```sh
glyphry init tram "Nightline" --outline --empty
glyphry propose tram --icons arcade/nightline/art/first/icons.json > first.patch
glyphry icons tram first.patch --proof route.html > route.json
glyphry apply tram first.patch
glyphry redraw tram @cable-car cabin.svg
```

The [list](../arcade/nightline/art/first/icons.json) assigns one stable name,
code and label per drawing. Each entry needs a matching `NAME.svg` beside the
list. Use the same page geometry as for letters. Strokes, groups, cutouts
and overlapping shapes remain editable in the accepted file. The compiler
combines them when it builds a font. The optional `tabular` flag keeps item
slots the same width.

Try a [second list](../arcade/nightline/art/current/icons.json) that changes
the cabin and adds a ferry. The cabin entry includes the original drawing’s
SHA-256 in `before`. This stops an old list from replacing a newer drawing.
Get the accepted hashes with `glyphry icons tram`. Check the artwork before
updating a hash.

```sh
glyphry propose tram --icons arcade/nightline/art/current/icons.json > next.patch
glyphry icons tram next.patch --proof compare.html > candidate.json
```

Open **compare.html**. Switch between **Original** and **Proposed** to
judge the cabin at five sizes. The JSON contains a map from name to actual
character. A web game can use `data.map["cable-car"]` with this font and a
separate accessible label. See [the running example](../arcade/nightline/).
To accept the edit, run `glyphry apply tram next.patch`.

For a single drawing you can edit `cabin.svg` and propose it with
`glyphry propose tram @cable-car cabin.svg`. This starts a fresh edit of
the current revision. To adopt older flat icons without changing the font,
follow the [Seed Library handoff](../arcade/seed/night/). See
`glyphry icons --help` for the list format and limits.

## Revise more than one page

To change only the advance of a mapped drawing, use `glyphry redraw`
with one member of the group. In a copy of its SVG, set the `width` and
the width in `viewBox` to the new advance while keeping the path at its
original origin. Name the whole group in the proposal.

```sh
glyphry redraw lamps A current.svg
glyphry propose lamps --advance AА wider.svg > advance.json
glyphry sheet lamps advance.json --samples names.json --proof width.html
```

The sheet proof compares old and new advances and lets you try the names
in context. Existing pairs stay accepted unless you include a `--kern`
file. Tabular figures and attached marks keep their widths. Apply the
proposal after checking the line breaks at the intended size.

Repeat the group and filename for each page. Each group may appear once.
All edits use the same snapshot. The SDK stages the font, drawings and
originals before installation and attempts to roll back changes on an
error. [Follow the Paper Fizz illustrator](fizz/) through a two-page
revision that changes three letters on a lemonade cart.

[![Paper Fizz lemonade cart](fizz/small.png)](fizz/)

## Give one character its own page

A source key such as `"OО0"` shares one drawing among Latin O, Cyrillic
О and zero. To change only zero, copy the page with `redraw`. It reports
the actual group, the path in the project and the page measurements.
Keep the width and save the new artwork outside the project.

```sh
glyphry redraw spin/project 0 my-zero.svg
# Edit my-zero.svg, then make a proposal.
glyphry propose spin/project --detach 0 my-zero.svg > score.json
glyphry spacing spin/project score.json --samples spin/labels.json review.html
glyphry preview spin/project score.json --fonts trial
```

A detached drawing gets its own file on approval. Use ordinary
`propose` for its next revision, as in [Midnight Sprint](../arcade/spin/score/).
You can repeat `--detach CHAR FILE` for other characters. Leave at least
one member on each shared original. A whole-group redraw and a change
to one of its members conflict.

[Naxos](naxos/) shows how to add pair adjustments to the same proposal
with `--kern VALUES.json` or in the browser. Reopen the patch, check the
actual font in your project, then use `apply` on a working copy.
The destination for a new drawing is checked again at install time.
Use one writer and keep your own project history for undo after approval.

## Foamline

[![The lighthouse postcard with wave zeros](foamline/postcard.png)](foamline/shore.svg)

A tiny wave cuts into the top of the [original zero](foamline/fonts/art/zero.svg).
It repeats nine times in the [revised design](foamline/wave.svg). The headline
uses five kerning pairs. Removing them adds 54 units without changing a single
glyph advance. The [independent check](foamline/CHECKS.md) measures the title,
the figures and every ordered pair.

```sh
glyphry propose outlines/foamline/fonts 0 outlines/foamline/wave.svg > wave.json
glyphry preview outlines/foamline/fonts wave.json "TIDE / ПРИЛИВ 01–09" tide.svg
```

## Orbit Ticket

[![The trading card shop with split letters and diamond zeros](orbit/shop.png)](orbit/saturn.svg)

[Prepare all 22 grouped page originals](orbit/editor/) or try just two
revisions. Only the original И and ◆ use live strokes. The two new pages
need no external editor.

The first revision splits Latin **O** and Cyrillic **О**. The second puts
a diamond inside the number **0**. The [shop checks](orbit/CHECKS.md)
verify the three designs and measure eleven prices at four sizes.

```sh
glyphry propose outlines/orbit/fonts 'OО' outlines/orbit/split.svg > split.json
glyphry preview outlines/orbit/fonts split.json "ORBIT / ОРБИТА ◆ 1050.80" ticket.svg
```

## Recreate the illustrations

From the repository root with the locked Python environment active, run
`cargo build --locked --bin glyphry` and
`python3 outlines/replay.py --proofs cards`. It works on temporary copies,
compares every edit with its preview and independent references and writes
five SVGs in a new directory. Open `cards/postcard.svg` and `cards/shop.svg`.
For the README renders use Inkscape 1.4 and DejaVu Sans and Sans Mono.

```sh
inkscape cards/postcard.svg --export-width=960 --export-filename=cards/postcard.png
inkscape cards/shop.svg --export-width=960 --export-filename=cards/shop.png
```

These illustrated studies came from two independent agent trials. They
test export and revision. Human preference and distribution rights remain
open. Keep the original drafts private until attribution and permissions
are confirmed.
