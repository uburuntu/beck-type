# Seed Library

[Stay for the night shift](night/) to add a mushroom, recut the key and
open a sixth order. [Beacon Bay](../beacon/) takes the nine objects to Godot.

[![Mallow reads by the greenhouse window, with three inventory icons ready to pack](ready-to-pack.png)](ready-to-pack.png)

Mallow has five orders for the community greenhouse. Choose the three objects
on the list and tap **Pack order**. Tap a selected object again to return it.
The number keys **1–8** also select items in reading order.

The game and proof each fit in one offline HTML file. Each inventory picture
is a glyph in **Mallow Cache**. The buttons and order slips color that same
monochrome font with CSS. The sign and captions use local system type.

- [Desktop](ready-to-pack.png) · [Phone](phone.png) · [Size proof](specimen.png)
- [Edit the artwork](sketches/) · [See the lantern change](redraw/lantern.svg)

## Make a private copy

With Glyphry on PATH and its build environment active, run at the repository root

```sh
python3 -B arcade/seed/build.py my-library
```

Choose a new output directory. Open `my-library/Seed-Library.html` or
`my-library/Mallow-Cache.html` offline. The generated private project is
`my-library/pocket/`. Keep its `RIGHTS.txt` with the font. Confirm ownership
and permission before sharing the draft.

Run the optional checks in a Python environment with Playwright and
Chromium installed.

```sh
python3 -B arcade/seed/verify.py my-library
```

This runs the game offline, tests wrong guesses, touch, mouse, keys, all
five orders and replay, and saves screenshots at four viewport sizes.
Chromium reports the actual face used for each slot.
The checks also compare rendered icons against their editable SVG sources
and compare the two embedded fonts at 16, 24, 64 and 96 px.

## Draw a change

Each [SVG page](sketches/) measures 840 × 800 with a viewBox of
`0 -50 840 800`. Keep all eight advances at 840 units and the baseline at
y=700. Draw in black and paint the holes in white. A later black stroke can
put a highlight inside a hole, as on the [seed packet](sketches/packet.svg).
The can uses a stroked ellipse, a tilted spout and two rounded rectangles.
The bee uses overlapping wings and stripes with round stroke caps.

| Code | Page | Code | Page |
| --- | --- | --- | --- |
| U+E120 | [Brass key](sketches/key.svg) | U+E124 | [Lantern](sketches/lantern.svg) |
| U+E121 | [Sprout](sketches/sprout.svg) | U+E125 | [Bumblebee](sketches/bee.svg) |
| U+E122 | [Seeds](sketches/packet.svg) | U+E126 | [Ribbon](sketches/ribbon.svg) |
| U+E123 | [Water can](sketches/can.svg) | U+E127 | [Sun dew](sketches/flask.svg) |

Try the lantern first. The original has a dark star floating inside the frame.
At small sizes the narrow gap nearly disappears. The [second drawing](redraw/lantern.svg)
cuts a larger white star directly through the metal. Keep the outer rays
in place to preserve the side bearings. Edit that second SVG and rerun
`build.py` with a fresh directory. The script checks for one changed drawing
and unchanged metrics. To edit any other icon in both versions, change its
original page in `sketches/`.

[Read the build](build.py) to follow both proposals. It uses an empty
outline project, prepares overlapping artwork in document order with
`--unite --cutout white`, adds each private-use character, and fixes the
eight advances with `--tabular`. Both proposed fonts must equal the
corresponding applied font byte for byte. The second proposal also leaves
the current font in place until application.


## What the small sizes reveal

[![Both lantern revisions and all eight icons from 96 down to 16 pixels](specimen.png)](specimen.png)

In the Linux Chromium run, the font differed from the eight original pages
by 0.23–0.55% of their ink at 500 px per em, including edge smoothing.
Only the lantern changed at each of the four smaller test sizes.
The seeds and the little sparkles lose detail at 16 px. Each choice
keeps an accessible label. These are private-use characters. Pair them
with the Mallow Cache font and keep the [draft notice](RIGHTS.txt).
