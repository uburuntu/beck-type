# Fathom Flora

The hull number **O01-700** contains a Latin O, a zero and a narrow 1.
[Port Picnic](../port/) gives O, Cyrillic О and zero the same shape.
The artist cut a [lantern](edits/lantern.svg) into zero and added a
[diver's hook](edits/hook.svg) to seven on a second visit.

## Open a licensed drawing

[Install Glyphry](../../README.md#develop-glyphry) and run these commands
from the repository root. Use new output paths. This example starts from
the static Regular export of Port Picnic. Its exact input, [notice](OFL.txt)
and attribution are in [CREDITS.txt](CREDITS.txt).

```sh
glyphry init sub "Fathom Flora" --from arcade/port/PortPicnic.ttf arcade/port/OFL.txt
glyphry build sub
glyphry redraw sub 0 zero.svg
glyphry redraw sub 0 guided.svg --inkscape
```

Open `zero.svg` in a vector editor. Its width is the original advance
of **586**. In the pair **01**, kerning reduces this to **566**.
Cutting a 566-unit page would apply the adjustment twice. The baseline
is 920 units from the top of the 1200-unit page.

Try editing a copy of the page. Keep one solid compound path, its
original left bearing, the page and viewBox and the four outer limits
of the outline and its control points. In Inkscape the guides are locked.
Save the edit as **Plain SVG** and keep the layered master separately.

## Review a change

Try the supplied lantern, or substitute your own artwork. Preview
compiles the font in a fresh directory with its original notice.
The current drawings and installed font stay intact.

```sh
glyphry propose sub 0 arcade/fathom/edits/lantern.svg > lamp.json
glyphry preview sub lamp.json 'O0О  O01-700  00101001' lamp.svg
glyphry preview sub lamp.json --fonts lamp
glyphry compare sub/FathomFlora.ttf lamp/FathomFlora.ttf
glyphry compare-text sub/FathomFlora.ttf lamp/FathomFlora.ttf 'O01-700'
```

Look for one redraw, **575** unchanged mappings and no positioning
changes. Check `lamp.svg` and try the new TTF in your game. After review,
accept the change and extract the accepted drawing again.

```sh
glyphry apply sub lamp.json
cmp lamp/FathomFlora.ttf sub/FathomFlora.ttf
glyphry redraw sub 0 saved.svg
cmp arcade/fathom/edits/lantern.svg saved.svg
```

## Return for the seven

Keep the first lantern in the hull while adding the hook. A second
proposal reads the accepted project again. A proposal made before the
lantern was accepted would be stale.

```sh
glyphry propose sub 7 arcade/fathom/edits/hook.svg > hook.json
glyphry preview sub hook.json 'O01-700  107-701' hook.svg
glyphry preview sub hook.json --fonts hook
glyphry compare lamp/FathomFlora.ttf hook/FathomFlora.ttf
glyphry compare-text lamp/FathomFlora.ttf hook/FathomFlora.ttf 'O01-700'
```

When ready, run `glyphry apply sub hook.json`, then `glyphry build sub`.
Check the result with `cmp sub/FathomFlora.ttf hook/FathomFlora.ttf`.

The accepted SVG strings live in `sub/additions.json`. Ordinary
`redraw` returns the exact submitted drawing after acceptance.
`--inkscape` instead draws the compiled quadratic curves with fresh
guides. Both operations use the project sources. Earlier additions
still copy from the original donor. A later change to **0** leaves
a character copied from **0** intact. Both [anchors](../stress/) and
other accepted SVGs survive a redraw.

## Scope

Use a static, single-face, Regular TrueType source with an OFL 1.1
notice. Choose a new family name. Review reserved names, attribution and
permissions yourself. The source and notice hashes protect the inputs.
They cannot establish your right to modify or distribute them.

Only independent, visible glyphs with a positive advance are eligible.
For example, Latin O supplies eight accented composites in this source.
A change could silently alter those letters, so Glyphry refuses it.
Hinted glyphs, shared mappings, composites, components, substitution
outputs and unsupported point references or alternate renderers are
also refused. Substitutions that use a redrawn letter as an input can
still display an alternate. Check the actual words and features in use.

[The SDK](../../crates/glyphry/src/repair/redraw.rs) reopens the
candidate, compares every unchanged glyph record including unmapped
alternates, and checks the layout tables. [Try a curved zero](../../meridian/june/)
to see why implied points on a quadratic matter.
