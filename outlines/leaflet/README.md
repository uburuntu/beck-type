# Leaflet

[![A red paper poppy, bee and unopened bud on a seed packet marked POPPIES · МАКИ](packet.png)](alphabet.png)

Look for the little sprout inside the two **P**s in **POPPIES**.
The same drawing serves Cyrillic **Р**. A creator drew this English
and Russian [alphabet](alphabet.png) for a packet of field poppies.
Two more agents used the lettering in [Nectar](../../arcade/nectar/).

The [editable project](fonts/) has 70 SVG pages. Eleven drawings serve
two characters each. With a space there are 82 mappings, including 26
English capitals, all 33 Russian capitals, 10 tabular figures and 12
marks. Use precomposed uppercase text. Keep the private draft and games
built with it private pending [rights review](fonts/RIGHTS.txt).

## Letter a packet

[Install Glyphry](../../README.md#develop-glyphry) and run these commands
from the repository root. Use new output names. The original pages stay
in place.

```sh
cp -R outlines/leaflet/fonts garden
glyphry build garden
python3 outlines/leaflet/art.py garden/Leaflet.ttf packet.svg --labels shaped
python3 outlines/leaflet/specimen.py garden/Leaflet.ttf alphabet.svg
```

The packet contains editable groups for the stock, illustration, type
and surface flecks. [The renderer](art.py) asks Glyphry for each shaped
label, then places the outlines along an arc. Copy [copy.json](copy.json)
to `rose.json`. Try **WILD ROSE**, **ШИПОВНИК** and **40** for the count.

```sh
python3 outlines/leaflet/art.py garden/Leaflet.ttf rose.svg --copy rose.json
inkscape rose.svg --export-width=2000 --export-type=png
```

Increase `radius` to flatten the curve. Set `width` and `maxEm`
on the 1000 × 1320 illustration grid. Tracking uses font units per
1000 em. This change affects the labels. To replace the poppies,
edit a copy of the illustration. Keep that master and bring in new
lettering groups as needed.

## Return to a drawing

Copy `garden/art/0050.svg` to `sprout.svg`. Redraw the sprout as
part of the compound path. Keep the width and viewBox. The key below
is a Latin P followed by Cyrillic Р.

```sh
glyphry propose garden PР sprout.svg > sprout.patch
glyphry preview garden sprout.patch 'POPPIES РОЗЫ' review.svg
glyphry preview garden sprout.patch --fonts trial
python3 outlines/leaflet/art.py trial/Leaflet.ttf proposed.svg
```

Inspect the review and packet before running
`glyphry apply garden sprout.patch`. To see how the original drawing
survived a later change to **OО**, run the [replay](replay.py).

```sh
python3 -B outlines/leaflet/replay.py field-notes
cmp field-notes/Packet.svg packet.svg
cmp field-notes/Alphabet.svg alphabet.svg
```

Add `--png` to the replay for Inkscape proofs. The replay starts from
the [original cuts](design/letters.py), installs the [manual PР](design/P-hand.svg),
rejects two earlier proposals and reopens the [OО](design/O-recut.svg)
counters. Both revisions preserve 11 shaped samples. It compares every
source file with the accepted project and verifies the artwork contains
only vector shapes. [Try two more visits in the game](../../arcade/nectar/#check-a-new-cut-in-play).
