# Puffin Pocket

A wind-up dragon, a puffin courier and a rabbit dressmaker are waiting
at the counter. Match the name on the ribbon with a toy. Pack five gifts
and play again to meet the second set of customers. All names are fictional.

[![Three plush toys on the counter of a moonlit harbour shop](proof/shop.png)](proof/phone.png)

## Play offline

[Install Glyphry](../../README.md#develop-glyphry) and keep its Python
environment active. From the repository root, choose a new directory.

```sh
bash arcade/puffin/replay.sh toy-shop
```

Open **toy-shop/index.html** locally. Use a pointer, or Tab and
Enter or Space. Toggle **EN** or **РУ** to change the instructions.
Names use both alphabets in either language. For a closer look, open
**toy-shop/letterbox.html** and try **Ёжка Жужжай**. The game and type
tester each contain the font, notice and artwork. Keep these private
drafts with [their notice](RIGHTS.txt).

## Where the star came from

[The drawing program](src/puffin.py) lays out 135 panels for 157 visible
characters. The caps rise 685 units above y=700. Tall marks reach y=−116
and descenders reach y=861. The first board at the default size flagged
21 drawings. Open **board.html** in the output to try the adjusted page
and look for the parts named **button** and **j-button**.

1. The [replay](replay.sh) sets page edges at −120 and 870, selects
   600-unit score figures and fits [302 pairs](src/adjust.py).
2. A [hand edit](src/j-hand.svg) replaces the dot on **j** with a star.
3. A shared panel revision turns the buttons on **i**, **Ё**, **ё**
   and seven punctuation marks into soft diamonds. In **review.html**
   compare both fonts and select **j**. Its accepted SVG stays byte-identical.
4. The last pass adjusts two pairs and redraws both guillemets.
   **four.svg** zooms in on the result. No advance changes.

The editable project is **toy-shop/font**. Keep the whole directory,
or run `glyphry pack toy-shop/font Puffin.html` for a
[one-file handoff](../../outlines/#hand-off-an-outline).
The master on its own still has a round dot over **j**. To start another
revision, copy the master, edit the second copy and inspect the proposal.

```sh
glyphry redraw toy-shop/font --sheet before.svg
cp before.svg winter.svg
# Edit winter.svg and keep before.svg unchanged.
glyphry propose toy-shop/font --sheet winter.svg --from before.svg > winter.patch
glyphry sheet toy-shop/font winter.patch --proof winter.html
glyphry clearance toy-shop/font winter.patch --all-pairs --min-gap 26 --proof pairs.svg
```

## Check the name tags

The first 60 [labels](src/samples.json) exercise 24 of the 302 adjusted
pairs. All 302 pass the 26-unit check. A scan of 17,785 compatible ordered
pairs finds four more gaps to inspect, all outside that table.

| Pair | Before | After | Change |
|---|---:|---:|---|
| »« | 22.00 | 32.00 | Move the outer halves of the quotation marks inward |
| тт | 24.00 | 29.00 | Open the pair by five units, as in Отто |
| fT | 24.46 | 29.43 | Open the pair by five units |
| 4« | 25.74 | 30.64 | Move the quote while the digit stays fixed |

[The verifier](src/verify.py) compares the accepted bytes with the
preview and rebuild, checks all four fixes and keeps the digits aligned.
The threshold is a design choice for this lettering. Optical balance
still needs a viewer. Spacing checks exclude mixed-script letter pairs.

With Python, Playwright and Chromium, exercise ten orders, input warnings,
actual font selection and layouts from 320 to 1,440 pixels wide.

```sh
python3 -B arcade/puffin/proof.py toy-shop
python3 -B arcade/puffin/cabinet.py toy-shop
```

To change just the illustrations or rules, edit the [art](src/art/),
[toys](src/toy.html) or [shop](src/pocket.html). Repack both HTML files
with `python3 -B arcade/puffin/src/assemble.py toy-shop`.
