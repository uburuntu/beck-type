# Nightline · N7

[![An evening train crosses the mountains on its way to the observatory](screenshots/nightline-en.png)](screenshots/nightline-en.png)

[Russian phone layout](screenshots/nightline-ru.png) · [Moon Pier at 16 px](screenshots/new-stop-16px.png)

A bright, monochrome wayfinding face for a night tram climbing to an observatory. Seven stops connect the central station to a lunar ferry. Original SVG drawings, a hand-built skyline and two working editions of the font are included.

**Private design draft.** Ownership and permission for distribution have not been established. Keep the generated `RIGHTS.txt` with each font. Confirm the terms before distributing the embedded fonts.

## Ride the line

[Build the demo](#rebuild) first. Open `delivery/index.html` in a modern browser. No server, installation, storage or network connection is needed. Choose any stop to change the boarding pass. Log a visit, switch between English and Russian, and select a symbol to see its name, code and HTML/JS examples. Logged visits last until reload. Move the size slider from 16 to 72 px to compare the two cable cars below the symbols.

For a searchable catalog, open `delivery/first/proof.html` or `delivery/current/proof.html`. Choose an icon by label, name, character or code. Check the same outline on light and dark backgrounds. Copy its character for a game or its code for a drawing list.

## Pass the artwork to another illustrator

Run `glyphry pack delivery/project Nightline.html` after the build.
Open the file to see the named drawings and save the editable project.
[The Last Ferry](../ferry/) starts from this file, redraws the planet
and adds a lighthouse at the next stop.

## Use in a private game build

Use the files in `delivery/`. The standalone demo embeds both font editions. For a separate web app, keep `nightline.css`, `nightline.js`, `Nightline.ttf` and `RIGHTS.txt` together. The CSS looks for the current font relative to itself.

```html
<link rel="stylesheet" href="nightline.css">
<span><i data-nightline="ticket" aria-hidden="true"></i> Ticket</span>
<span><i id="next" class="nightline" aria-hidden="true"></i> Observatory</span>
<script src="nightline.js"></script>
<script>
  document.getElementById("next").textContent = Nightline.symbol("observatory");
</script>
```

For canvas, wait for the font before drawing.

```js
const mark = Nightline.symbol("cable-car");
await document.fonts.load("32px Nightline", mark);
ctx.font = "32px Nightline";
ctx.fillStyle = "#ffe87e";
ctx.fillText(mark, 8, 36);
```

The two drawing lists in [art/first](art/first/icons.json) and [art/current](art/current/icons.json) define names, English labels, and private-use codes. Glyphry builds the index in `delivery/current/icons.json` used by the CSS, JS, and gallery. The gallery also reads [Russian translations](ru.json). A missing JS name throws a `RangeError`. Give a meaningful icon an accessible text label. Leave ordinary prose and emoji in their existing fonts. The face has one blank space plus the twelve private-use characters below. Each symbol advances 880 units on a 1,000-unit em. Set the color in your game. Save the readable name or private-use value on tickets. Glyph IDs and array positions can change between builds.

| Name | Code | Name | Code |
|---|---|---|---|
| ticket | U+E700 | observatory | U+E706 |
| departure | U+E701 | teahouse | U+E707 |
| change-platforms | U+E702 | greenhouse | U+E708 |
| night-tram | U+E703 | planetarium | U+E709 |
| cable-car | U+E704 | north-star | U+E70A |
| stargazing | U+E705 | moon-ferry | U+E70B |

## Rebuild

Use a Glyphry CLI that supports `propose --icons`, `icons --proof` and `redraw @name`. Put it on PATH and activate the Python environment reported ready by `glyphry doctor`. Start in this folder. Choose a new output name each time.

```sh
glyphry doctor
python3 build.py delivery
python3 check_registry.py delivery
```

[build.py](build.py) starts a new, empty outline project. It proposes the first eleven layered drawings, saves an interactive proof, checks the preview, applies the edits and rebuilds. It reopens the cable car by name and checks that the SVG still has its original layers. The second proposal replaces that drawing and adds Moon Ferry. The script compares both fonts and checks the spacing of old tickets. Inspect `delivery/changes.json` and `delivery/positioning.json` for the results. A clean replay should produce an identical output directory.

```sh
python3 build.py replay
diff -qr delivery replay
```

To check the route and both proofs in an offline browser, run this command with a Python interpreter that has Playwright. Supply `--chromium PATH` if Chromium is outside PATH and the Playwright install.

```sh
python3 check_browser.py delivery/index.html screenshots
```

The browser check tests both languages, every stop and symbol, the size controls, rasterized glyphs, and the interactive proof controls from 320 to 1440 px. Screenshots and a machine-readable report go in `screenshots/`.

## Revisit the cabin

Compare the [first cabin](art/first/cable-car.svg), reopened layers in `delivery/first/accepted-cable-car.svg` and [revision](art/current/cable-car.svg). The first hanger was 40 units wide, less than a pixel at 16 px. Two wider windows and a 116-unit hanger keep the new cabin legible. Both cabins use code U+E704, an 880-unit advance and a 59-unit left bearing.

In the current proof choose **Original** and **Proposed** to see the two cabins at the same scale. The `before` value in [the list](art/current/icons.json) identifies the exact approved SVG. If that changes, check the new source with `glyphry redraw` before deciding whether to carry this edit over.

Edit `art/current/cable-car.svg` and rebuild into a fresh folder to replay the revision. Leave `art/first/` intact. Use the same 880 × 800 page, `viewBox="0 -50 880 800"`, baseline y=700 and leftmost ink at x=59. White shapes cut through earlier ink layers.

To try a separate third revision, reopen the accepted cabin from `delivery/project/` instead. Edit `trial.svg` between the first and second commands. The HTML proof embeds the candidate font. The JSON records the names, codes and metrics available for the game.

```sh
glyphry redraw delivery/project @cable-car trial.svg
glyphry propose delivery/project @cable-car trial.svg > trial.patch
glyphry icons delivery/project trial.patch --proof trial.html > trial.json
```

To keep this version for future builds, bring the edited artwork into `art/current/cable-car.svg` and rebuild. Files under `delivery/` are generated outputs.

## Add a destination

1. Add `"harbor": {"code":"U+E70C", "label":"Harbor"}` under `icons` in [art/current/icons.json](art/current/icons.json) and `"harbor":"Гавань"` to [ru.json](ru.json). Reserve the names and codes of all prior icons, even retired ones.
2. Draw `art/current/harbor.svg` beside that list. Use the same page and keep all ink within its side edges.
3. Rebuild. The specimen, gallery, CSS and JS will include the new icon. To add a stop to the tram line, add a bilingual entry to `stations` in [app.html](app.html) and update the endpoints if needed.
4. Before adopting the new build, compare it to the last accepted font. Save `{"added":["\ue70c"]}` in `expected.json` for this example and run `glyphry compare delivery/Nightline.ttf replay/Nightline.ttf expected.json`. Keep the previous build and extend the compatibility check in [check_registry.py](check_registry.py) as you accept new icons.
