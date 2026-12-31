# Sunwheel

[![Roller Daze flyer with a winged skate](Roller-Daze.png)](art/skate.svg)

The four-point stars in the headline started as round rivets. Find the
one circular rivet left in **L**. The [master](original/Sunwheel-shine.svg)
uses an extra copy of that part while fourteen other letters pick up the
new star. The [skating game](../../arcade/rink/) uses a separate, [hand-drawn 7](original/seven.svg).

## From one sheet to the rink

With [Glyphry installed](../../README.md#develop-glyphry) and the pinned
FontTools and uharfbuzz available, run from the repository root.

```sh
python3 -B outlines/sunwheel/replay.py studio
```

Open **studio/Roller-Daze.html** for the flyer or **studio/Sunwheel.html**
for the live jam clock. **studio/03-shine.html** compares the original
round rivets with the stars. Filter by **hub** to inspect the affected
letters. Choose **Hand edits** to see how the 7 survived.

[![The original and proposed sevens match in the hand edits filter](seven.png)](original/seven.svg)

The independent creator trial used a page splitter, an inventory of SVG
references and a script to protect local edits. The [replay](replay.py)
submits the original and revised sheets directly to Glyphry. The three
compiled fonts must match the creator’s originals.

1. **01-base** starts with the [200-unit sheet](original/Sunwheel.svg).
   The baseline is at 140. Each 130-unit digit becomes 650 units in the
   font. The board and group translations are layout guides.
2. **02-fitted** adds [41 pair adjustments](original/kern.json) and the
   crossbar on 7. That change lives on the project page. The old digit
   remains on the sheet.
3. **03-shine** changes the hub. It keeps the crossbar and all spacing.
   [The checks](verify.py) read the actual outlines, compare five tables,
   shape all 10,000 four-digit scores and 6,000 clock readings in both
   revisions and check each [sample](original/labels.json).

![The two styles of rivet, full alphabet, figures and working scoreboard](Sunwheel.png)

For an offline browser check with Playwright and Chromium, run

```sh
python3 -B outlines/check_sheet.py studio/01-base.html studio/03-shine.html
python3 -B outlines/sunwheel/render.py studio
```

The flyer advertises a fictional event. The original lettering, skate and
poster artwork were made for this agent trial. Keep the fonts and generated
documents private with RIGHTS.txt while ownership and distribution terms
are pending.
