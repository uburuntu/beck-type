# Alder Bark

[![Bobbin on the river, with glints and twin thread cuts in each wooden letter](../../arcade/bobbin/proof/title-en.png)](../../arcade/bobbin/)

Look at the second letter in [БОБИНА](../../arcade/bobbin/proof/title-ru-phone.png).
The heart in **О** follows the loop of the beaver’s thread. Latin **O**
keeps its oval. Play [Bobbin](../../arcade/bobbin/) to wind both words
around the spools.

## Edit the lettering

In [the first sheet](masters/01.svg), one group named `OО` maps the
Latin and Cyrillic letters. Each group places the same two white cuts
with `<use href="#turn"/>`. The white shapes erase the wood below them.
The local placement of that detail differs for each letter.

With [Glyphry installed](../../README.md#develop-glyphry), start at the
repository root. Keep the project, notices, fonts and proofs private.

```sh
glyphry init river "Alder Bark" --outline --empty
glyphry propose river --sheet outlines/bobbin/masters/01.svg --cutout white --kern outlines/bobbin/fit.json > fit.patch
glyphry apply river fit.patch
glyphry redraw river --sheet before.svg
glyphry propose river --sheet outlines/bobbin/masters/02.svg --from before.svg > heart.patch
glyphry sheet river heart.patch --samples outlines/bobbin/labels.json --proof heart.html
```

Open **heart.html**. Choose **Detached** and try [**Overlay**](split.png). Type both
names or pick them from Samples. To accept the heart run
`glyphry apply river heart.patch`. The original Latin file stays in place.

[![Alder Bark before and after the change to the winding marks](review.png)](masters/04.svg)

## Replay the decisions

The first agent made a separate page splitter and tracked identical
artwork by hand. The [replay](replay.py) runs the original SVGs through
the sheet importer and checks all six TTFs against that independent trial.

| Master | Result |
| --- | --- |
| [01](masters/01.svg) | Twelve drawings, fifteen letters and sixteen pairs for two titles and two short buttons. |
| [02](masters/02.svg) | Only the Cyrillic О leaves the group. Its heart and curled thread stay through the following edits. |
| [03](masters/03.svg) | Declined. The new cuts moved И’s left bearing from 34 to 33 units. The four strings still had the same advances. |
| [04](masters/04.svg) | Restored that bearing. The new cuts reach fourteen letters. Compare the [original](masters/02.svg) with the [approved change list](expected.json). |
| [05](masters/05.svg) | T, Т and Ь join the face. Two new pairs fit **ИГРАТЬ** on the Russian button. |
| [06](masters/06-rejected.svg) | Tried one cut. Seventeen letters changed. The artist kept the double cut because it looked more like wound thread. |

```sh
python3 -B outlines/bobbin/replay.py river-study
python3 -B arcade/bobbin/build.py river-study Bobbin.html
```

The project in **river-study/project** keeps 05. Open **06.html** to
inspect the uninstalled alternative. The [illustration](illustrate.py)
uses the shaped origins from `glyphry paths` to place the lettering on
an arc. Both generated SVG screens must match the illustrator’s originals
byte for byte. The game uses those paths on the title screen and the live
TTF on the puzzle board. At 16 px the finer turn is faint. Try 32 px or
larger to see both cuts.

With Playwright and Chromium available, run the [browser check](../check_sheet.py)
on the private reviews.

```sh
python3 -B outlines/check_sheet.py river-study/02.html river-study/04.html river-study/05.html
python3 -B outlines/bobbin/spacing.py
```

The agent illustrated the scenery and drew these letters for this trial.
Keep the generated RIGHTS.txt with the font. Distribution terms await the owner.
