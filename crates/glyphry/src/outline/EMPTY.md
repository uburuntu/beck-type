# Draw the first letters

This outline project starts with a space. Choose the width of each letter on its first page. Use 1,000 units per em, capital tops at y={cap} and a baseline at y=700. Your page runs from y={top} to {bottom}. Keep these edges when adding drawings.

Try this page for a chunky L. Save it beside the project as `ell.svg`.

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="530" height="{height}" viewBox="0 {top} 530 {height}">
  <path d="M40 {cap}H210V{bar}H490V700H40Z"/>
</svg>
```

From inside the project run

```sh
glyphry propose . --add L ../ell.svg > first.patch
glyphry preview . first.patch "LL" letters.svg
glyphry preview . first.patch --fonts ../trial
```

Open the proof and try the candidate font. To keep it run `glyphry apply . first.patch`. This installs the drawing, updates both manifests and builds the TTF. A build needs at least one accepted drawing.

- Repeat `--add GROUP FILE` in the same proposal to add multiple pages. A group like `OО` shares one page across scripts. To fit neighbors, use `glyphry spacing . first.patch review.html`.
- For a score, use `--tabular 0123456789` when adding all ten digits. Give them equal page widths. The spacing editor lets you inspect locked pairs.
- For a drawing built from overlapping shapes and strokes, use `glyphry prepare . ready ../ell.svg --unite`. Add `--cutout white` to erase earlier ink under white shapes. Check `ready/ell.svg` and propose that copy. Keep the layered original beside your project for future edits.
- For a second pass, copy the accepted page with `glyphry redraw . L work.svg`, edit it and use `glyphry propose . L work.svg > second.patch`. Keep its page width. Leave the accepted page in place until you apply.
- Keep the notice with the font. Confirm distribution rights before sharing any draft.

## Keep game icons editable by name

For private-use drawings try `glyphry icons --help`. Save each layered
SVG next to its icon list, propose the list with `--icons` and review it
in an offline specimen. After applying, use `glyphry icons .` for the
character map and `glyphry redraw . @key copy.svg` to reopen a named drawing.
Keep this folder, including its manifest, artwork and notice.

## Keep shared details on an editable sheet

Try `glyphry sheet --help` for a complete SVG example. For a PNG with
the alphabet and real words, put a JSON list of strings in words.json.
Run `glyphry sketch . letters.svg --samples words.json --refresh desk.png`
after each edit. Check `complete`, `issues` and sample coverage. Add
`--patch first.json` when you want a proposal. See `glyphry sketch --help`
for cutouts, decoration comparisons and revisions.

Check a
work in progress with `glyphry board . letters.svg --proof board.html`
before building. To reserve more room for accents and descenders in
a new project, start with `--outline --empty --page -200 950`. Use
`glyphry propose . --sheet letters.svg > letters.patch` and review
`glyphry sheet . letters.patch --proof letters.html`. After applying,
use `glyphry redraw . --sheet before.svg` to recover the layered original.
Edit a separate copy and pass `--from before.svg` with the new sheet.
