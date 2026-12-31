# Beacon Bay · Бухта огней

![Otto the otter on the pier with the nine-item satchel](proof/satchel-2x.png)

Help Otto light the lighthouse before the little ferry comes in. Pick something
to grow, choose a drink and follow Otto's clues. Each plant and drink pair
gives the beacon a different light. Can you find all six in one sitting?

**Private design draft.** Keep [the draft notice](../seed/RIGHTS.txt) with
Mallow Cache. Ownership and distribution rights remain unverified. Keep
[the full OFL notice](../port/OFL.txt) with Port Picnic. This local
Glyphry adaptation of Pixelify Sans by Stefie Justprince adds Cyrillic О
and П. Copyright 2021 The Pixelify Sans Project Authors.

## Play

From the repository root with Glyphry and Godot 4.7.2 on PATH,
build the [night inventory](../seed/night/) and stage it for Godot.

```sh
python3 -B arcade/seed/night/build.py moonrise
sh arcade/beacon/stage.sh moonrise/pocket arcade/port
cd arcade/beacon
```

If you already have a staged project, start here in the game folder.

```sh
godot --audio-driver Dummy
```

Click a tile to use it. With a keyboard or controller, the gold outline shows
which item you will use. A check mark records a choice. A wrong guess costs
nothing. The five lights above the dialogue track progress. The collection
lasts until you quit. There is no network, audio or saved game.

| Action | Keyboard | Gamepad |
| --- | --- | --- |
| Move | Arrows or WASD | D-pad or left stick |
| Use or play again | Enter or Space | A |
| Undo one step | U or Backspace | B |
| English / Русский | L | X |

The default 1280 × 720 window doubles each pixel. Add `--resolution 640x360`
to play at native size. Staging copies the TTFs, named map and notices.
The game loads raw bytes directly from `fonts/`. A packaged export needs to
include these files explicitly. Only running from source was tested.

## Refresh the symbols

Keep the editable Glyphry project and its layered SVGs. This game uses the
accepted TTF and the JSON from `glyphry icons`. Run this after editing the
accepted project, passing the directory containing MallowCache.ttf and
the one containing PortPicnic.ttf plus OFL.txt.

```sh
sh stage.sh "$MALLOW_PROJECT" "$PORT_PICNIC_PROJECT"
godot --headless -- --check
```

The staging script checks the TTF against the digest in the map. In
[game.gd](game.gd), `ITEMS` controls layout by stable name. English labels
come from the named data. Edit `LABELS_RU` for Russian. Keep the click targets
and progression rules tied to names even when reordering the grid. The
lighthouse, otter and scenery are original pixel drawings in [bay.gd](bay.gd).

## Check the game and a second edit

With a graphical display, run

```sh
godot --audio-driver Dummy -- --check --proof
python3 redraw.py "$MALLOW_PROJECT"
```

The first command exercises both languages on every route and saves the
[opening](proof/satchel.png), [Russian lantern choice](proof/beacon-ru.png)
and [homecoming](proof/home.png). The headless check skips rendering. Input
events go through the viewport. Tests include a rejected item, undo, wrap,
gamepad stick and button actions, language changes and replay. No physical
controller or OS keyboard layout was tested.

The second command needs Python 3 with Pillow and `glyphry` on PATH.
It looks up the lantern by name, exports a page with `glyphry redraw`,
changes its white star to a heart in a temporary directory, then runs
`glyphry propose DIR @lantern`, `glyphry preview --fonts` and `glyphry icons` on
that proposal. No edit is applied. [The proposed lantern](proof/heart.png)
changed 53 pixels at x 563–575 and y 233–246 in the game. All other scene
pixels matched. The checker rejects an empty change, a changed name map
or a difference outside the lantern. It expects the supplied nine-item
design with a single white cutout in the lantern.

To check integer scaling, use a dedicated empty X11 display of at least
1280 × 720. This command reads screen 0 and saves the game window crop
only if every pixel matches a nearest-neighbor 2× viewport.

```sh
godot --audio-driver Dummy -- --check --proof --screen
```

On Godot 4.7.2 Compatibility with Mesa 25.0.7 llvmpipe, the built-in
ICU / HarfBuzz / Graphite text server shaped all nine symbols in Mallow
Cache. Each cell contained 304–452 pixels in its assigned ink color.
The 92 distinct UI strings and layout combinations fit in Port Picnic.
Both faces have system fallback disabled and no fallback faces. The
checker verifies shaped font IDs, glyph indices and widths.

One detail matters for grid layout. All symbols advance 840 units per
1,000-unit em. At 40 px each measures 34 px in isolation. In one line,
Godot distributes rounding across the run, giving 302 px for all nine.
The game centers each glyph independently. At 50 px a nine-symbol line
measures exactly 378 px.
