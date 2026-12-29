# Beck Wayline 0.300

[Try the font](https://type.rmbk.me/wayline/) · [Source pins](../../vendor/plexmono/source.json) · [Fixtures](catalog.json) · [Compare ss06](https://type.rmbk.me/wayline/proofs/ss06.html) · [Setup](USAGE.txt)

Wayline draws arrows in plain text. Try a direction, line style and length in the specimen, then copy the arrow to get the original characters. Each character retains its cursor position. Install the TTF files and enable **Stylistic Set 6** on lines where arrows are useful.

[Compare labeled nodes](https://type.rmbk.me/wayline/proofs/ss10.html) · Turn on `ss10` for frames, independently of arrows. Try `[Plan]-->[Build]-->[Ship]`. Use one to twelve ASCII letters or digits. Spaces count toward the limit and may occur inside the label. The bracket cells become rounded ends. Each interior character carries its own top and bottom rail. The source characters, advances and selection boundaries stay in place.

`[A][B]` gives two frames. `[ A]`, `[[A]]`, `[A!]` and `[Build` stay plain. Each complete token is matched locally, so array indexes and Markdown links can also acquire frames. Enable the set only in diagram text. A boundary inside the label can interrupt shaping.

Automatic hinting can shift individual rails by one pixel at small sizes in some applications. The [browser checks](../../tests/node_raster.py) use `geometricPrecision` for consistent alignment in Chromium.

```css
.route {
  font-family: "Beck Wayline", monospace;
  font-feature-settings: "ss06" 1, "ss10" 1;
  letter-spacing: normal;
  text-rendering: geometricPrecision;
  white-space: pre;
}
```

## Which sequences form arrows?

Repeat one character **two through eight times**. Add `<` at the left, `>` at the right or both. All 63 combinations work in Regular and Bold, including the [Narrow fit](../wayline-narrow/README.md).

| Shaft | Left | Right | Both |
| --- | --- | --- | --- |
| Solid | `<---` | `-->` | `<-------->` |
| Dashed | `<....` | `..>` | `<......>` |
| Double | `<======` | `==>` | `<====>` |

A whole run of `< > - . = !` must spell one arrow. `A-->B` works. `->`, `<!--`, `--------->`, `--><--`, `-..->`, `-->!` and `-->.` stay literal. Leave a space before a trailing period. A closing HTML comment marker after whitespace can form an arrow. The font sees glyphs and has no knowledge of HTML or Markdown syntax.

A hard line break or font change can split a run. With `--` on one line and `>` on the next, both parts remain plain. Splitting `---->` after two hyphens leaves a valid `-->` in the second run. Keep each arrow in a single style and disable the feature when exact operator spelling matters.

## Construction

The pinned source is IBM Plex Mono 2.3 from Google Fonts. Each weight retains the original character coverage, 600-unit advances, hints and features. Eleven unencoded, unhinted components provide the arrows. The [original drawings](arrows.py) still form `-->`, `---->` and `<-->` exactly as before.

On a 1,000-unit em the shaft sits on the mathematical axis at 305 units. Its thickness is 72 in Regular and 120 in Bold. Each side extends 20 units into the neighboring cell. Chamfered tips reduce dark spots where the rasterizer paints both shapes along a seam. The [additional drawings](extended.py) place each dash gap inside a cell, away from the seam. Double arrows use two lighter rails with an open channel through the shoulder of each head.

One class-based chained contextual lookup selects single-cell substitutions in GSUB. The compiler tests complete tokens with a right head first. It then checks left-only forms from longest to shortest. Guards reject a match with an adjacent operator on either side. The named stylistic set serves the default, Latin and Cyrillic scripts while leaving existing feature references in place.

The two standalone manifests declare `wayline.connections` on `ss06`. [Pairwise version 2](../pairwise/) keeps `wayline.arrows` on the same tag with only its original three tokens and guards. To check a candidate base for the entire standalone grammar, use the standalone contract explicitly.

```python
from families.wayline import CONNECTIONS
from toolkit.compatibility import inspect_font

report = inspect_font("vendor/plexmono/IBMPlexMono-Regular.ttf", CONNECTIONS)
print(report["features"]["wayline.connections"]["status"])
```

## Checks and performance

```sh
./beck build --family wayline
./beck check --family wayline
./beck build --family wayline-narrow
uv run --locked python -m unittest tests.test_connections tests.test_arrows tests.test_narrow
python3 tests/arrow_raster.py
python3 tests/node_raster.py
uv run --locked python -m toolkit.benchmark dist/BeckWayline-Regular.ttf --feature ss06 \
  --text families/wayline/long.txt --text families/wayline/misses.txt
```

For each weight we check 1,087 arrow cases, 336 joins and 105 frame cases with all four combinations of `ss06` and `ss10` in the TTF and decoded WOFF2. An [independent recognizer](../../qa/probes/wire.py) checks glyphs and cell positions, including [all 55,986 short runs](../../tests/test_connections.py) through six characters on Regular. The [Chromium test](../../tests/arrow_raster.py) checks seams, dash gaps and both rails at 14, 16, 22 and 32 px, includes a 112.5% zoom case, and runs at device pixel ratios 1, 1.25 and 2. Real editors, OS font menus and other rasterizers still need testing.

The [original baseline](benchmark.json) recorded enabled medians of 3.65 ms for prose and 8.43 ms for short diagrams. The table compares new runs of [0.101](benchmark-0.101.json) and [0.200](benchmark-0.200.json) on the same Linux x86-64 host, AMD EPYC 9V74, HarfBuzz 14.2.1. Each cell gives **p50 / p95 in milliseconds** for one 100,000-character run of Regular with four warmups and 40 timed calls per mode.

| Synthetic text | 0.101 on | 0.200 off | 0.200 on |
| --- | ---: | ---: | ---: |
| Ordinary prose | 3.53 / 5.29 | 2.83 / 5.59 | 3.72 / 6.63 |
| Short diagrams | 8.06 / 11.07 | 2.51 / 7.23 | 7.23 / 12.01 |
| Original operator mix | 10.46 / 19.40 | 2.56 / 6.42 | 14.23 / 26.85 |
| [New connections](long.txt) | 6.66 / 11.35 | 5.26 / 9.85 | 16.11 / 28.52 |
| [Invalid operators](misses.txt) | 8.15 / 12.99 | 4.21 / 9.07 | 17.03 / 28.62 |

The original operator mix now contains valid arrows. The last row isolates the cost of rejecting invalid runs in both versions. Its enabled median more than doubled with the expanded grammar. Leave the set off for operator-heavy code unless arrows are useful there. Host load affects these timings, which measure shaping a single long run. Editing latency requires a separate test.
