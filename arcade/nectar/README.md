# Nectar · Нектар

[![A bee follows a gold thread among poppies, cornflowers and daisies](flight.jpg)](night.png)

Fly to every flower once, then return to the hive. Skip the clover. From
**First Dew** on, visit numbered flowers in order. Plain flowers can go
between them. [Honey Moon on a phone](phone.png) · [Star Dew at night](night.png)

[Install Glyphry](../../README.md#develop-glyphry) and run this from the
repository root. Open the new HTML file in a browser. All 15 puzzles,
illustrations, controls and lettering work offline. Keep this draft
private pending [rights review](../../outlines/leaflet/fonts/RIGHTS.txt).

```sh
python3 arcade/nectar/build.py Nectar.html
```

- Tap a dotted ring, drag from the bee or use the arrow keys. A flight
  can go up, down, left or right.
- Tap the gold trail to wind back. **Z** undoes one step. **R** resets.
- Press **H** to find a way home. If you are trapped, the ring points
  back to the last stop with a solution. Tap the ring or press Enter.
- The red nameplate opens the puzzle book. Jump to **Moth Light** to
  start the three night flights. Switch languages mid-flight with
  **РУ** or **EN**. **?** opens the rules.

The browser remembers the language, current meadow and solved maps when
local storage is available. Each flight starts fresh. A reordered book
keeps credit for the same map. Editing its layout starts a new puzzle.

## Draw a new meadow

Copy [meadows.json](src/meadows.json) to `garden.json`. Each entry
holds two names in uppercase English and Russian and a square map.
Try a book with this single entry.

```json
[
  ["POPPY HILL", "МАКОВЫЙ ХОЛМ", "S... ..#. .... ...H"]
]
```

Use four to six cells per side. Mark one start with `S`, one hive with
`H`, clover with `#` and flowers with dots. Number special flowers
consecutively from 1 to at most 9. A map must be unique in its book.
[The solver](src/puzzles.py) finds every legal route at build time so
hints can follow the player's choices. An impossible map stops the build.

```sh
python3 -B arcade/nectar/tests/game.py --book garden.json
python3 -B arcade/nectar/build.py Garden.html --book garden.json
```

Try new [labels](src/labels.json) or repaint the [flowers](src/plates.py).
The build keeps the spelling you enter. For Ё and Й typed as a base and
combining mark, it checks that Leaflet draws the same glyphs in the same
positions as the precomposed letters. Check longer names on a phone.
The original poppy, bud, bee and leaves are [editable vectors](src/packet.svg)
from the [Leaflet seed packet](../../outlines/leaflet/).

## Check a new cut in play

A game creator tried the packet letters in the small numbered flowers
and enlarged the opening of the [4](cut/four.svg). A second agent added
the night flights and opened [6](cut/6.svg), [8](cut/8.svg) and [9](cut/9.svg).
Look at the glowing rings on **Star Dew**. Each of those three figures
has more space inside it. Their outer curves and 580-unit widths stayed
the same. Use an unused folder for each replay.

```sh
python3 -B arcade/nectar/replay.py nectar-study
python3 arcade/nectar/build.py seed-packet.html --font nectar-study/Original/Leaflet.ttf
cmp Nectar.html nectar-study/Nectar.html
```

Open the two games at the same size and switch to meadow 15.
The original, accepted project and two editable reviews are in
`nectar-study/Original`, `Leaflet` and `checks/{day,night}`.
Try a new revision from a copy of the accepted project.
Pass `--font` a Leaflet cut with the same private notice.

The replay checks both sets of contours and all 304 label samples at
each step. It rejects a wider page, an unsupported É and stale proposals.
The quick build combines all four changes in one review. Its complete
HTML must match the two accepted revisions byte for byte.

For the full playthrough, use a Python interpreter with Playwright and
Chromium. You can pass a separate interpreter path after `--browser`.

```sh
python3 -B arcade/nectar/tests/game.py --original
python3 -B arcade/nectar/replay.py full-study --browser
python3 -B arcade/nectar/tests/flight.py full-study/Nectar.html flight.jpg
```

[Browser checks](tests/browser.py) compare the selected font and nameplate
pixels for both spellings in the first two meadows. They also exercise taps,
drags, hints, focus, keyboard play, saved progress and all 15 flights. They
use offline Chromium on Linux, emulated phones and the page contents
in memory. Storage tests serve the game at a simulated origin.
Direct file navigation and physical phones remain untested.
