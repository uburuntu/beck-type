# First drawing

The only existing tile is a space. Paint the eight-column blank tile.json
with # for ink and . for air. Use sixteen rows, each 1–64 cells wide.
Counting from 1, row 12 (array index 11) is the last row above the
baseline. Row 13 (index 12) starts the four rows below it. Reserve
the first three rows for accents. The pen advances the tile width plus one.

From inside this folder, after drawing a letter A, run

```sh
glyphry propose . A tile.json > A.patch
glyphry apply . A.patch
glyphry build .
```

Use the returned filename with `glyphry proof MyFamily.ttf 'A A' sample.svg`.
Open the SVG at 100% for 16, 32 and 64 px views. Red blocks signal missing
glyphs. Use a new filename for each proof. To add more letters, edit tile.json
and repeat with other keys, or edit art.json directly and build. Use a single
character string instead of rows to link a tile to another character.
For a composed alphabet add characters to required in project.json.
For fixed-width figures, use `"tabular": "0123456789"` in project.json.
Keep the same row width when redrawing an existing tile. A patch preserves the current advance
and refuses a conflicting target or changes to linked neighbors.

This draft makes no rights claims. Before sharing, verify ownership and
license. For an OFL project, supply the correct OFL.txt, update copyright,
set draft to false and replace notice_sha256 with the SHA-256 of OFL.txt.
Keep this folder with version history. Avoid simultaneous writers.

For a visual brush run `glyphry studio . draw.html` and open draw.html
locally. Download a patch, place it in the project and use
`glyphry apply . U+0041.patch` for A. Use the actual downloaded filename
for other characters. For several drawings, use **Review edits** to
compare all changes and decide which linked tiles should follow.
Download the set and use `glyphry apply . group.patch` once.
Regenerate the snapshot after applying.

Use **Save draft** to stop mid-drawing. Keep the private JSON file with
this HTML page. Reopen the page and choose **Resume** to restore your
edits, sample text and Undo history. Use a reviewed patch for apply.

## Change a set together

Put just the new or revised entries in changes.json, in the format of
art.json. For example, if A and B exist, `{"А":"A","В":"B"}` links
Cyrillic А and В to those drawings. To change a shared donor include
its dependent letters in the same map, keeping their links if desired.

```sh
glyphry propose . changes.json > set.patch
glyphry preview . set.patch 'АВ' sample-set.svg
glyphry apply . set.patch
```

The preview does not modify your project. One stale tile blocks the
entire set. Use a fresh output path for each proof.

For a second pass before applying, run `glyphry studio . group.patch
review.html`. Open the page, refine the artwork and download
`reviewed.patch`. Use the reviewed file for both preview and apply.
Keep the original proposal as a record.
