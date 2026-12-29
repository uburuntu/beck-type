# Beck Wayline Narrow 0.100

[Try the specimen](https://type.rmbk.me/wayline-narrow/) · [Compare arrows](https://type.rmbk.me/wayline-narrow/proofs/ss06.html) · [Install and configure](USAGE.txt)

Wayline Narrow draws `-->`, `---->` and `<-->` in half-em cells. At the same point size, six Narrow characters take the space of five [Wayline](../wayline/README.md) characters. Both families keep the source text selectable and preserve a cursor position for each character.

Use **Stylistic Set 6** and leave **discretionary ligatures** off. Inconsolata’s optional `dlig` joins `->` and `<-` before the Wayline rules run. With both features enabled, HarfBuzz renders those native ligatures. We keep them available to anyone who wants Inconsolata’s original behavior.

```css
.route {
  font-family: "Beck Wayline Narrow", monospace;
  font-feature-settings: "ss06" 1, "dlig" 0;
  letter-spacing: normal;
  white-space: pre;
}
```

`A-->B` draws an arrow. A longer operator such as `--->` or `=-->` stays literal. The same [token rules](../wayline/arrows.py) serve both families. A style change, line break or fallback font can split an operator into shorter runs. Keep the whole token together. For Cyrillic text choose Wayline, since this source lacks Cyrillic letters.

## How the design fits

The [pinned source](../../vendor/inconsolata/source.json) is Inconsolata 3.001 from Google Fonts under the [SIL Open Font License](../../vendor/inconsolata/OFL.txt). The [build pipeline](../../toolkit/static.py) freezes all axes at width 100 and weight 400 or 700. The half-em cell is Inconsolata’s default width.

The [drawing parameters](./__init__.py) place the shaft on the equals sign’s center at 316 units and follow the hyphen thickness in each weight. Regular uses a 68-unit shaft, Bold uses 96. Each end overlaps its neighbor by 18 units. The four arrow components have no Unicode assignments. The shared compiler adds the same opt-in feature to each base while keeping the original character mappings and shaping rules.

## Verify a change

Run from the repository root.

```sh
./beck check --family wayline-narrow
./beck build --family wayline-narrow
./beck proof --family wayline-narrow
./beck site --family wayline-narrow
uv run --locked python -m unittest tests.test_narrow tests.test_arrows -v
./beck build --family wayline
python3 tests/arrow_raster.py
```

The [source checks](../../tests/test_narrow.py) compare both weights and both formats with the base, including feature bindings, native ligatures, original metrics and style names. The [Chromium raster checks](../../tests/arrow_raster.py) inspect both families at several pixel densities and fractional zoom. See the [collection setup](../../README.md) for dependencies.

When changing the fit, inspect both weights at text sizes. When changing token rules, update the shared grammar, both catalogs and setup notes, and rerun both families’ control and seam checks.
