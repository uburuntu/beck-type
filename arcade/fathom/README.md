# Fathom Flora

[![A submarine with a sprout on the roof, hull O01-700, answering a distress call in the kelp](desktop.png)](phone.png)

## Play Rescue Signal

[Install Glyphry](../../README.md#develop-glyphry) and its
[web dependencies](../../WEB.md). From the repository root, build
a game and retain the editable project and both web kits.

```sh
python3 arcade/fathom/build.py Rescue-Signal.html --keep dive
```

Open **Rescue-Signal.html** offline. Match the call at the top to
one of twelve hulls. The first fish needs **107-701**. Press **→** twice
and **Enter**, or tap the arrows and **Signal**. Watch for a lantern in
each zero. Latin **O** and Cyrillic **О** look the same, so each has a
script label. Switch between English and Russian during play. Open
**?** for controls and font credits.

Rescue five fish, then dive again for a shuffled route. Tap a name to
edit it. The arrow keys move within the text until you press Enter.
The game remembers names and language on this device when local
storage works. A private window or a file URL can limit persistence.
An [edited name](../../LABELS.md) can still fall back to a system font
if it uses characters outside the 576 supplied.

[Russian rescue](phone.png) · [320 px screen](compact.png) ·
[Garden and pilot art](scene.py) · [Game rules](dive.js)

## Reissue the game

The [builder](build.py) starts with a licensed font, makes the lantern
edit and builds the first complete game. A second visit adds a hook to
seven. All the page files remain independently editable.

| Inside `dive` | Contents |
| --- | --- |
| `sub` | Editable repair with both accepted drawings |
| `lantern`, `hook` | Candidate TTFs from the two visits |
| `first` | First playable web kit with the lantern zero |
| `working` | First kit plus the new hook SVG in the preview list |
| `rescue` | Reissued game, including the second drawing in both fonts |
| `review.json` | Font comparisons, labels checked and files added |

Try a hand edit in `dive/working/reef.css`. For example, change
`--gold` from `#ffcf69` to `#ffe680`. Then deliver the accepted **7**
to a new copy of the game.

```sh
glyphry web-update dive/working/recipe.json dive/sub 7 fresh
glyphry compare-text dive/first/font.woff2 fresh/font.woff2 --samples arcade/fathom/labels.json
cmp dive/working/reef.css fresh/reef.css
glyphry web fresh/recipe.json again
diff -r fresh again
```

Look for `reef.css` in `working_copy.preview_edited`. The hooked seven
should be the only redraw in both comparisons. Serve the new folder
with `python3 -m http.server --bind 127.0.0.1 --directory fresh 8000`
and open <http://127.0.0.1:8000/>. The original offline game remains
a snapshot. The [web guide](../../WEB.md#return-a-redraw-to-a-working-page)
explains which inputs can change and how to check new page dependencies.

## Check the result

The [recipe](recipe.json) pins the first accepted TTF and original OFL.
The second WOFF2 uses **13,124 of 14,000 bytes** with the locked compiler.
It keeps all 14 feature tags, including kerning, localized forms and
mark placement. The byte limit applies to the font alone.

```sh
python3 arcade/fathom/audit.py dive
```

[The audit](audit.py) checks every glyph, including alternates, and
uses HarfBuzz on the original TTF, renamed baseline and both web
fonts. Positions matched for all 331,776 ordered pairs and 1,000 digit
triples. This full selection keeps the original glyph order. A narrower
subset may renumber the glyphs.

With Playwright and Chromium installed, run the [browser checks](check.py).
Use `--chromium /path/to/chromium` for an installed browser executable.

```sh
python3 tools/check_page.py dive/rescue
python3 arcade/fathom/check.py dive/first early
python3 arcade/fathom/check.py Rescue-Signal.html final --compare early/browser.json
```

The playthrough checks the actual font, all twelve pilot layouts,
both languages, a wrong call, a rescue, replay and reloading a name.
At all three sizes the first **1** in **O01-700** starts 50.6875 px
after the first **O** at a 44 px font size. In a separate control,
splitting digits into another font changed positioning despite equal
nominal advances. The two revisions here stay in one face.

These measurements used Linux Chromium with reduced motion. The test
reads the accessible names in the browser. Physical phones and screen
reader speech have not been tested. Viewports shorter than 530 px scroll.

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
