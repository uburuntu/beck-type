# Mothlight Fair

A fox and an owl issue tickets to 18 fictional guests. Try **Nguyệt** from
**Hội Đèn**. Switch to **NFD** and watch the code point count rise while
the lettering stays put. Open **Inspect the lettering** to see the two
printings of Thistlewax and the characters in each field.

![The lantern-lit entrance and Nguyệt’s ticket, with a four-pointed star beneath the ệ](proof/guest.png)

## Visit offline

[Install Glyphry](../../README.md#develop-glyphry) and run from the
repository root. Choose a new directory for each replay.

```sh
python3 -B arcade/fair/replay.py fair-study
```

Open **fair-study/index.html** locally. Use the guest book arrows or type
a name and a town. **NFC** combines letters and accents where possible.
**NFD** separates them. Both buttons rewrite the fields. The ticket
displays the strings as entered. The page sends and stores nothing.

Try **Māra**. The guest line goes blank, the ticket loses its number and
a warning identifies ā as U+0101. Restore a supported name to issue the
ticket again. Names fit 17 code points and towns 23, counted on an NFC
copy. Thistlewax has precomposed letters for the sample names. It has no
general combining mark support.

**fair-study/proof.html** shows both alphabets and a static ticket without
scripts. Each HTML file contains the drawings, fonts and notice it needs.
The separate **sign.svg** and **ticket.svg** use outlines from
`glyphry paths`. Keep the draft private and retain [RIGHTS.txt](RIGHTS.txt).

## Follow the edit

![Round dots become stars on Zoë, Nguyệt and Żółta. Greek diaereses and lowercase i keep their dots.](proof/marks.png)

To pause between printings, run each stage separately in a fresh directory.

```sh
python3 -B arcade/fair/replay.py trial start
python3 -B arcade/fair/replay.py trial change
python3 -B arcade/fair/replay.py trial finish
```

1. **start** lays out 222 panels in `trial/sources/first.svg`. The page
   extends from −320 to 970 with a baseline at 700. Inspect the guides
   and ink bounds in `trial/review/board.html`. White shapes cut counters
   out of earlier ink. The first font uses round dots.
2. **change** accepts that font and reopens its exact master. The shared
   bead becomes a four-pointed star. A separate round bead keeps the dots
   on **i** and the Greek diaereses. Compare the versions in
   `trial/review/overlay.html`. Check **Ï** in `stars-board.html` for the
   narrower stars that fit its original width.
3. **finish** checks [the intended changes](expected.json) before applying
   the revision. 25 characters change shape and 213 mappings stay intact.
   The left bearings of **. : Ï ï** change. Advances and line metrics stay
   fixed. The rebuilt font must match the preview byte for byte.

Edit the paths, optical accent positions and fictional guests in
[letters.py](letters.py), and the kerning in [pairs.json](pairs.json).
Glyphry builds each accented letter as one outline. To edit the accepted
font, keep `trial/type` and make an exact working copy of the sheet.

```sh
glyphry redraw trial/type --sheet before.svg
cp before.svg next.svg
# Edit next.svg, leaving before.svg intact.
glyphry board trial/type next.svg --cutout white --proof next.html
glyphry propose trial/type --sheet next.svg --from before.svg > next.patch
glyphry sheet trial/type next.patch --samples trial/sources/samples.json --proof compare.html
```

Review **compare.html** before running `glyphry apply trial/type next.patch`.

To refresh the illustrations and HTML after a build, run
`python3 -B arcade/fair/replay.py trial illustrate`.

## Verify the lettering

The replay compares the entire `lines` arrays in `review/nfc-clearance.json`
and `review/nfd-clearance.json` for the same 18 guest and town pairs. It
also checks shaped glyph IDs and positions against both original spellings.
The marks in decomposed **Nguyệt** lack direct mappings yet shape correctly.
Both spellings of **Māra** produce a missing glyph.

Type **K** (U+212A). The ticket preserves the Kelvin sign and Thistlewax
renders it exactly like K. The replay checks glyph positions, selected
font, widths and nonblank pixels. With e followed by U+0341 the raw
spelling produces a missing glyph even though é exists. With e followed
by U+200D the joiner is invisible. Neither sequence is a verified alias.
Both warnings leave the input unchanged and withhold the ticket number.

For an independent renderer check, use Python with Playwright and Chromium
on PATH, or set `CHROMIUM` to the browser executable.

```sh
python3 -B arcade/fair/verify.py fair-study
```

The offline browser compares widths and alpha pixels at 24, 63 and 90 px,
checks the fonts Chromium used in all 72 ticket lines, and exercises field
limits, missing characters and layouts from 320 to 1,190 px. Across the
two printings, **Zoë** and **Nguyệt** must change visually while **i**
and **ϊ ϋ ΐ ΰ** keep identical pixels. The reports and screenshots live
in `fair-study/review`. Open `unicode.json` and `live.json` for the measurements.
These checks cover the supplied names in Chromium. Other names, languages
and renderers need their own checks.

## Check additional spellings

```sh
glyphry pack fair-study/type Thistlewax.html
python3 -B arcade/fair/compare_forms.py Thistlewax.html fair-study/type
```

[Compare forms](compare_forms.py) independently enumerates 476 canonical
spellings and tests 35 negative controls and 41 complete labels. Chromium,
the handoff tester and the sheet report agree on all 552 cases. This edition
covers 432 of them. Uppercase Ệ and Ộ work directly. Their fully decomposed
forms need the missing intermediate letters Ẹ and Ọ in this renderer.
