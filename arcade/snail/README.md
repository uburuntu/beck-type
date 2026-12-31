# Snail Mail · Почта улитки

[![Snail courier waiting for a player to complete the golden path](en.png)](ru-phone.png)

Turn the meadow tiles to connect the little courier to the mailbox. The golden trail shows how far the letter can go.

- Tap or click a tile to turn it clockwise. On a keyboard, Tab to the board, move with the arrow keys and press Space or Enter.
- **Hint** marks the next tile on a shortest route from the current board. **Undo** reverses a turn. **Reset** restores this level.
- Open **Level** to choose any of the six routes. The globe switches between English and Russian without disturbing the puzzle.

The page runs offline and keeps progress in memory until you reload. Its original illustrations, script, styles and Knotbit font are embedded in the file. Motion follows your browser’s reduced motion preference.

## Build and check

[Install Glyphry](../../README.md#develop-glyphry) and run this from the repository root.

```sh
python3 arcade/snail/build.py snail-mail.html
```

Open the new HTML file in a browser. The builder compiles [Knotbit](../../outlines/knotbit/) in a temporary directory. To test a local revision, supply `--font new-Knotbit.ttf` and choose a new page name. Keep the original draft private pending rights and attribution.

With Python Playwright and Chromium installed, run `python3 arcade/snail/test.py snail-mail.html --proofs proofs`. The test plays all six routes, checks touch, keyboard and mouse controls, tries six viewport sizes in each language and asks Chromium which font drew the visible labels. It also checks every two-digit move count. [See the Russian phone view](ru-phone.png).

The route maps are at the top of [source/game.js](source/game.js). Each row contains four tiles. Uppercase N, E, S or W marks the courier’s open edge. A lowercase direction marks the mailbox. The remaining characters draw the initial bends and straight segments.

## Try a change before accepting it

[![The original slash and the floating leaf in two game headers and three phone layouts](counters.png)](leaf.svg)

A fresh agent tried two ways of drawing a garden motif in the zero. A
curved trail looked like a six at small sizes. The [floating leaf](leaf.svg)
kept the same outside shape and the same 614-unit advance as the original.
At 12.6 px the leaf reads as a dot. Keep the slash if the diagonal matters
at that size.

Try this drawing on a copy of the project. Pick fresh output names.

```sh
cp -R outlines/knotbit/fonts puzzle
glyphry build puzzle
glyphry propose puzzle 0 arcade/snail/leaf.svg > leaf.patch
glyphry preview puzzle leaf.patch --fonts pending
python3 arcade/snail/build.py leaf.html --font pending/Knotbit.ttf
glyphry compare puzzle/Knotbit.ttf pending/Knotbit.ttf
glyphry compare-text puzzle/Knotbit.ttf pending/Knotbit.ttf 'ХОДЫ 08'
```

Open `leaf.html` and turn a few tiles. If you want to keep the change, run
`glyphry apply puzzle leaf.patch`. Compare its `sha256` with the preview.
Continue working in `puzzle` so the next edit starts from the leaf.
You can discard the preview directory at any time. Keep its notice with
the draft if you retain the font.

The [replay](replay.py) checks all 338 label layouts, confirms that the
other 116 characters survived and compares the two game files before and
after approval. To reproduce the visual comparison from a clean checkout
with Playwright and Chromium, run

```sh
cargo build --locked --bin glyphry
python3 arcade/snail/build.py original.html --binary ./target/debug/glyphry
python3 arcade/snail/replay.py --html revised.html
python3 arcade/snail/test.py original.html --candidate revised.html
python3 arcade/snail/counters.py original.html revised.html comparison
```

Read `comparison.png` or open `comparison.html` for the live view. Each
row uses two full copies of the game at the named viewport. The browser
test compares every reading from 00 through 99 in both languages at six
viewport sizes.
