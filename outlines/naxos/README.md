# Evening star · Naxos

[<img src="after.svg" width="420" alt="A sailing boat off Naxos. The Greek name has a four-point star inside omicron. The Latin O keeps its oval.">](after.svg)

The accepted [luggage sticker](project/) uses the [same oval](project/art/olive.svg)
for Latin **O** (U+004F) and Greek **Ο** (U+039F). A returning illustrator
echoed the glints on the water in [Greek omicron](star.svg). Widening the
bowl gave the star room but left too little space beside sigma.

[Continue to the island map](islands/) to add eleven letters and try all eight names in context.

## Review two options

From the repository root with [Glyphry installed](../../README.md#develop-glyphry),
try both proposals on a fresh copy. The first tries only the drawing.
The second includes the [two absolute pair values](fit.json).

```sh
set -e
cd outlines/naxos
mkdir review
cd review
cp -R ../project sticker
glyphry propose sticker --detach Ο ../star.svg > drawing.json
glyphry clearance sticker drawing.json --samples ../labels.json --proof drawing.svg
glyphry propose sticker --detach Ο ../star.svg --kern ../fit.json > patch.json
glyphry clearance sticker patch.json --samples ../labels.json --proof fit.svg
glyphry preview sticker patch.json --fonts preview
```

Open both proofs. The [labels](labels.json) ask for 36 units between
separated letters and preserve the intentional joins **NA** and **ΝΑ**.
Check the concern count even when the command succeeds.

| Pair | Original gap | Drawing alone | Fitted gap | Kerning change |
| --- | ---: | ---: | ---: | ---: |
| ΞΟ | 48.17 | 37.47 | 49.52 | −29 to −16 |
| ΟΣ | 46.36 | 33.43 | 48.42 | −36 to −20 |

The gaps measure the shortest distance between compiled outlines in
font units, with 1,000 per em. The wider opening on both sides brings
the gaps close to those of the other letters. Omicron still advances
703 units. The Greek line gains 29 units and now matches the Latin
line at 3,244. The Latin shapes and positions stay fixed.

To accept the drawing and fit together, run `glyphry apply sticker patch.json`.
Only Greek omicron gets a new page, `sticker/art/u039F.svg`. To keep the
old sticker, leave both proposals unapplied.

## Fit the star by eye

[![A close-up of the star in Greek omicron in the pair editor](editor.png)](phone.png)

In the review folder above, run
`glyphry spacing sticker drawing.json --samples ../labels.json pairs.html`.
Open the page, select ΟΣ and set it to −20. Set ΞΟ to −16. Press **B**
outside a text field to see the original letter and its earlier spacing.
Save the patch. It carries the exact SVG and two pair adjustments.

[Replay the browser edit](editor.py) from the repository root with
`python3 outlines/naxos/editor.py evening` after running the build below.
The test downloads a drawing alone, then both edits with the drawing.
The patch survives a second 320 px review byte for byte and makes the
same TTF as the command-line proposal.

## Rebuild the illustration

From the repository root, choose a new output directory.

```sh
python3 outlines/naxos/replay.py evening
```

Open `evening/proof-sheet.html` offline. Compare the 156 × 150 px stamps
and the live Greek lettering. The sheet embeds both fonts. The standalone
`before.svg` and `after.svg` use [positioned paths](../../LABELS.md#set-a-label-in-your-own-illustration)
in the [illustration](art.svg.in) and need no installed fonts.

The [replay](replay.py) previews the complete patch and applies it to
a copy. It compares the rebuilt font byte for byte with the preview and
checks its digest against the illustrator’s original multi-step edit.
Keep `evening/before/` and `evening/after/` to revisit either project.
Add `--browser` with Python Playwright and Chromium installed to check
the live widths and save desktop and mobile captures. Use `--binary`
to select a local Glyphry executable.

Two agents made the sticker and its revision in separate trials. Keep
the fonts and proofs private until [rights](project/RIGHTS.txt) are confirmed.
