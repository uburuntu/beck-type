# Wren Express

[![A bilingual ticket from Forest to Lake with three drawings of zero at 16 and 32 px](ticket.png)](desktop.png)

The first ticket code, **O0О-700**, starts with Latin O, zero and Cyrillic О.
[Port Picnic](../port/) gives all three the same drawing and a 586-unit
advance. A creator cut a [fine star](signal-1.svg) into zero, checked
the ticket at game size and drew a [fuller star](signal-2.svg) on a
second visit. Both O letters stay hollow.

## Catch the night train

[Install Glyphry](../../README.md#develop-glyphry). From the repository
root, build the page with a new filename and open it offline.

```sh
python3 arcade/wren/build.py Wren-Express.html
```

Tap the ticket matching the clue or press **1**, **2** or **3**.
A rejected ticket is void for this stop. Each correct first try earns
a point. Press **Enter** after a valid punch to advance. Change languages
mid-trip without losing the tickets or the score. **?** opens the rules
and full license. The fifth stop needs a code that reads the same from
both ends. Count both O letters as the same shape.

[![The night train on a landscape phone](landscape.png)](phone.png)

## Rebuild and check

The [builder](build.py) starts in a temporary directory with the static
[Port Picnic TTF](../port/PortPicnic.ttf) and [OFL notice](../port/OFL.txt).
It proposes each SVG separately, compiles a preview and checks that only
zero changes. It compares the accepted TTF with that preview, then reopens
the SVG and checks every byte. The game carries the last font, the
[train illustration](train.svg) and full license in one file.

Try the same flow in [Fathom Flora](../fathom/). Use **Wren Express**
as your new family, substitute `arcade/wren/signal-1.svg` for the lantern
and return to **0** with `arcade/wren/signal-2.svg` on the second visit.
The accepted file will be `WrenExpress.ttf`.

To play through six trips in Chromium with Playwright installed, run

```sh
python3 arcade/wren/check.py Wren-Express.html --screenshots night
```

[The test](check.py) solves each clue from the visible ticket codes.
It checks wrong answers, language changes, locked tickets, held Enter
and replay. It checks the font Chromium used for the code, the notice
and the absence of network requests. The proof images use a fixed
initial shuffle. Real trips reshuffle at each stop.

## Credits

Original Pixelify Sans drawings by Stefie Justprince. Copyright 2021
The Pixelify Sans Project Authors (https://github.com/eifetx/Pixelify-Sans).
Port Picnic supplied Cyrillic О and П. Wren Express changes zero twice.
The font and its revised drawings remain under the
[SIL Open Font License 1.1](../port/OFL.txt). Keep that notice with all
font copies. The illustrated game is a separate original experiment.
