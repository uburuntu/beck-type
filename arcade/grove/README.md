# Pip Grove · Rīta tirgus / Ryto turgus

![A Latvian and Lithuanian fruit stall with the cherries selected.](stall.png)

With Glyphry installed and the project environment active, build the
game in a fresh file. The optional folder keeps the editable project,
proposals, both fonts and SVG proofs.

```sh
python3 arcade/grove/build.py market.html --keep market-source
```

Open market.html offline. Fill the basket in order, starting at the gold marker. Use the left and right
arrows and Enter, or [tap the crates](phone.png). A wrong pick leaves the
basket alone. Press R to restart or Enter after a full basket to get a new
order.

Switch between **1 px** and **2 px** mid-round. Watch Āboli, Ērika and Ūla.
Their bars grow upward. Narrow ī keeps its thin bar, į keeps the dot, and
the comma in ģimenes sits above the g. The growers' names Ģirts and Živilė
are stored as decomposed text in the game.

## Revise one set of marks

[The recipe](marks.json) starts from the 168-tile Pip Orchard.
The first proposal adds 32 letters. Each position specifies a left
column and an exclusive bottom edge. A rectangle removes the old dot
from i for ī. The mark on Ą must connect to its right stroke, while
the comma on Ģ must stay separate.

The second proposal updates [two shared bars](heavier.json).
Seven drawings change. The other 193 stay put, including the local
three-column bar on ī. The build also tries applying the first proposal
after changing the foot of i. The entire proposal must fail, then a
fresh pass must carry the new foot to both ī and į.

[Make a new recipe](../#share-accents-across-letters) from your own text.

## Offline proof

[render.py](render.py) fills [stall.html](stall.html) with both TTFs and the
proposed font notice. With the two exports, Playwright and Chromium, run

```sh
python3 arcade/grove/browser.py market-source/fine.ttf market-source/heavy.ttf
```

Use `--save` to refresh both screenshots. The check plays with keys and taps,
verifies custom font selection and equal NFC/NFD pixels at 16 and 32 px,
and measures the seven heavier bars. It also stacks Ģ over Ā. With 16 px
type and a 16 px line the marks touch. The small labels use 20 px lines.

A Codex agent drew the fruit and crates for this private trial. Names and
orders are synthetic. The labels still need native-reader review. Confirm
[Pip Orchard](../pip/) attribution and license terms before distribution.
