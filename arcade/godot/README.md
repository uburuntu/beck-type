# Moon Harvest

![Pip Orchard in a 480 by 288 Godot window](proof/pip.png)

From the repository root with Godot 4.7.2 on PATH, run

```sh
cd arcade/godot
sh stage.sh
godot
```

Use `godot --resolution 480x288` for native size. Click the name field,
type or paste a name and press Enter. Move with A/D or the arrows.
Three steps right earns the first ten points. Click the face or press F
to switch. Click Test score or press S to cycle the four test scores.
The Move button steps right and wraps. Nothing is saved.

Staging copies the two TTFs and both complete notices into the local
fonts directory. Re-run after rebuilding either face. Keep this trial
private pending the owner's rights and attribution review for
[Pip Orchard](../pip/README.md). Keep [Port Picnic's OFL and credits](../port/README.md).
The game reads TTF bytes directly into FontFile at runtime. A desktop
export would need explicit inclusion of raw font files and notices.
Only running from source was tested.

## Check on Linux

Use a dedicated X11 display with Pillow 10+ in Python 3. The probe reads
screen 0 and saves window crops in captures/. Keep other windows off this
display. With Xvfb and xauth installed, run from this directory

```sh
xvfb-run -a -s "-screen 0 1280x900x24" sh verify.sh
```

Godot 4.7.2 Compatibility, Mesa 25.0.7 llvmpipe, Xvfb and the built-in
ICU / HarfBuzz / Graphite text server produced these results. The game
draws at 480 × 288 with a 16 px body and 32 px title. Antialiasing,
hinting, subpixel positioning and system fallback are disabled on these
fonts. Oversampling is 1. Integer viewport stretch doubles the rendered
pixels. [Port Picnic at 2×](proof/port-2x.png) shows the result.

* Both faces directly cover all 132 required characters. Godot TextLine
  glyphs for the sample strings used only the selected face. Both spellings
  of Алёна survived LineEdit assignment and produced identical name pixels.
  Pip lacks a direct U+0308 mapping. The warning checks shaped glyphs
  so both complete spellings pass. [Әлия](proof/gap.png) shows a genuine gap in both
  faces. The first character appears as a missing-glyph box.
* In all four scores the inclusive horizontal ink bounds were 380–447 for
  Pip and 381–447 for Port. Each digit has a 12 px slot. Port's 1 needs
  an extra three pixels on the rightmost slot to hold the edge. Recheck
  those offsets after font or renderer changes. Every 960 × 576 capture
  matched nearest-neighbor doubling of its native counterpart.
* In visual review the accents and Щ tail cleared the surrounding rows.
  Pip's small counters are tight. Port's O, zero and Cyrillic О look
  identical even at double scale. Avoid mixed-script identifiers here.

The test sets the input text programmatically. It does not exercise an
OS keyboard layout, clipboard or IME. Captures contain synthetic text.
