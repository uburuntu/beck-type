# Cotyl Seed Exchange

Two fresh agents used private installed copies of Glyphry outside the checkout. The first drew a bilingual seed packet face, illustrations and a six-lot ledger. The second got just the editable HTML, an installed tool, the skill and a request for a sharper wedge on the shared lower stem. Neither saw the other conversation. Both used the same agent platform and Linux environment. This tests continuity, not independent human preference or discovery on another platform.

## Reproduce both deliveries

Use an installed CLI with the [typography job](../../.github/workflows/glyphry.yml) dependencies, including the Chromium headless shell. Use a fresh destination.

```sh
python3 -B outlines/cotyl/replay.py /tmp/cotyl
python3 -B outlines/cotyl/browser.py /tmp/cotyl
python3 -B outlines/cotyl/spacing.py /tmp/cotyl
```

Open `Initial/Exchange.html` and `Recipient/Exchange.html` offline. Inspect the foot on the Russian cultivar name and the number sign. Compare `Early.html` with `Revision.html` at 4×, then at 22 and 50 px. Search for U+0048 and U+0030 in All characters. Try changing the drawing in a new copy of `Revised.html` with [unpack](../#hand-off-an-outline). Keep the independent zero. The packet and type are original synthetic studies. Retain the private draft notice. No release or rights determination is implied.

## What the designers did

| Event | First designer | Second designer |
|---|---|---|
| First picture | 54 s, four of five labels complete | 34 s for the baseline, 59 s for the first wedge |
| Full export | 6 min 50 s, still a plain zero | Accepted drawing proof at 3 min 26 s |
| Editable kit verified | 10 min 35 s | 3 min 58 s |
| Layout | Packet and ledger by 14 min 44 s | Paired browser sample by 5 min 8 s |
| Final checks | 20 min 43 s | 5 min 54 s |

Times start with the skill and CLI already present. The first designer used a local wheel at dda197b. The second used a later build with the independent-page warning on master export. The new revision overlay and ink check came **after** both trials. The executable replay starts with the first designer’s final layered master, custom spacing and separate seed stamp. It reproduces both original TTF digests. It skips the exploratory drawing passes.

The first picture missed d even though the drawings compiled. The artist fixed a projecting N and П after inspecting silhouette diagnostics, a double-translated arm in ж and a collapsed union in ю. They selected 797 pairs after inspecting 3,171 optical suggestions and writing their own filter. Their eight visual choices compared some different drawings and came from the artist. Keep these separate from a controlled spacing comparison.

The recipient wrote helpers to enumerate affected groups, compare variants, test bounds with FontTools and check browser labels. The first wedge in [early.svg](early.svg) passed all original metric, mapping and position checks. The rightmost point of H moved by 0.97 unit. This happened because the old maximum was **inside** a quadratic whose control point extended farther right. The [accepted cut](heel.svg) reversed the x coordinates on the return curve and retained the extremum. Both cuts pass a stored-box comparison. The first changes 25 actual ink boxes. The second changes none.

## What survives

- The [expected set](revision.json) was fixed from the incoming sheet before the recipient started. There are 59 uses of the heel across 47 groups. Exactly 53 mappings change, including №. All 111 others stay fixed. The seed SVG, 610-unit figures, 797 pairs and GPOS bytes survive a second handoff.
- [Replay](replay.py) compares the Glyphry result with an independent FontTools BoundsPen scan. It checks 34 creator controls, 11 recipient labels and 200 further words withheld from both agents. The word lists exclude individual words from the fitting sample and both sets of controls. The 19,705 same-script and neutral pairs all meet the 40-unit clearance target on both exports. Mixed-script letter pairs are outside that scan.
- [Browser checks](browser.py) verify the custom font, figure columns, both review pages and all 71 text ranges at 390, 928 and 1260 CSS px. No new wrapping or clipping appeared. With the packet’s original CSS, 4, 24 and 18 ranges changed x or width in Linux Chromium. The largest width changes were 3, 2 and 1 px. Disabling font hinting removed the differences at both tested pixel ratios (1 and 2). Each `Precise.html` uses `text-rendering: geometricPrecision` and preserves all measured positions on this renderer. Test other platforms before relying on this behavior.

Small relief printing, native reading, owner acceptance and continued use remain open.

## Spacing on unfamiliar words

[Spacing replay](spacing.py) isolates pair changes on the first designer’s final artwork, including the seed. Every advance and drawing matches across all six fonts. Each automatic pass starts with the designer’s first [95 manual settings](manual.json), held fixed. The approved version revisits nine of those and adds other pairs. Keep this distinction when interpreting the results.

The original artist’s query without those protections offered 3,171 suggestions. In this replay the full optical pass adds 64 sampled and 3,016 unseen pairs. The [tuning file](tuning.json) applies 75% strength in the sample and 55% outside it. It skips unseen transitions from lowercase to uppercase and yields 28 sampled and 525 unseen edits. The optical target is 118 units. All three automatic runs use a 55-unit minimum and a 22-unit change threshold.

| Pair settings | Pairs | Gaps below 55 | Median gap | Gaps above 150 | Distance to approved |
|---|---:|---:|---:|---:|---:|
| None | 0 | 88 | 97.7 | 9 | 30,989 |
| Hand-set | 95 | 88 | 97.3 | 4 | 26,095 |
| Nearest gap | 4,745 | 96 | 55.5 | 1 | 233,559 |
| Full optical | 3,175 | 55 | 83.4 | 1 | 93,762 |
| Tuned optical | 648 | 83 | 89.1 | 1 | 9,389 |
| Approved | 797 | 74 | 93.2 | 1 | 0 |

The gap columns cover 1,136 adjacent pairs in 100 English and 100 Russian words. The separate all-pairs scans find no gap below 40 across 19,705 combinations per font. Distance sums absolute differences in pair values across the union of keys, with an absent adjustment counted as zero. It measures proximity to one designer’s decisions. The recipe was informed by that designer’s filtering script.

Open `en.html` and `ru.html` for new [blinded readings](../../qa/TYPE-DESIGN.md#reading-sheets). One agent reviewed samples 2, 6, 8, 12, 16, 18, 22, 26, 31, 33, 36, 41, 55, 57, 61, 66, 79, 85, 93 and 99 at 22 px in each language. One Russian word had only one layout. Among 39 decisions, 12 selected rows shared by multiple treatments. Full optical won 15 outright, approved 5, no kerning 4, tuned 2 and hand-set 1. The reviewer knew the alternatives and overall metrics before seeing the shuffled sheets. This favors keeping the full setting available. It cannot establish a reader preference.

## Try both cuts before installing

After replay, build and exercise a single local specimen.

```sh
python3 -B outlines/cotyl/try.py /tmp/cotyl
python3 -B outlines/cotyl/visit.py /tmp/cotyl
```

Open `Try.html` in a browser. Set both lines in English or Russian, switch the flower to a tomato and compare the enlarged stem endings. The page lists the letters in your text whose outlines changed. Unsupported characters hide the affected line and show their code points. The editable kit contains synthetic source art and the selected export. Custom words and edited briefs stay out of that download. Copy a request separately if desired.

[Visits](visit.py) at four widths from 320 to 1340 px exercise both drawings in offline Chromium. They check for network requests, missing glyphs, a long name and equal downloads before and after personalization. Both phone downloads unpack to their original font digests with the independent seed intact. The bundled page needs neither server nor installer. To edit the handoff, the recipient needs a compatible Glyphry installation. This is a local prototype. Keep the private draft notice with the work.
