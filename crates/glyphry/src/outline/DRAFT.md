# Start drawing

In this directory, build your first TTF and try changing the inside of the zero.

```sh
glyphry build .
glyphry propose . 0 diamond.svg > zero.json
glyphry preview . zero.json "A 00" proof.svg
```

Open `proof.svg`. Keep the original by doing nothing, or run `glyphry apply . zero.json` to install the drawing and font you just reviewed.

## Draw a letter

Copy an SVG from `art/` to start. Use one solid compound path with closed contours, no transforms or strokes. Keep the page fixed. Inkscape users can convert strokes to paths, union overlapping shapes, combine the contours and save a Plain SVG copy. Check the holes at a small size.

To keep groups and live transforms in your illustration file, try `glyphry prepare . ready alternate.svg`. Review the outline in `ready/` and use it in your proposal. For overlapping objects, circles or brush strokes, append `--unite`. Use one opaque ink. Add `--cutout white` if white objects should erase earlier ink. Keep the layered original. For separate straight-segment strokes, `--inkscape` uses Inkscape on PATH. A normal build uses only the accepted pages.

Every 1000 units make one em. The baseline is at y=700. The left and right margins belong to the drawing, and the page width sets its advance. Match the viewBox to the page. For a new letter, save the drawing outside `art/` and try `glyphry propose . --add B bowl.svg > new.patch`. For a redraw, save the proposed SVG **outside** `art/` and use propose with the exact mapping key. Group characters only if they should always share a drawing.

A key such as `"AА"` shares a drawing between Latin A and Cyrillic А. Repeat the group and file to change several pages together, for example `glyphry propose . AА alternate.svg 0 diamond.svg > both.json` when your project uses that shared key. Preview and apply the entire file once.

Reserve room for accents in `ascent` in `outline.json`. The descent defaults to the lower of the page bottom and one em below the ascent. Set a negative `descent` for a specific depth. Check text in the final layout, especially a box that clips overflow.

Set `required` in `project.json` to the characters the finished face needs. Put equal-width characters such as score digits in `tabular`. Optional `"kern": {"AA": -15}` in `outline.json` tightens a pair of letters by 15 units. Keep score digits out of those pairs.

To fit pairs visually, run `glyphry spacing . pairs.html`. Open the page, choose two adjacent letters and compare the result at game sizes. Review edits and save a patch. To keep working on an unapplied patch use `glyphry spacing . pairs.patch more.html`. See `glyphry spacing --help` to supply labels and protect digit positions.

A drawing can touch its neighbor even if both advances stay fixed. Run `glyphry clearance . edit.json --samples labels.json --proof detail.svg` before applying an SVG or kerning edit. Use `glyphry clearance --help` for intentional joins and minimum gaps. The proof includes your labels.

To try a proposed edit in your own app before applying, run `glyphry preview . pairs.patch --fonts candidate`. Keep the notice with the font.

This is a private draft. Verify the rights to every source before distribution.

## Add new drawings together

Use one `--add GROUP FILE` per page. For example, draw two new figures and a colon with the figures on equal-width pages. Save these files beside the project.

```sh
glyphry propose . --add 1 ../one.svg --add 2 ../two.svg --add : ../colon.svg --tabular 12 > timer.json
glyphry preview . timer.json "12:21" timer.svg
glyphry spacing . timer.json timer.html
```

Open the proof and inspect the locked pairs. The Base view includes new characters at their natural widths and keeps the earlier drawings and spacing. Use `glyphry apply . timer.json` to add the pages, mappings and required characters. The tabular list grows by `12`. Both advances must match any earlier tabular figures. Use `glyphry redraw . 1 alternate.svg` to start a second pass.

## Give a shared character its own page

Use `glyphry redraw . 0 work.svg` to copy the exact drawing of zero and see its group. If it shares a page with other characters, try `glyphry propose . --detach 0 work.svg > zero.json` after editing the copy. Keep the page width. Use `glyphry spacing . zero.json --samples labels.json fit.html` to review and refit the letters together. Saving the patch keeps your proposed drawing. After applying a split, propose the next redraw without `--detach`.

## Keep game icons editable by name

For private-use drawings try `glyphry icons --help`. Save each layered
SVG next to its icon list, propose the list with `--icons` and review it
in an offline specimen. After applying, use `glyphry icons .` for the
character map and `glyphry redraw . @key copy.svg` to reopen a named drawing.
Keep this folder, including its manifest, artwork and notice.

## Keep shared details on an editable sheet

Try `glyphry sheet --help` for a complete SVG example. Use
`glyphry propose . --sheet letters.svg > letters.patch` and review
`glyphry sheet . letters.patch --proof letters.html`. After applying,
use `glyphry redraw . --sheet before.svg` to recover the layered original.
Edit a separate copy and pass `--from before.svg` with the new sheet.
