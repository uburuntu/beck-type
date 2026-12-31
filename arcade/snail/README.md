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
