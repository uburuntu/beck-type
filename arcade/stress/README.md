# Forest Express · Лесной экспресс

Select a passenger to see where the stress falls. The left column uses
[Port Picnic](../port/) as drawn. The middle column uses a revised TTF.
The ticket uses the revised font as a small WOFF2. In Оле́г the accent
belongs over е. Follow its position in all three copies. Пётр is an
unchanged control.

[![Four passengers and a ticket for Оле́г on the sunset train](desktop.png)](phone.png)

[Phone view](phone.png) · [Font license and credits](../port/README.md#credits-and-terms)

## Place three accents

Run from the repository root after the [arcade setup](../README.md).
The sample contains the combining acute U+0301. Each letter and its
mark must be present, distinct and drawn separately by the shaper.

```sh
work=$(mktemp -d)
cp -R arcade/port "$work/port"
cd "$work"
glyphry inspect port/PortPicnic.ttf 'Оле́г Мари́я И́ра Пётр'
glyphry anchors port 'Оле́г Мари́я И́ра Пётр' > stress.patch
glyphry preview port stress.patch 'Оле́г Мари́я И́ра Пётр' proof.svg --language ru
```

Open `proof.svg` at its natural size. The first of the three suggestions
in `stress.patch` looks like this.

```json
{"base":"е","mark":"́","at":[293,450],"origin":[165,450]}
```

The point `origin` on the acute goes to `at` on the letter. Increase
the first coordinate of `at` to move right or the second to move up,
in font units. Edit the numbers and repeat the preview with a fresh SVG
path. Keep the digest from the original proposal.

```sh
glyphry apply port stress.patch
glyphry build port
glyphry inspect port/PortPicnic.ttf 'Оле́г Мари́я И́ра Пётр'
glyphry anchors port 'И́' > one-letter.patch
cd -
```

The last proposal contains only the accepted position for И. Its digest
covers the current `additions.json`. If another artist changes that file,
apply refuses the stale proposal. A successful edit preserves the other
placements and the two original letter additions.

## Rebuild the whole passenger list

The [approved coordinates](targets.json) cover 18 Russian vowels in both
cases combined. Ё and ё carry their own dots. We adjusted А and а to
match Latin drawings and moved the accents on Ю and ю toward their bowls.
Run with the [web dependencies](../../WEB.md) active. The browser step
also needs Python Playwright and Chromium on PATH or its installed browser.

```sh
trial=$(mktemp -d)
python3 arcade/stress/replay.py --keep "$trial/run"
python3 arcade/stress/browser.py arcade/port/PortPicnic.ttf \
  "$trial/run/port/PortPicnic.ttf" "$trial/run/web/font.woff2" --save "$trial/review"
python3 tools/check_protection.py target/debug/glyphry
python3 arcade/stress/inter.py --full
```

Open `$trial/review/index.html` offline. Use the arrow keys or tap a name.
The review includes the OFL notice. The [browser check](browser.py)
compares ink at 16, 18, 32, 64 and 96 px, including the incorrect original.
[Replay](replay.py) also compares all 6,420 mapped letter and mark pairs
with HarfBuzz. Only 18 change, then just one on a second edit. No mapped
drawing or advance changes. The web delivery weighs 6,884 bytes.

[Another trial](inter.py) starts with Inter at its default optical size
and weight. Its renamed output is a static Regular. The second edit borrows
the artist's translation from é for Cyrillic е́. Of 191,403 mark pairs
across Latin, Greek and Cyrillic, only the three requested ones change.
All 829,331 same-script letter pairs keep their shaping.

## Where to inspect by eye

Glyphry needs a Regular TrueType repair project with an existing GPOS
table. Adding a first table can switch off fallback placement throughout
a font. The editor protects existing direct mark-to-base placements in
the selected script, including named language systems and lookups invoked
by contextual rules. It also checks for substitutions into a shared
glyph in the localization feature.

Check the [report](../../LABELS.md), including `protected` in a mixed
proposal and `unchecked_marks` for incompatible scripts, attached marks
and stacks. A tight fit beside a stem can be intentional. Test the exact
strings, language, alternate forms, stacked marks and surrounding letters
in the target engine. These pair checks cannot establish every contextual
effect or judge the design.
