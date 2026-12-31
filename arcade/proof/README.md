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
right edges of its field to the first and last bright ink. Pip's edges
stay still for all four samples. Port's narrow 1 leaves up to two extra
pixels at 16 px and three at 32 px. The slot centers and field width stay
fixed. This keeps the digits in their columns without changing the source
advances.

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
