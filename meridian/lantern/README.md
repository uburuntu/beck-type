# Lantern Bay

Follow the six numbered stops or type a new guide’s name. The town, people
and fares are fictional. The two editions use the **same map**. Only the
second font covers the Greek capitals in the route key.

[![Lantern Bay with the Greek revision](desktop.png)](desktop.png)

[View the 360 px layout](phone.png)

## Add Greek within 35,000 bytes

An agent first cut the map down to 434 characters, then hand-copied the
page into a 467-character Greek edition. Both versions fit the budget
but required several attempts. The [new plan](../../WEB.md#fit-a-byte-budget-and-retain-the-page)
keeps every one of those mappings. It trades contextual code alternates
for more names. The revised font with all layout features costs 53,312
bytes. With the code profile it costs 45,736 bytes.

| Text layout | Mappings | WOFF2 | Remaining |
| --- | ---: | ---: | ---: |
| [Initial](initial.json) | 619 | 28,600 B | 6,400 B |
| [With Greek](greek.json) | 698 | 31,580 B | 3,420 B |

From the repository root, with the [pinned environment](../../WEB.md)
active and a new output path, run

```sh
python3 meridian/lantern/replay.py --keep /tmp/lantern
python3 -m http.server --bind 127.0.0.1 --directory /tmp/lantern/revised 8000
```

Open <http://127.0.0.1:8000/>. The replay starts the second
edition from the delivered first kit, checks all 619 earlier drawings
and metrics, verifies 79 additions, and compares the HTML and CSS byte
for byte. It exercises missing characters, a lost file and a one-byte
overrun. See `/tmp/lantern/plan.json` for the three measured profiles.

## Keep the map editable

Use [index.html](index.html) and [chart.css](chart.css) as the preview in
both kits. Keep each pair beside the generated font.css, font.woff2 and
OFL.txt. Open that kit’s index.html. The CSS family alias is `Lantern Bay`.
The font is [JetBrains Mono under the SIL OFL](../README.md#font-provenance).

The SVG contains the shore and route. Pin locations use percentages of
the square map. Each pin links to a list entry. The last name uses a
combining diaeresis. The coordinate strip enables the slashed zero with
`font-feature-settings: "zero" 1`.

## Replay the browser check

With Playwright for Python and Chromium installed, run from the repository root.
Replace the two kit paths with your initial and revised exports.

```sh
python3 meridian/lantern/check.py /tmp/lantern/first /tmp/lantern/revised --save /tmp/lantern-views
```

The check intercepts requests locally. It compares both previews against
the editable files here, verifies the response bodies and checks each
WOFF2 stays below 35,000 bytes. Omit `--save` to avoid writing screenshots.

On Linux Chromium 156 at 1280, 360 and 320 CSS pixels, Greek labels switched
from system fallback to the custom face. Both editions drew the English
and Russian labels, six guides and unseen names including Žofie, Şahin,
Ґанок and Әлия with JetBrains Mono. 王 still used a system font. Pin labels
fit without overlap. Coordinate pixels matched across editions and changed
when the slash was disabled. These are browser viewport tests on Linux.
