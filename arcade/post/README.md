# Pine Post · Почта

![A fox holds Pip Willow’s letter outside the woodland post office.](desktop.png)

Help the fox deliver twelve pieces of mail. Pick the route that matches
both the road and the house number. On the first card, **Moss Lane 2**
belongs on route **2**, which covers **Moss Lane 1 - 10**. Get it right on
the first try to earn a star. A miss gives a hint and leaves
the letter in play.

Tap or click a route, press **1**, **2** or **3**, or use the arrow keys
and **Enter**. Press **L** or use the language button to switch between
English and Russian without losing your place.
After the last delivery, press **R** or choose **Play again** to shuffle
the recipients and assign new addresses. The game respects reduced motion
preferences.

## Build an offline game

From the repository root, with Glyphry installed and the project’s pinned
Python environment active, choose a new filename.

```sh
python3 arcade/post/build.py pine-post.html
```

For a local Rust build, append `--binary target/debug/glyphry`. Open
`pine-post.html` in a browser. It contains the artwork, game, family
stylesheet, both TrueType files and the draft rights notice. The builder
leaves existing pages untouched.

## Try a type change

[Sprigpost](fonts/family.json) has 141 characters per style, including
both cases of the Russian alphabet and tabular digits. Regular sets the
address. Bold sets the recipient, counter and road names. Wide layouts
put the number range on its own line in Regular. The [portrait
layout](phone.png) uses Bold for the range beside the road.

On a working copy, try changing row four of Bold **P** from
`#####..` to `####...`. Include the linked Cyrillic **Р** as
`"Р": "P"` alongside the sixteen rows for **P** in the Bold proposal.
Build to a second filename and compare **PINE POST**, **Pip Willow**
and **РУС**. The Regular address and both counters should stay put.

Each build copies just `project.json`, `family.json` and `RIGHTS.txt`
from [fonts](fonts/) to a temporary directory. It runs `glyphry build`
there and embeds the fonts from the returned directory. This keeps old
exports out of the game and leaves your drawings in place.

## Check a round

With Python Playwright and Chromium available, run the following from
the repository root. Add `--chromium /usr/bin/chromium` for a system
browser.

```sh
python3 arcade/post/check.py pine-post.html --screenshots post-screens
```

The check serves only the page on loopback, then takes the browser
offline. It solves two rounds from the visible addresses, checks scores
of 11 and 12, and exercises touch, keyboard, retries, replay and both
languages. It checks the actual fonts used in desktop and phone layouts,
stable counter widths and the fit of labels and controls. Omit
`--screenshots post-screens` to skip the captures.

The characters, addresses and [woodland scene](forest.js) were made for
this private trial. See [the draft rights record](fonts/RIGHTS.txt)
before distributing any build.
