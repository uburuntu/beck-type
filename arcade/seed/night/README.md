# Seed Library · The night order

[![Mallow’s moonlit order for a key, lantern and Star cap](night.png)](night.png)

Finish the five [daytime orders](../) to see the moon rise over the
greenhouse. Choose the three objects on Mallow’s slip with a click, a tap
or the number keys **1–9** in reading order. Choose an object again to put
it back. **Pack order** sends the parcel. **Play again** brings back the sun.

[Phone view](phone.png) · [Crescent key](key.svg) · [Star cap](mushroom.svg)

## Build a private copy

With Glyphry on PATH and the font build environment active, run this at
the repository root with a fresh output directory.

```sh
python3 -B arcade/seed/night/build.py moonrise
```

Open `moonrise/Seed-Library.html` offline. Its nine inventory pictures
come from **Mallow Cache**. The [game](game.html) asks for `key`, `lantern`
and `mushroom` by name. It gets their characters and labels from the
accepted `glyphry icons pocket` report in `moonrise/icons.json`. The game
chooses the colors and shortcut order.

Open `moonrise/Mallow-Cache.html` for a side-by-side look at the old and
new key and all nine icons at 16–96 px. On a phone, scroll the table to the
right for Star cap. Keep the [draft notice](../RIGHTS.txt) with the font.
Ownership and permission for distribution have not been established.

## Follow the handoff

The [build](build.py) runs the first edition in `moonrise/first` and works
on a copy of its `pocket` project. It stages two sheets, each beside the
SVGs named in that sheet. Both use white paint to cut holes in the ink.
The build runs `glyphry propose pocket --icons day/list.json`, then repeats
the process with `night/list.json` after accepting the first proposal.

1. **Day** · [Eight names](day.json) go with seven [original pages](../sketches/)
   and the [approved lantern](../redraw/lantern.svg). In `moonrise/day.html`,
   all eight changes are source changes. The editable shapes and transforms
   replace the flattened drawings. The preview and applied TTF still match
   the first edition byte for byte.
2. **Night** · [Two entries](list.json) replace the sparkle by the key
   with a crescent at U+E120 and add Star cap at U+E128. The key’s `before`
   value is the SHA-256 of the previously accepted **layered** key SVG.
   A different accepted page stops this edit. Check the actual drawing
   and its `source_sha256` with `glyphry icons pocket` before revising the
   sheet. The new mushroom has no earlier drawing.

See `moonrise/night.html` for the second proposal and `moonrise/comparison.json`
for what changed in the font. Seven icons and the space stayed the same.
All nine pictures advance 840 units. Both proposals have already been
applied to the copy.

## Try another drawing

To change the mushroom in both offline pages, edit [mushroom.svg](mushroom.svg)
in a working copy and rerun the build in a fresh output directory. Keep
the 840 × 800 page, the `0 -50 840 800` viewBox and the baseline at y=700.

To work directly on the accepted project, reopen a drawing by name.

```sh
cd moonrise
glyphry redraw pocket @key next-key.svg
# Edit next-key.svg and save, keeping the leftmost ink in place.
glyphry propose pocket @key next-key.svg > next.patch
glyphry icons pocket next.patch --proof next.html
```

Review `next.html` before using `glyphry apply pocket next.patch`. The
exported game and size proof embed a snapshot of the font. Applying a
patch updates the project and its TTF. To see this edit in the game, copy
`next-key.svg` to [key.svg](key.svg) in the working copy and run the build
again with a fresh output directory.

## Replay the supplied example

Run this from the repository root with Playwright and Chromium available.

```sh
python3 -B arcade/seed/night/verify.py moonrise
```

This check expects the supplied artwork. It compares the TTF digest
with an independent build made using `prepare`, `--add` and `--tabular`.
Offline Chromium reports the actual face used for each button, checks
15 viewport sizes, plays all six orders and restarts. Screenshots include
`night.png`, `phone.png`, `landscape.png` and `specimen.png`.
