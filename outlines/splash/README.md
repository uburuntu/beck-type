# Splish Splash

[![A narwhal wears a duck and a crown of bubbles under SPLASH! and above ПЛЮХ!](label.png)](label.png)

Look at the spots of light in **H**. The artist drew that letter with
[three overlapping brush strokes and two white ellipses](sketches/u0048.svg).
The ellipses become holes. The pink title above the narwhal and the gold
lettering below use the same single-ink font. The illustration adds
the colors, outlines and shadows.

[See the label on a phone](phone.png) ·
[First A](sketches/u0041.svg) · [Water-drop A](edits/u0041.svg) ·
[Starlight accent](extra/u2726.svg)

## Use a layered sketch

With Glyphry on PATH, start at the repository root.

```sh
glyphry init bath "Bubble Bath" --outline --empty
glyphry prepare bath ready outlines/splash/sketches/u0048.svg --unite --cutout white
glyphry propose bath --add H ready/u0048.svg > bubbles.patch
glyphry preview bath bubbles.patch "HH" bubbles.svg
```

Open the original, the prepared H and the proof. If they look right,
run `glyphry apply bath bubbles.patch`. Keep the layered SVG. To move a
highlight, edit that drawing and run prepare into a new directory, such
as `later`. Use `glyphry propose bath H later/u0048.svg > shine.patch`
to revise the same character.

### How the paint works

- Use one opaque ink per page. Without a cutout, **white is ink** too.
  `--cutout white` or `--cutout '#fff'` erases whatever was painted
  underneath. You can draw ink back over an opening. To use another
  color, specify its three- or six-digit hex value.
- Use a solid closed fill or a stroke with `fill="none"` for each object.
  The tools accept paths, rectangles with optional rounded corners,
  circles, ellipses, polygons, stroked lines and stroked polylines.
  Each fill keeps its own winding rule. Strokes expand in their original
  coordinates before the group transform. These steps run in Rust.
- Follow the [page rules](../#bring-a-drawing). A batch holds up to 256
  pages, each up to 256 KiB with 32 objects and eight levels of groups.
  Use simple, distinct filenames. Leave out gradients, transparency,
  clipping, filters, live text, stylesheets and linked content.
- A new directory appears only after the whole batch passes. The report
  lists both SHA-256 values for each page, its advance, left bearing,
  contour count and whether strokes were expanded. The original and
  accepted drawings stay in place.
- Near a tiny gap, rounding to font coordinates can make two edges touch.
  Inspect the reported SVG position on the page, after group transforms.
  Move shapes apart or overlap them deliberately. Avoid barely touching
  corners. The ordinary [separate-object workflow](../orbit/editor/)
  remains available without `--unite`.

## Replay the whole label

```sh
python3 -B outlines/splash/replay.py Drops
```

Open **Drops/label.html** and switch between **First drawing** and
**Water drops**. The S opens up. Watch the cutouts in A and Ю. The
star beside the caption stays put. **Drops/label.svg** embeds live text.
Some SVG viewers substitute their own fonts. Use the HTML or the PNG
above to see the tested rendering.

The [replay](replay.py) starts from ten sketches. It compares the
candidate and installed font byte for byte at every step, revises
[three pages](edits/) and adds ✦. Only the left bearing of S changes,
from 29 to 22. The two labels keep their positions and advances of
4,011 and 3,202 units, and both clear the [40-unit gap check](labels.json).

For the visual tests, add `--browser` to the replay command with
Playwright, Chromium and Pillow installed. The [browser check](check.py)
identifies the actual font on both lettered lines and all ten stars.
It toggles the drawings twice and compares the visible changes, then
checks the phone layout and the standalone SVG.

The [ink comparison](measure.js) draws all 14 source pages on white
and compares them with their prepared SVG and font. It sums absolute
changes in red-channel darkness relative to the ink in the source.
On Linux Chromium the worst font difference was 1.26% at 80 px,
0.59% at 200 px and 0.33% at 500 px, including edge smoothing.
The check deliberately fills in the first A and confirms that the
missing hole is large enough to fail.

The original agent trial used a custom Inkscape script to flatten
the illustrations. The native build kept the same label positions.
The curves differ and the left bearings of P, Л and Х moved by one to
five units compared with that separate export.

Original lettering and illustrations from an agent trial. Keep the
[private notice](RIGHTS.txt) with every draft. Attribution and
distribution terms still need owner confirmation.
