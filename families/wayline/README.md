# Beck Wayline 0.101

[Try the font](https://type.rmbk.me/wayline/) · [Source pins](../../vendor/plexmono/source.json) · [Fixtures](catalog.json) · [Compare ss06](https://type.rmbk.me/wayline/proofs/ss06.html) · [Glyph drawings and rules](arrows.py) · [Setup](USAGE.txt)

Wayline draws arrows in plain text. Its source is IBM Plex Mono 2.3 from Google Fonts, in Regular and Bold. Each weight keeps the original character coverage, fixed pitch, hints and features. The family adds four unencoded components, with separate drawings for the two weights. The new outlines are unhinted. Install the TTF files and choose **Stylistic Set 6**. Keep the setting scoped to lines where arrows are useful.

```css
.route {
  font-family: "Beck Wayline", monospace;
  font-feature-settings: "ss06" 1;
  letter-spacing: normal;
}
```

See [Wayline Narrow](../wayline-narrow/README.md) for the same rules fitted to Inconsolata’s 500-unit cells.

## How it works

| Input | Shaped cells | Advances |
| --- | --- | --- |
| `-->` | start, shaft, right head | 3 × 600 |
| `---->` | start, shaft, shaft, shaft, right head | 5 × 600 |
| `<-->` | left head, shaft, shaft, right head | 4 × 600 |

The unit is 1/1000 em. The shaft lies on the mathematical axis at 305 units. Its thickness is 72 in Regular and 120 in Bold. Each side extends 20 units into the neighboring cell. Chamfered tips reduce dark spots where the rasterizer paints both shapes along a seam.

The compiler appends one chained contextual lookup and single-cell substitutions to GSUB. It registers a named stylistic set for the default, Latin and Cyrillic scripts and preserves existing feature references. The first five sets already select forms of a, g, 0 and ß. The feature never rewrites source text.

Match only entire runs of the characters `< > - = !` that equal one of the three tokens. Thus `A-->B` works. `--->`, `<!-->`, `-->-->` and `=-->` stay literal. Spaces break runs. A closing HTML comment marker after whitespace can form an arrow. The font sees glyphs, with no knowledge of HTML or Markdown syntax.

A line break or font change may split a run. With `--` on one line and `>` on the next, both parts remain plain. Splitting `---->` after two hyphens leaves a valid `-->` in the second run. The proof scrolls long lines horizontally. Disable the feature when exact operator spelling matters.

## Checks and performance

```sh
uv run --locked python becktype.py build --family wayline
uv run --locked python becktype.py check --family wayline
./beck build --family wayline-narrow
python3 tests/arrow_raster.py
uv run --locked python -m toolkit.benchmark dist/BeckWayline-Regular.ttf --feature ss06
```

For each weight we check 68 text cases and all nine joins in the TTF and decoded WOFF2. The screen test compares off and on at 14, 16, 22 and 32 px, includes a 112.5% zoom case, and runs at device pixel ratios 1, 1.25 and 2. The Chromium checks cover actual ink, not just advance widths. Real editor runs, OS font menus and other rasterizers still need testing.

[Recorded results](benchmark.json) for Regular on Linux x86-64, AMD EPYC 9V74, HarfBuzz 14.2.1. Each mode used four warmups and 40 timed calls to shape 100,000 characters. All times are milliseconds. Host load affects these measurements.

| Synthetic text | Off p50 | On p50 | Off p95 | On p95 |
| --- | ---: | ---: | ---: | ---: |
| Ordinary prose | 2.99 | 3.65 | 7.41 | 7.61 |
| Repeated diagrams | 2.99 | 8.43 | 5.96 | 16.02 |
| Operators that must stay plain | 2.72 | 8.24 | 4.57 | 16.25 |

Only the diagrams changed visually. The extra lookup has a measurable cost even when no sequence matches. Comparing an alternative guard order and a class-based lookup showed no consistent speedup on dense input. The current version keeps the bounded rules and makes arrows opt-in. These are shaping timings for one long run. They do not measure editing latency.
