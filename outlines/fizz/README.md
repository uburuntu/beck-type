# Paper Fizz

[![A smiling lemon at a two-wheeled cart labeled LEMONADE and ЛИМОНАД, with two hand-lettered price tags](small.png)](small.png)

A new agent illustrator used the [outline starter](../) for this lemonade
stand. The first pass left a cramped space inside **A** and **А**.
The little feet of **Д** disappeared at small sizes. Compare the drawings
in [the first project](fonts/art/) with [the wider opening](open.svg) and
[longer feet](feet.svg).

The creator originally made two separate proposals. Try both together from
the repository root with [Glyphry installed](../../README.md#develop-glyphry).

```sh
cp -R outlines/fizz/fonts stand
glyphry build stand
glyphry proof stand/PaperFizz.ttf 'LEMONADE ЛИМОНАД $2.50 $3.00' first.svg
glyphry propose stand 'AА' outlines/fizz/open.svg Д outlines/fizz/feet.svg > cart.patch
glyphry preview stand cart.patch 'LEMONADE ЛИМОНАД $2.50 $3.00' next.svg
```

The first key is Latin A followed by Cyrillic А. Both share a drawing.
Each entry in the array in `cart.patch` is a full proposal. It names every
character that will use that drawing and carries the same starting project
digest. Compare both SVGs. To accept the group, run
`glyphry apply stand cart.patch`. A change to either page or any other
mapped source before applying makes the entire proposal stale.

## Rebuild the scene

```sh
cargo build --locked --bin glyphry
python3 outlines/fizz/replay.py --cart cart.svg
inkscape cart.svg --export-width=600 --export-filename=cart.png
```

The [replay](replay.py) checks the initial and final fonts against the
two-step trial. Three drawings change, all 18 neighbors and all widths
and left bearings survive. [The renderer](booth.cjs) sets the four
labels with [positioned paths](../../LABELS.md#set-a-label-in-your-own-illustration)
from the exported typeface. Each cluster in the curved sign gets its
own height and rotation. The four score digits share one width.
This private draft has no assigned distribution license.
