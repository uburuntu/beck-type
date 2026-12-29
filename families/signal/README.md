# Beck Signal 0.100

[Draw a chart](https://type.rmbk.me/signal/) · [Setup](USAGE.txt) · [Drawings](marks.py) · [Pinned sources](../../vendor/plexmono/source.json)

Type a short token and enable the corresponding OpenType stylistic set. The source text remains selectable, searchable and copyable. Set the feature on a whole token and use normal tracking.

| Feature | Input | Meaning | Live comparison |
|---|---|---|---|
| `ss07` | `[#######---]` | Seven of ten cells filled. The hashes must precede the hyphens. | [Progress](https://type.rmbk.me/signal/proofs/ss07.html) |
| `ss08` | `[1254376589]` | Ten samples in order. Zero is low and nine is high. A dot marks the final sample. | [Sparkline](https://type.rmbk.me/signal/proofs/ss08.html) |
| `ss09` | `(+)` `(-)` `(!)` | Check, cross and attention marks | [Status](https://type.rmbk.me/signal/proofs/ss09.html) |

All three are off by default. A style change, a forced break or fallback to another font can split a token into separate shaping runs. The font cannot tell an ID from a series. Scope the features to intentional data displays. Include units, labels and a text explanation of any conclusion.

## How the drawing works

Signal adds 119 unencoded glyphs to each pinned IBM Plex Mono weight. The bracketed series first selects a height for each digit. A second pass replaces each of the first nine points with the segment from its own height to the next. Ten heights give 100 possible segments. Round ends meet at cell centers. The tenth digit stays a dot. A new series never requires a new font.

The [feature package](marks.py) describes the drawing and matching rules. The [shared OpenType builder](../../toolkit/opentype.py) installs them without replacing upstream feature tables. The [static family pipeline](../../toolkit/static.py) builds, verifies and packages Regular and Bold. [The example profile](example.json) chooses styles. Enable the sets independently in the app or with CSS.

```css
.signal {
  font-family: "Beck Signal", monospace;
  font-feature-settings: "ss07" 1, "ss08" 1, "ss09" 1;
  letter-spacing: normal;
  white-space: pre;
}
```

## Reproduce the release checks

```sh
./beck build --family signal
./beck check --family signal
./beck proof --family signal
./beck site --family signal
./beck diff dist/BeckSignal-Regular.ttf dist/BeckSignal-Regular.ttf --feature ss08 --text '[1254376589]' --out dist/signal-review
uv run --locked python -m unittest tests.test_marks -v
python3 tests/signal_raster.py
python3 tests/signal_browser.py
```

The compiler compares both weights in TrueType and decoded WOFF2 across all eight set combinations. [Unit tests](../../tests/test_marks.py) cover every ten-cell fill pattern and every digit-to-digit slope. The [Chromium raster test](../../tests/signal_raster.py) checks that an uninterrupted path connects the first and last samples across sizes, zoom and pixel densities. The [specimen test](../../tests/signal_browser.py) checks drawing, keyboard changes, raw characters, independent settings, clipboard and actual downloads.

When changing the grammar, edit the examples in [catalog.json](catalog.json), the independent recognition checks, controls and the setup notes together. Check the new outline overlay before changing expected counts. Rebuild the family ZIP and both specimens. Keep evidence of editor support separate from browser results.
