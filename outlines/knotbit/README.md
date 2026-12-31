# Knotbit

[![Two running puzzle pieces under the Knotbit title and the words ЕЩЁ ХОД! ONE MORE MOVE!](knotbit.png)](repertoire.png)

Look at **O**. The upper left and lower right corners turn in a long
curve. The other corners turn quickly. Those alternating turns show up
again in the stems and in the openings of the slashed zero.

A fresh agent designed this face from the SVG starter for a puzzle game.
Another used it in [Snail Mail](../../arcade/snail/). The [117 characters](repertoire.png)
cover uppercase English and Russian including **Ё** and **Й**, ten tabular
digits, punctuation, game symbols and a space. Use precomposed capitals.
This draft has no lowercase or separate combining marks.

[![Gameplay labels in both languages and several sizes](mixed.png)](fonts/)

## Try it

[Install Glyphry](../../README.md#develop-glyphry) and run these commands
from the repository root. Choose unused names for the outputs.

```sh
cp -R outlines/knotbit/fonts puzzle
glyphry build puzzle
glyphry proof puzzle/Knotbit.ttf 'СЧЁТ 012:38  ★★☆  LEVEL 04' level.svg
python3 arcade/snail/build.py play.html --font puzzle/Knotbit.ttf
```

Open `play.html` offline. Switch the language and watch the counter
as you turn the tiles. Every digit advances 614 units.

The [editable project](fonts/) has 105 SVG pages. [outline.json](fonts/outline.json)
contains the shared mappings and 275 pair adjustments. Keep the originals
when trying a change. For an independent copy of the starting point, run
`node outlines/knotbit/fonts/recipe.cjs fresh`. Later hand edits to the
SVGs are independent of that recipe.

To [adjust spacing in a heading](../spacing/), run
`glyphry spacing puzzle pairs.html`. A spacing change leaves the
individual drawings and widths intact.

To make a new set of posters with your revised TTF, run
`node outlines/knotbit/specimen.cjs puzzle/Knotbit.ttf plates`.
It uses [Glyphry on PATH](../../LABELS.md#set-a-label-in-your-own-illustration)
to place each outline at its shaped position. Open any SVG in
`plates/` without installing the font. To make a PNG, try
`inkscape plates/knotbit.svg -o knotbit.png`.

## What the trial caught

The lower edges of **Д**, **Щ** and **_** could disappear in a clipped panel.
The first compiler used a 940-unit ascent and only 60 units of descent.
Ink reached 154 units below the baseline. With normal line height in
Chromium the string **ЁЙДЩ_** lost 4–6% of its ink across six sizes.
The compiler now reserves room to the bottom of the page by default.
The approved project sets a descent of −180 explicitly.

The [browser check](clipping_test.py) confirms the selected font and
compares screenshots before and after hiding overflow. Both normal
line height and 1.2 passed on Linux Chromium at 92, 32 and 16 px on
desktop and 44, 24 and 16 px in phone emulation. Restoring the old metrics
on a temporary copy reproduces clipping. Forcing a line height of 1 can
still crop the final face.

The [rebuild check](replay.py) compares every ordered pair against
HarfBuzz and the artist's intended adjustments. Removing the pair list
leaves all direct drawings, widths and left bearings intact. Yet **СТАРТ**
grows by 151 font units. [Compare shaped text](../../LABELS.md#compare-two-exports)
to find this kind of change.

```sh
cargo build --locked --bin glyphry
python3 outlines/knotbit/replay.py --font checked.ttf
python3 outlines/knotbit/clipping_test.py checked.ttf
```

The second check needs Python Playwright and Chromium. Keep this private
draft and the [rights record](fonts/RIGHTS.txt) together. Distribution
and attribution remain unconfirmed.
