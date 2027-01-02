# Edit this copy

Open Regular.ufo in a UFO 3 editor. Keep this whole folder, including the
rights notice and the reference font Original.ttf. Check report.json
for the source and font digests, and review permissions before sharing.

The outlines are TrueType quadratics in PostScript winding. Shared drawings
are separate glyphs here. SVG layers, strokes, policy and construction stay
in the original Glyphry project. Edits here stay in this copy. Choose one
source to continue editing.

With fontmake and Glyphry available, rebuild a copy before changing anything.
Check the result against the reference with text from your own project.

```sh
fontmake -u Regular.ufo -o ttf --output-path Before.ttf --keep-overlaps
glyphry compare Original.ttf Before.ttf
glyphry compare-text Original.ttf Before.ttf --samples labels.json
```

Supply a JSON array of strings in labels.json. Repeat with a new output
name after editing. Check contextual alternates and combining marks in
the application too. Different compilers can change glyph names, hinting,
curve points or OpenType positioning. Inspect the differences.
