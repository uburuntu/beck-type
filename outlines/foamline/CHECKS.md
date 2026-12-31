# Proof the Foamline exports

Use Python 3.11 or newer with the repository's FontTools and uharfbuzz dependencies. In the folder containing these scripts and [shore.svg](shore.svg), pass the earlier oval first and the revised wave second. Choose unused output names.

```sh
python3 -I check.py plain.ttf wave.ttf
python3 -I postcard.py plain.ttf plain.svg --png
python3 -I postcard.py wave.ttf wave.svg --png
```

Drop `--png` to skip Inkscape. Each self-contained SVG uses the exported outlines at their HarfBuzz positions. It opens without a font installation. For a new drawing use `postcard.py` on its own. The reference check intentionally rejects edits beyond the two approved designs.

## What the check covers

The signwriter's independent FontTools builds supply the references in [check.py](check.py). Each row records an advance, a left bearing and a short SHA-256 digest of the ordered TrueType points, contour ends and on-curve flags. This catches changes as small as one control point. It also flags point reordering even if the visible shape is unchanged. The check ignores font names, glyph numbering, unmapped glyphs, hints and file metadata.

Both exports must have the same 23 Unicode mappings and metrics at 1000 units per em. Only the drawing of `0` changes. HarfBuzz must place each glyph at the expected position for the title, the Cyrillic word, the title with `01–09`, the full figure row and all 529 ordered pairs. The five adjustments bring **TIDE / ПРИЛИВ** to 7,636 units. A font without them measures 7,690 units and fails the check.

The original signwriter drew the lettering and lighthouse scene for this private Foamline study. The template is unchanged. [postcard.py](postcard.py) adapts the study's renderer to identify the red slash by its character. No external font or illustration is needed. The study has no assigned distribution license.
