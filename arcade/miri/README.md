# Miri! Moonlight Run

[![Miri leaps over the first stump on a moonlit hillside](proof/jump-en.png)](proof/jump-en.png)

[Title screen](proof/miri-en.png) · [Russian phone layout](proof/dawn-ru.png) · [Compare the lettering](proof/poster.png)

Ride home with Miri the hedgehog. Tap or press Space to hop. Hold for a
higher jump. Collect snowflakes in runs of three for a multiplier and
keep an eye on the three hearts. Choose **EN** or **RU** on the title
screen. The game works offline and keeps your best score locally when
storage is available.

## The illustrator receives one file

[Install Glyphry](../../README.md#develop-glyphry). Starting with the
[toy shop](../puffin/), prepare a private handoff for the illustrator.

```sh
bash arcade/puffin/replay.sh toy-shop
glyphry pack toy-shop/font Puffin.html
```

Only **Puffin.html** has to cross the desk. This replay unpacks the font,
draws the snowflake, reviews it and makes a second handoff. The game
uses the rebuild from that second file.

```sh
bash arcade/miri/winter.sh Puffin.html slope
python3 -B arcade/miri/src/build.py slope/returned/PuffinPocket.ttf slope/RIGHTS.txt ride
```

Open **ride/index.html** to play. **slope/Miri.html** switches between
the two posters and lets you try a score. **slope/Miri.svg** contains
the shaped lettering as paths. To continue drawing, reopen the editable
version with `glyphry unpack slope/Winter.html Snowdrift`.
These are private design drafts. Keep [the notice](RIGHTS.txt) with
the work until its owners have confirmed rights.

## Why the sheet needed company

[![Summer dots and snowflakes with Miri and the six-digit score](proof/poster.png)](proof/poster.png)

In a handoff trial, a new illustrator rebuilt just the layered SVG on
a matching page. The two title lines and a six-digit score kept their
widths. All direct advances matched. The little star over **j** had
reverted to a dot, and the kerning table was gone.

| Text | Accepted width | Sheet alone |
|---|---:|---:|
| AV | 1,267 | 1,386 |
| То | 1,113 | 1,205 |
| 080214 | 3,600 | 3,600 |

The [replay](winter.sh) checks this failure on the current toy shop.
The full handoff rebuilds 134 pages from the master and carries the
independent j separately. The [winter drawing](type/snow.py) changes
the 15 uses of the part named **button**, leaving **j-button** alone.
[Checks](type/verify.py) account for ten redraws, 148 protected
characters and 431 text placements including all 304 adjusted pairs
and every pair of digits.

With Playwright and Chromium installed, check the font on the poster
and play through the course with keyboard and emulated touch controls.

```sh
python3 -B arcade/miri/poster.py slope
python3 -B arcade/miri/verify.py ride/index.html ride/proof
```
