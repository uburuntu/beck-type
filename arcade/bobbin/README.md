# Bobbin

A little river puzzle in English and Russian. The beaver has a spool of red thread. Help wind it around every wooden bobbin and spell the word above the water.

[![Bobbin in English](proof/title-en.png)](../../outlines/bobbin/)

[Russian title](proof/title-ru-phone.png) · [Puzzle nine](proof/play-en.png) · [Last puzzle in Russian](proof/play-ru-phone.png)

## Play offline

Open the built HTML file in a modern browser. It has the artwork, typeface, puzzles and controls inside. There are no requests to a server. Keep the draft private. The original font notice appears in the file metadata and under **Alder Bark** on the level map.

Use the globe to switch between English and Russian, then press **PLAY** or **ИГРАТЬ**.

* The first letter is already wound. Tap the next spool or drag the thread. Travel one step at a time along the dotted lines. The arrowheads point to possible moves.
* Wind each spool once, including the plain ones. Collect the letters in order and finish at the heart. A small underline marks the next letter. The two middle Bs in BOBBIN can be collected in either order.
* Tap an earlier red spool to wind back. The curved arrow undoes one step. The circular arrow restarts the board. The light bulb shows a next move or the nearest place to wind back to.
* The map button shows the level number. Open it to choose any of twelve levels. Hearts mark completed levels. The house returns to the title.

| Keyboard | Action |
|---|---|
| Arrow keys | Move one spool |
| Backspace or Z | Undo |
| R | Restart |
| H | Hint |
| Enter or Space | Play, continue or press the focused control |
| Tab or Shift+Tab | Move focus |
| Escape | Close the map or return to the title |

The page honors reduced motion. Where browser storage is available, it saves the language, level number and completed levels on the device. The current thread is kept only while a level is open. File viewers that disable storage can still play through the entire game.

## Build

[Install Glyphry](../../README.md#develop-glyphry) and start in the repository root.
The [lettering replay](../../outlines/bobbin/) makes the SVG screens and supplies
the font and its notice. Pass its output directory to the game builder.

```sh
python3 -B outlines/bobbin/replay.py river-study
python3 -B arcade/bobbin/build.py river-study Bobbin.html
```

For the optional browser checks use system Python with Playwright installed and Chromium on PATH. The checks load the HTML into an offline browser and exercise the actual controls, both languages and every level. Omit the final argument to skip creating PNGs.

```sh
python3 -B arcade/bobbin/verify.py Bobbin.html proofs
```

## Edit

* `build.py` reads the two trusted screens made by the lettering replay. It separates the sky, hills, water, bank and swimmer and includes the shared art once. Keep their SVG groups and identifiers intact when revising the artwork. The title and play plaque use the replay's exact placed outlines. The board and goal spell words with the embedded TTF. General instructions and numbers use the system UI font.
* `puzzles.js` defines each level as an English word, a Russian word and a grid. The two words must have the same length. Separate rows with spaces. Use one digit per letter position, `o` for a plain spool and `.` for water. Put `1` in the upper right at the end of the beaver's thread. The last digit earns the heart. For example, `o21 3..` spells BOB or БОБ by moving left, left, down. Keep the grids small. The hint search tries all legal continuations of a tangled route.
* `verify.py` has independent solution strings for replay. Update them when changing levels. Check the font repertoire before adding new words.
* `carvings.svg` holds the new wooden pieces, thread details, controls, fish and wink. `scene.js` places the scenery and routes the strand from the beaver. `river.js` handles the two languages, moves, hints and input. `game.html` and `river.css` contain the page and its styling.

The bundled Alder Bark face carries the lettering project's private-draft notice. Keep its original `RIGHTS.txt` with the font.
