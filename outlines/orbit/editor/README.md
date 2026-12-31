# Prepare an illustration for lettering

Open [the editable diamond](originals/u25C6.svg) in an SVG editor. The outer
shape is a live stroke. The inner facet is another object. Both move
together in a translated group. The [Cyrillic И](originals/u0418.svg)
uses a single open centerline.

[![The artist's И, diamond, split O, revised zero, B and 8 beside their prepared outlines and exported font](review.png)](review.png)

From the repository root with [Glyphry installed](../../../README.md#develop-glyphry),
try both updated pages. This example runs entirely in Rust before preview.

```sh
cp -R outlines/orbit/fonts orbit
glyphry prepare orbit ready outlines/orbit/editor/updates/*.svg
glyphry propose orbit 'OО' ready/u004F.svg 0 ready/u0030.svg > orbit.patch
glyphry preview orbit orbit.patch 'ORBIT / ОРБИТА ◆ 1050.80' prices.svg
```

Compare the source pages to `ready/` and check the text at use size in
`prices.svg`. To keep both edits, run `glyphry apply orbit orbit.patch`.
The original illustration files remain available for the next change.
If you change an illustration, prepare a fresh copy and regenerate its
proposal. Builds use the accepted pages in `art/`.

## Try the whole original set

With Inkscape on PATH, run

```sh
glyphry prepare orbit first outlines/orbit/editor/originals/*.svg --inkscape
```

The project sets the expected page height and coordinate system. The
command puts the converted pages into a new directory. It reports the
advance, left bearing, contour count, input and output digests and whether
it expanded strokes on each page. **И** and **◆** are the only two that
need Inkscape. The command passes reconstructed numeric paths and stroke
settings to the local program. It expands them in their original coordinates
before applying the group's transform. This order matters. A stretched
180-unit stroke in the trial narrowed to about 125 units when ungrouped
before expansion.

For overlapping ink, white cutouts and curved strokes,
[use `--unite` instead](../../splash/). The limits below describe
the separate-object and Inkscape workflows.

Use up to 256 distinct SVG filenames. The [page rules](../../#bring-a-drawing)
apply. Each drawing can have up to 32 paths with a single opaque ink,
eight levels of nested groups and finite transforms. Keep separate objects
clear of each other. A small island inside a hole works. Union overlapping
ink in the editor. Form holes with contours. White overpainting, mixed inks,
CSS stylesheets, filters, hidden layers and live text are unsupported.

A stroke can be one open or closed sequence of **straight** segments, with
a solid width and no fill. Round caps and joins work. Convert a curved stroke
to a filled shape in the editor and check it at final size. A test cubic
drifted by 1.08% of its ink during automatic stroke conversion.

## Check the conversion

Run `python3 outlines/orbit/editor/replay.py --inkscape` after a debug build.
The [replay](replay.py) compares all 25 mappings with the artist's prepared
pages before and after the combined change. It checks the advance, bearing
and every directed line and quadratic segment. It permits cyclic contour starts,
reordered contours and duplicate line points. Without `--inkscape` it uses
the artist's shaped copies for the two live strokes. The automated Linux
checks use that path.

The illustration above records the independent agent's Inkscape 1.4 and
librsvg 2.60 study. At 1,000 px page height, the absolute alpha difference
divided by source alpha was at most 0.00457% after preparation and 0.56622%
in reopened TrueType outlines. The final [shop](../shop.png) matched the
earlier version pixel for pixel on the same machine. Those measurements
describe this artwork and toolchain. They are not automatic visual approval.
