# Apple Run in Chromium

Serve the project with `python3 -m http.server 8080 --bind 127.0.0.1 -d arcade`
and open [the game](http://127.0.0.1:8080/). Try the arrow keys or hold
the screen buttons after choosing Play. Each apple adds ten. Pause to
compare the exclamation point in the Russian prompt. The two Pip entries
use distinct CSS families so both builds can be seen without installing
either. Select Pixelify Sans to see the unmodified input.

| Face | 16 px | 32 px |
| --- | --- | --- |
| Pip Orchard | [1×](pip-16.png) | [2×](pip-32.png) |
| Pip Orchard with the hand edit and seeded zero | [1×](revised-16.png) | [2×](revised-32.png) |
| Port Picnic | [1×](port-16.png) | [2×](port-32.png) |

The sizes above apply to the player, score, prompt and test lines. The
title is twice as large in these captures. The scene has a 320 × 144 grid
scaled three times. Chromium on Linux at DPR 1 drew the live text in the DOM.

## What to look for

The dark diagonal joins of Pip's Ж almost touch at 16 px. Its heavier
stems hold up well in the bright scene. The berries over ё and the breve
over й clear their letters, and Щ fits its tail below the line. At 32 px
there's more room to see the offset shoulders of the original O. I'd keep
the seeded zero for short identifiers where a round 0 sits next to О.
Port Picnic's open, thinner letters work better at 32 px. The contrast
between 0 and O is weak and the long bilingual score label wraps onto
another line at that size. Allow the wrap in menus.

The score has six centered 0.75 em slots. In [the measurements](report.json)
each score maps to a pair of inset distances in pixels from the left and
right edges of its field to the first and last bright ink. Both faces keep
their edges fixed for all four samples. Centering Port’s narrow 1 in
every slot initially left up to three extra pixels at the edges.
Apple Run now offsets an outer 1 toward its field edge by one or two
pixels at 16 px and three at 32 px. These offsets were measured in
Chromium at DPR 1. Check them again in other renderers.

## Replay

With system Chromium or Playwright Chromium installed, run from the repo root.

```sh
uv run --with playwright --with pillow python arcade/browser.py --output /tmp/apple-run
```

The script serves disposable copies on loopback. It checks the selected
fonts using Chrome DevTools Protocol, compares precomposed and decomposed
names as pixels while retaining both input strings, probes the alphabet in
short runs, tests long-name truncation and plays one catch. A damaged copy
of Port Picnic loses П and needs one fallback in Олег и Паша. The original
Pixelify Sans input needs two. Both candidates cover that phrase and both
need a fallback for Ә in Әлия. The fallback font itself varies by system.
These results cover this browser configuration and the tested strings.

## Exact grid check

[Raster comparison](raster.json) covers all 168 characters in both
Pip exports. At aligned origins in FreeType 2.14.3 and a Chromium 156
canvas at DPR 1, all 1,344 masks at 16 and 32 px matched the source
cells exactly, including blank margins, accents and descenders. All
advances matched. At 20 px a cell spans 1.25 pixels. All 167 inked
characters picked up partially covered pixels in both renderers. Keep
the effective size an integer multiple of 16 for a crisp edge.
Port Picnic has a different design grid and is outside this comparison.

Run `python3 arcade/raster.py` with Pillow and Playwright installed.
Each glyph is drawn separately, so this catches outline and bearing
errors independently from the game shaping and fallback checks.

When diagonal pixels meet, even the boundary of a hole can touch the
outer edge. The [grid compiler](../../crates/glyphry/src/grid.rs) splits
loops at that shared corner. Its test checks simple paths, turns and
the winding at every cell of all 65,536 four-by-four patterns.
Pip Orchard’s `@` and Jetty Signal’s `9` both exercise this case.
Separate contours may still touch at a point.

## Put two SVG proofs on one page

The proof command derives each fragment ID from the shaped drawing.
Run `python3 arcade/proof_test.py` with Chromium and Playwright to
compare Shout and Crest Kiln before and after. Each inline SVG matches
its standalone rendering, in either order. Giving both graphics a
shared ID deliberately reproduces the original false match.

## Take the game offline

Run `python3 arcade/standalone.py Apple-Run.html` to embed the four
font files, notices, game and stylesheet into one private proof. Keep
it local while the original font's terms are pending. The [offline
check](../offline_test.py) decodes every font and checks both notices,
phone layout and real font selection with networking disabled.
