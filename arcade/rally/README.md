# Berry Rally · Пит-стоп / Pit Stop

![A puppy in kart seven waits for the pit timer to reach 05.00 on lap two.](desktop.png)

Stop the clock at **05.00**. A perfect lap earns 5,000 points. How close
can you get to 15,000 in three laps?

With Glyphry installed and the project environment active, run this from
the repository root. Pick a fresh filename.

```sh
python3 arcade/rally/build.py rally.html
```

Open `rally.html` offline. Tap **ГАЗ** or **GO** to start, then **СТОП** or
**STOP** as the gauge reaches the white marker. Press **Space** for the same
control. Each lap times out at six seconds. After lap three, use **СНОВА**
or **RESET** to play again.

Switch languages with **L** or the top-right button, even during a lap.
On a [phone](phone.png), turn the screen upright for a larger clock and
a full-width pedal.

## Two cuts, one dashboard

The [family source](fonts/family.json) has 76 characters in each style.
Regular draws the timing board. Find the little wheel hub inside its zero.
Italic draws the pit sign, boost label, action button and long-legged 7 on
the kart. The slanted capitals step forward one cell for every three rows.
Look closely at И and Й for hand-adjusted diagonal strokes.

Italic matches Regular’s advances. At 16 px, **ПИТ-СТОП** takes 60 pixels
in either style. Its italic ink reaches one pixel further right, so the
sign has room beyond the advance. The score uses six fixed advances to
keep the other digits still when a 1 rolls by.

[build.py](build.py) builds a temporary copy of the family with Glyphry.
It embeds the exported CSS, both TTFs, the notice, the [pixel art](scene.js)
and the [game](race.js) in one HTML file. For a local debug build, append
`--binary target/debug/glyphry` to the build command.

## Redraw the sign and kart

The [style rules](cuts.json) name 56 drawings that follow Regular.
Nine independent Italic shapes include **7** and **T**. Eleven Cyrillic
letters link to local Latin drawings in each cut. [Try the three edits](../FAMILIES.md#update-related-styles)
or replay both revisions from the repository root.

```sh
python3 arcade/rally/replay.py --keep rally-edits
```

Compare `mixed.svg` and `reset.svg` inside the new directory. Restoring
the upright T on the second pass leaves the slanted 7 and T intact.
The test checks the raw links too. An independent copy can look
identical until you change the donor.

## Offline check

With Python 3.11+, Playwright and Chromium, run

```sh
python3 arcade/rally/check.py rally.html
```

Add `--screenshots rally-screens` to save both screenshots. Use `--chromium PATH` for a
browser outside your PATH. The check plays three laps on desktop and
phone, switches languages mid-lap, checks the rolling score and resets.
It compares each delivered character’s pixels against its source tile
and measures localized labels, timers and scores in both cuts.

A Codex agent drew the lettering, kart and scenery for this private
trial. The [draft notice](fonts/RIGHTS.txt) makes no ownership or
distribution claims. Verify rights and attribution before sharing.
