# June Port

[![Latin O, the long slashed zero, Cyrillic О and a number row at 16, 32 and 64 pixels](first.png)](second.png)

The original JetBrains Mono zero has a dot. A fresh agent cut a rounded
slash, reopened the result and shortened both ends. [First cut](first.png)
· [Shorter slash](second.png)

The outside of the letter and the inside edge of the bowl both have
curves that meet halfway between two controls. Ten of those joins fall
between font units. Rounding them independently would alter the bowl
while the artist is working on the slash. Glyphry keeps the adjacent
quadratic controls together and checks the reloaded paths.

## Repeat both visits

[Install Glyphry](../../README.md#develop-glyphry). Run from the repository
root with the Python environment active and choose a new output directory.

```sh
python3 meridian/june/replay.py june
glyphry redraw june/June 0 current.svg
glyphry redraw june/June 0 guided.svg --inkscape
cmp current.svg june/slash-2.svg
```

[The replay](replay.py) uses FontTools to pin [Meridian's source](../)
at weight 400 before starting a static Glyphry project. It keeps the
[JetBrains Mono OFL](../OFL.txt) with the Regular and its renamed
derivative. The two SVG proofs work in a browser. The folders
`candidate-1` and `candidate-2` each hold a TTF and notice.

Both visits changed only zero. The first two contours, all 1,362 other
mappings, all 1,743 horizontal metrics and the original GDEF, GSUB and
GPOS tables survived. Reopening each accepted SVG returned the submitted
bytes. The [licensed redraw guide](../../arcade/fathom/) explains how
to try a new edit.

The trial also found a symbol, **⊡**, whose inner dot and hole share
a winding direction. The editor normalizes the direction of nested
contours. It refuses to export that glyph because the normalized path
would differ from the original.

## See the edited zero on a page

A code specimen used `"zero" 1` to ask for the font's slashed alternate.
That alternate has its own drawing. It stayed identical across three
[web updates](../../WEB.md#return-a-redraw-to-a-working-page) even as the
default zero changed each time. To see your own slash, set
`font-feature-settings: "zero" 0` on the element and compare both proofs.

```sh
glyphry proof june/June/JunePort.ttf 'O0О 21:00' custom.svg --feature zero=0
glyphry proof june/June/JunePort.ttf 'O0О 21:00' alternate.svg --feature zero=1
```

Keeping the feature in a web export only makes it available. The page
chooses which form to show. You can still enable contextual alternates
with `"calt" 1` for operators like **!=** and **->**.
