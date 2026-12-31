# Pocket Parade

[![Puffin Pocket spring edition with a puffin and six friends](Pocket-Parade.png)](Pocket-Parade.png)

A spring roster for [Puffin Pocket](../../arcade/puffin/). A flower
replaces the shared button, while the independent star on j stays in
place. Latin i and Ukrainian і now share a single drawing. Three new
panels add Ґ, Є and Ї. Only three of the [seven names](names.json)
worked in the first edition. All seven work in the revised proof.

Run from the repository root with Glyphry on PATH. Start with a fresh
[Puffin handoff](../../arcade/karpaty/#rebuild-from-one-file).

```sh
python3 -B outlines/spring/replay.py Puffin.html parade
```

Compare the labels in `parade/review.html` and open
`parade/Pocket-Parade.svg` for the full-size illustration.
[Poster](poster.py) uses the compiled letter paths and their actual
positions. The replay checks four additions, ten redraws, 148 unchanged
characters, 304 original pairs and the byte-identical restored source.
Keep `parade/Puffin-Spring.html` for another edit. This is a private
design draft with [unconfirmed distribution rights](RIGHTS.txt).
