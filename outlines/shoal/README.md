# Shoal

An original bilingual display face for a pocket tide register. Keep the long straight sides of engraved harbour lettering, but put more ink across the horizontal curves. Use the sloping entry on ascending stems. Draw it into the contours. Differentiate the figures at 16 px. All copy and data are synthetic. This is a private working draft.

## Replay from a clean directory

Use a compatible Glyphry CLI on PATH with its pinned compiler. For the measurements, also install freetype-py 2.5.1, FontTools 4.61.1 and uharfbuzz 0.55.0 in the test environment. From the repository root, choose a new output directory.

```sh
python3 -B outlines/shoal/replay.py /tmp/shoal
```

The [master](art.svg) keeps the complete paths in each letter's local coordinates, including 17 named definitions. Use `glyphry board` for the contact sheet. The [zero](diamond.svg) is a separate hand edit. The replay leaves the four editable projects, comparison proofs, en.html and ru.html for fresh reading trials, measurements.json and two private kits in the output directory.

## What the first proof missed

One agent built this outside the checkout with the [local wheel](../../DISTRIBUTION.md#private-wheel-trial). The first 18 characters and four lines took about 43 seconds from a prepared brief with the tools installed. Four further proofs extended the capitals and both lowercase sets. The first whole sheet took roughly five minutes. All 130 panels and 12 figure samples rendered, with no lint warnings. Two ad hoc inspection commands assumed the wrong JSON fields. Neither cost a rerender. The drawing script assembled literal paths into the editable master. No build or screenshot helper was needed for that loop.

At 16, 24 and 44 px, Cyrillic З and [the first 3](three.path) looked too similar together. The second drawing gives 3 a flat top and diagonal entry. FreeType coverage intersection divided by union at the best horizontal alignment within four pixels fell from 0.81 to 0.71, 0.82 to 0.70 and 0.95 to 0.72 respectively. This measures ink overlap. Testing transcription with readers is still necessary.

## Space the register

The first all-pair scan caught 401 gaps below 44 units. Fitting both sides to a 108-unit optical target left 248. Reserving at least 22 units at each automatic edge left 16. Every one involved the fixed slash. Expanding those margins to 24 cleared the scan across 15,337 pairs. This still left wide triangles between opposing diagonals.

The next pass compared identical contours and advances over 100 new [English](en.txt) and 100 new [Russian](ru.txt) words, with 1,098 adjacent pairs. [The manual decisions](pairs.json) were frozen before running either automatic all-pair pass. Hand tuning removed three reductions that failed clearance and closed gaps in VA and ТА. Both automatic passes used a minimum of 44 and the default 22-unit change threshold. HarfBuzz independently checked each word advance.

| Treatment | Adjustments | Median gap | Under 55 | Over 150 |
|---|---:|---:|---:|---:|
| Fitted bearings | 0 | 86.1 | 32 | 33 |
| Hand tuned | 86 | 86.0 | 33 | 0 |
| Optical | 1,791 | 80.0 | 113 | 0 |
| Nearest distance | 6,471 | 44.0 | 1,073 | 0 |

One creator inspected 12 shuffled examples in each language at 18 and 38 px in Chromium. The same creator had made the drawings and knew the four approaches. The browser arranged the sample groups in three columns for inspection. Of 24 examples, two had no choice recorded. Eleven choices went to a layout shared by several treatments. Among single-treatment choices seven were manual, three optical and one initial. Examples favouring the manual pass included Towpath, TANKER, Грот and ВЫСОТА. Use the hand-tuned cut for now. These observations are separate from independent reader or native review.

## Change a shared opening

The creator reopened Shoal.html and replaced the [ebb path](ebb.path) to open the lower aperture in e, е and ё. The [check plan](revision.json) permits only these redraws. All 147 other mappings, 86 adjustments, ten 526-unit advances, the exact independent zero and placement of 218 labels must survive. The new kit must rebuild the same revised TTF. Allow the master digest to change and verify it against the correct sheet on each side.

Next hand the kit to another creator without the generator or prior discussion. Ask them to preserve the zero and prominent words and make a second change. The first replay tests the installed workflow and protected state only.

## Read the register

After the replay, build a private, self-contained comparison and open `/tmp/shoal/register.html`. Switch the language, day and event, then toggle the original and revised openings while reading the same numbers. All observations are fictional. Never use this for navigation.

```sh
python3 -B outlines/shoal/register.py /tmp/shoal
python3 -B outlines/shoal/check_register.py /tmp/shoal
```

The second command uses Playwright and Chromium. It exercises all 28 events in each language at 320, 360, 621, 768 and 1,100 CSS pixels in both cuts. The times, signed levels and chart labels must agree. Text must stay in place and the enlarged openings must change visibly. Check the actual platform fonts at the narrowest width, including buttons. Chromium used only Shoal. Printing an English and a Russian day locally produced one A4 page each with Shoal embedded.

Initially a negative reading at 16 px used 50 pixels and a positive reading used 51. The signs and digits all have the same 526-unit advance. The button style had reset text rendering. Explicitly inheriting geometric precision gave equal widths for all 28 values in each language. A font-only width check would have missed the problem.

## Move a path in Inkscape

The starting master opens with every drawing stacked at the origin. The replay now arranges the 130 groups in grid.svg and proves its unchanged TTF before editing the shared opening. To try another revision in a disposable project after the replay, install Inkscape 1.4 and run the following command once.

```sh
python3 -B outlines/shoal/editor.py /tmp/shoal
```

This [editor test](editor.py) opens an arranged master, exports Plain SVG and checks the unchanged font. It asks Inkscape to translate one path one pixel to the right inside the shared H and Н group. The left bearings should move from 54 to 62 with both advances still at 546. Check all 148 other mappings and the hand-drawn zero.

## See the strokes that differ

After the replay, use `python3 -B outlines/shoal/lookalikes.py /tmp/shoal` with Playwright and Chromium. It builds private overlays for the rounded 3, the initial redraw and the revised kit. Try pair 1 in rounded.html and recipient.html at 44 px. Turn off alignment to compare their original bearings. Pair 13 (Ш and Щ) shares the entire left side by design. Pair 14 (р and p) has identical pixels at all three sizes.

The [19 chosen pairs](lookalikes.json) include individual characters, sequences and names. The rounded 3 and З share 95.5% of their coverage on average across four origins at 44 px. This falls to 72.0% immediately after the redraw and 71.3% in the final fitted version. At the common origin, allowing horizontal alignment, the Rust and FreeType measurements for that pair agree within three percentage points on each of three versions at 16, 24 and 44 px. Even the least favourable of the four sampled positions separates 3 and З more after the redraw than before it. The figure's original top contour is almost invisible in the overlap view. The new flat top and diagonal are visible in blue.

The participant still needs to read unfamiliar examples in context. Compare `3оя` and `Зоя` as well as `3` and `З`. A one-unit difference in advance can reposition the rest of a word. Shared letters in the remainder can also overwhelm a local distinction.
