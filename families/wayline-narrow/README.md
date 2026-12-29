# Beck Wayline Narrow 0.300

[Try the specimen](https://type.rmbk.me/wayline-narrow/) · [Compare arrows](https://type.rmbk.me/wayline-narrow/proofs/ss06.html) · [Install and configure](USAGE.txt)

Wayline Narrow draws 63 arrows in half-em cells. Choose a length, line style and direction in the specimen and copy the ASCII text. At the same point size, six Narrow characters take the space of five [Wayline](../wayline/README.md) characters. Both families keep the source text selectable and preserve a cursor position for each character.

Use **Stylistic Set 6** and leave **discretionary ligatures** off. Inconsolata’s optional `dlig` joins `->` and `<-` before the Wayline rules run. With both features enabled, HarfBuzz renders those native ligatures. We keep them available to anyone who wants Inconsolata’s original behavior.

[Compare labeled nodes](https://type.rmbk.me/wayline-narrow/proofs/ss10.html) · Turn on `ss10` for frames, independently of arrows. Try `[Plan]-->[Build]-->[Ship]`. Use one to twelve ASCII letters or digits. Spaces count toward the limit and may occur inside the label. The bracket cells become rounded ends. Each interior character carries its own top and bottom rail. The source characters, advances and selection boundaries stay in place.

`[A][B]` gives two frames. `[ A]`, `[[A]]`, `[A!]` and `[Build` stay plain. Each complete token is matched locally, so array indexes and Markdown links can also acquire frames. Enable the set only in diagram text. A boundary inside the label can interrupt shaping.

Automatic hinting can shift individual rails by one pixel at small sizes in some applications. The [browser checks](../../tests/node_raster.py) use `geometricPrecision` for consistent alignment in Chromium.

```css
.route {
  font-family: "Beck Wayline Narrow", monospace;
  font-feature-settings: "ss06" 1, "ss10" 1, "dlig" 0;
  letter-spacing: normal;
  text-rendering: geometricPrecision;
  white-space: pre;
}
```

Repeat a hyphen, period or equals sign two through eight times. Add `<` on the left, `>` on the right or both. Try `A<---B`, `A....>B` or `A<========>B`. Runs of `< > - . = !` must spell a complete arrow. Mixed shafts, extra heads and sequences such as `=-->` or `-->.` stay literal.

Both standalone widths share the [same rules](../wayline/extended.py) and the `wayline.connections` contract. [Pairwise version 2](../wayline/README.md#construction) retains its original three-token `wayline.arrows` contract. A style change, line break or fallback font can split an operator into shorter runs. Keep the whole token together. For Cyrillic text choose Wayline, since this source lacks Cyrillic letters.

## How the design fits

The [pinned source](../../vendor/inconsolata/source.json) is Inconsolata 3.001 from Google Fonts under the [SIL Open Font License](../../vendor/inconsolata/OFL.txt). The [build pipeline](../../toolkit/static.py) freezes all axes at width 100 and weight 400 or 700. The half-em cell is Inconsolata’s default width.

The [drawing parameters](./__init__.py) place the shaft on the equals sign’s center at 316 units and follow the hyphen thickness in each weight. Regular uses a 68-unit shaft, Bold uses 96. Each end overlaps its neighbor by 18 units. The eleven arrow components have no Unicode assignments. The shared compiler adds the same opt-in feature to each base while keeping the original character mappings and shaping rules.

## Verify a change

Run from the repository root.

```sh
./beck check --family wayline-narrow
./beck build --family wayline-narrow
./beck proof --family wayline-narrow
./beck site --family wayline-narrow
uv run --locked python -m unittest tests.test_narrow tests.test_arrows tests.test_connections -v
./beck build --family wayline
python3 tests/arrow_raster.py
```

The [source checks](../../tests/test_narrow.py) compare both weights and both formats with the base, including feature bindings, native ligatures, original metrics and style names. The [Chromium raster checks](../../tests/arrow_raster.py) inspect both families at several pixel densities and fractional zoom. See the [collection setup](../../README.md) for dependencies.

When changing the fit, inspect both weights at text sizes. When changing token rules, update the shared grammar, both catalogs and setup notes, and rerun both families’ control and seam checks.
