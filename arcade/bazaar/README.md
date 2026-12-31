# Moon Bazaar

![A night stall offers red and blue potions for 30 and 70 coins.](bazaar.png)

Build a single local game page from [Pip Orchard](../pip/) and two saved
Glyphry Studio patches. From the repository root with Glyphry and its
Python dependencies on PATH, choose a new output filename.

```sh
python3 arcade/bazaar/build.py moon.html
```

Open the file offline. Pick a potion with the arrow keys, press Enter to
buy and R to reset. On touch screens tap a bottle or its price, then Buy.
The page embeds the revised TTF and the complete proposed Pip Orchard
notice. This is a local draft. Confirm rights, attribution and license
terms before distribution.

## What to look for

- [group.patch](group.patch) adds the crescent and coin. The O in MOON and
  Cyrillic О in МООН share a tilted opening. Both letters follow one drawing.
- A hand edit inserts the [seeded zero](../pip/alt.json) into both prices.
- [refine.patch](refine.patch), drawn against the first export, fills two
  corners in O. The seed and Cyrillic link must survive.

The build checks previews, exact drawing and spacing changes, shaped
samples and a repeat export in a temporary project. Both scripts accept
`--binary path/to/glyphry`. To check the actual rendered pixels and try
keyboard and touch purchases, use Python with Playwright and Chromium.

```sh
python3 arcade/bazaar/test_browser.py
```

Use `--chromium PATH` to select a browser or `--screenshot FILE.png` to
capture a 960 × 540 view. A Codex agent drew these icons and the original
[shop scene](shop.html.in). The labels are synthetic.
