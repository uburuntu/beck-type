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

1. Copy a page in `flare/art/` and open the copy in your editor. The starter
   uses 1,000 units per em. A y value of 0 sits at the top of capitals and
   700 is the baseline. The page extends from −50 to 750. Keep the ink
   inside the page. To make a wider letter, set the page width and the
   third number of the viewBox together.
2. Save one opaque, closed compound path in **Plain SVG**. Convert live strokes
   to paths before ungrouping transformed artwork. Union overlapping ink,
   subtract cutouts and apply transforms to the points. Check the silhouette.
   A white object over a dark one does not make a hole in a font.
3. Put a new letter in `art/` with a simple filename like `wave-A.svg`. Add
   its mapping in `outline.json` and build again. Keep filenames distinct
   even on a case-insensitive filesystem. List the characters you need in
   `project.json` under `required` and any fixed-width digits in `tabular`.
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
Use the full key in a proposal. To let them diverge, give each a separate
file and entry in the manifest and rebuild.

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

## Revise more than one page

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
