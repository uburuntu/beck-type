# The Last Ferry

[![Pip waits under the moon for the ferry to the lighthouse](proof/trip-1-en.png)](proof/trip-1-en.png)

[French phone layout](proof/phone-1-fr.png) · [Compare the two planets at 16 px](proof/optical.png)

Pip has three tickets and one ferry to catch. Follow the gold paths,
stamp the three symbols in order and board the boat. A stop may be
visited once. Choose **Undo** to retrace a step and **Hint** to reveal
one move towards a solution. **EN** and **FR** preserve the route.

## Start with a single file

[Install Glyphry](../../README.md#develop-glyphry). The first two commands
make the file the next illustrator receives. For a private revision,
keep the new folder separate from the [tram project](../nightline/).

```sh
python3 -B arcade/nightline/build.py tram
glyphry pack tram/project Nightline.html
python3 -B arcade/ferry/build.py Nightline.html harbor
```

Open **harbor/Last-Ferry.html** to play with a pointer, touch or Tab
and Enter. **harbor/proof/comparison.html** compares the original and
revised symbols. **harbor/Ferry.html** carries the next editable edition.
The [notice](RIGHTS.txt) travels inside each file. Keep these drafts
private until rights are confirmed.

## A clearer planet at 16 px

[![Two sizes of the orbit and a new striped beacon](proof/optical.png)](proof/optical.png)

The original [planetarium](../nightline/art/first/planetarium.svg)
had two stars. The [new planet](edits/planetarium.svg) opens a gap above
the orbit. The bearing moves from 25 to 18 units. Its code stays U+E709.
The [lighthouse](edits/harbor-light.svg) uses U+E70C. All 13 symbols
advance 880 units, or 14.08 pixels at 16 px.

[The replay](build.py) checks the original named drawings against
[the request](edits/list.json), embeds the trial font and checks the
accepted game against that preview byte for byte. After a second
handoff, it compares the key map, TTF, notice and both layered SVGs.

To revise the layout, change [the routes](src/routes.json). The
[independent solver](solutions.py) finds 12, 4 and 1 winning routes.
With Playwright and Chromium installed, play through all three tickets
in both languages, inspect the actual 16 px rendering and capture proofs.

```sh
python3 -B arcade/ferry/verify.py harbor
```
