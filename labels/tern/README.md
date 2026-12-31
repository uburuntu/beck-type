# Tern Line

Three illustrated ferry tickets and a pocket timetable for a fictional harbor. Each departure is a single mixed label. Read the time, destination, gate and fare in Arabic, Hebrew or English. The board uses Glyphry outlines and the comparison panel shows a live text rendering beside the corresponding proof.

[![Three ferry tickets and the illustrated North Quay departures board](tickets.png)](tickets.png)

[Phone proof](phone.png) · [Leading isolate in the live comparison](isolate.png)

## Build

Use Python 3.11 or later, the Glyphry CLI and a local copy of DejaVu Sans Regular. This example uses the TTF directly. Run from this directory with Glyphry on your PATH or give the path to the executable.

```sh
font=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
python3 build.py glyphry "$font" Tern-Line.html
```

The output must be a new file. Open it offline. No font binary is copied or embedded. For the live comparison, install the same DejaVu Sans face locally. If the browser cannot load it, the panel warns that the live row may use fallback fonts.

Choose **Compare labels** or select a sailing. Try the vowel marks, nested brackets and leading isolates. All nine labels support Auto, Left to right and Right to left. **Print set** uses an A4 landscape sheet.

## Check the browser

The optional test needs Python packages `playwright` and `Pillow` and a Chromium executable. Supply the same TTF used for the build and a new screenshot directory. The test serves the supplied font in memory to Chromium. It makes no external requests.

```sh
python3 test_browser.py Tern-Line.html "$font" screenshots /usr/bin/chromium
```

The test compares both directions and advance widths. At 64 px it checks each row's ink against the other row with one pixel of tolerance, measured from the same baseline. It captures the layout and the comparison at desktop and phone widths.

On Chromium 156 the three tickets match in all directions. Two extra examples show different ordering in Auto. The first strong character sits inside a directional isolate. Glyphry chooses the paragraph direction from outside the isolate. Chromium's HTML `dir=auto` uses the first strong character inside it. The report's `first_strong` value helps spot this case. Set the same explicit base direction for both renderers to make them agree. The two expected differences are checked by the test.

## Adapt the example

Edit `TRIPS` and `LABELS` in `build.py`. Keep three trips for the current design. The illustrations are hand-drawn SVG in `art.py`. The board shares one type size across the trips. Check longer names on small screens. The builder extracts the final row from Glyphry's three-size proof and keeps its baseline and padding. Other proof formats may need a different reader.
