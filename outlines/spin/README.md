# The dancing T

[Spin Star](../../arcade/spin/) puts VOLT! and ВОЛЬТ! on one screen.
Select the drawing for both T forms with Latin T followed by Cyrillic Т.
The accepted [project](project/) still has the straight stem, so you can
try each new drawing from the same starting point.

```sh
cd outlines/spin
glyphry propose project TТ remix.svg > wide.json
glyphry clearance project wide.json --samples labels.json --proof wide.svg
glyphry propose project TТ kick.svg > step.json
glyphry clearance project step.json --samples labels.json --proof step.svg
glyphry preview project step.json --fonts candidate
```

![The wide foot creates two contacts and keeps every score digit still](contact.svg)

The letters in both pairs have bounding boxes that overlap by 150
units even with clear space between the outlines. The new foot touches
the edge of L and just the corner of Ь. Neither advance changes. Even
`compare-text` on both titles sees identical positioning.

![The right-facing shoe keeps the 50-unit gaps in both titles](clear.svg)

The [right step](kick.svg) leaves 50 units in both pairs and a minimum
of 100 units between the tested digits. The six-digit score still
advances 4,200 units. [Build the game](../../arcade/spin/build.py) to
verify both proposals and play the second one.

For an independent measurement, the first agent compared horizontal
ink runs in the stepped outlines. A returning agent chose the same
drawing from the two proposals. These are synthetic trials. The
[original face](project/RIGHTS.txt) remains a private draft.
