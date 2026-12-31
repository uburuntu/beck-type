# Knotbit

This private display face includes the English and Russian uppercase alphabets, tabular digits and game symbols. Use uppercase directly. For Russian, normalize to NFC so Ё and Й use the precomposed forms. No lowercase or combining marks are drawn.

Run `glyphry build .` beside this file. Run `glyphry proof Knotbit.ttf "LEVEL 04  СЧЁТ 012:38  ★★☆" proof.svg` to test the font. Put each proof in a new file. Use normal line height or 1.2 in a clipped widget. The long Cyrillic accents and descenders need this space.

The 105 editable SVG pages in `art/` use a 1000-unit em. The baseline is y=700 and the cap is y=0. The viewBox starts at y=-260 and ends at y=860. Each page width sets an advance, with clear space on both sides. Keep one closed compound path, no strokes, no transforms and no overlaps. Convert any added strokes to outlines before saving.

To edit an existing drawing, save a separate SVG outside `art/` then run these commands. Use AА with Latin A followed by Cyrillic А to edit the shared page.

```sh
glyphry propose . AА ../new-A.svg > ../cap.patch
glyphry preview . ../cap.patch "MAZE КАРТА 44" ../pending.svg
glyphry apply . ../cap.patch
```

Review the preview before applying. Edit `outline.json` directly to adjust pairs and run `glyphry build .`. Each digit advances 614 units. Keep digits out of pair adjustments.

The optional Node recipe regenerates the original pages into a new directory. Later manual SVG edits are independent. Retain your edited project separately. No additional font sources or image references are needed.

Keep RIGHTS.txt with the source. Distribution rights remain unverified.
