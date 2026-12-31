# Recut a character

Keep the source font and its OFL notice together. Check the attribution
and reserved font names before distributing any derivative.

From this directory, build the renamed baseline. Try a single mapped
character such as zero. Use a fresh output path for each review.

```sh
glyphry build .
glyphry redraw . 0 zero.svg
```

Save a copy as `edited.svg`. Keep the page, advance, left bearing and
all four control bounds. Use one solid compound path. For locked guides
in Inkscape, run `glyphry redraw . 0 guides.svg --inkscape` and save a
Plain SVG copy after editing. The baseline is marked in the source.

```sh
glyphry propose . 0 edited.svg > change.json
glyphry preview . change.json 'O00 01' check.svg
glyphry preview . change.json --fonts trial
```

Review the proof and test the font from trial. If the result fits, run
`glyphry apply . change.json`. Each accepted SVG stays in additions.json.
Run redraw again with a new filename to recover the exact submitted
SVG. The optional Inkscape master shows the compiled quadratic curves
and fresh guides instead. Keep your layered artwork separately. A new proposal is required after any source change.
