"""Rebuild the Fathom Flora garden and 4 x 3 pilot sprite sheet."""

import math
import random
import sys
from pathlib import Path

output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
output.mkdir(parents=True, exist_ok=True)
r = random.Random(774)
glow = """ <radialGradient id="glow">
 <stop stop-color="#faffb1" stop-opacity=".93"/><stop offset=".2" stop-color="#8affe0" stop-opacity=".48"/><stop offset="1" stop-color="#7deede" stop-opacity="0"/>
 </radialGradient>"""
s = [
    """<svg xmlns="http://www.w3.org/2000/svg" width="480" height="288" viewBox="0 0 480 288" shape-rendering="crispEdges" aria-label="An underwater garden of glowing sea lilies">
<defs>
 <linearGradient id="sea" x2="0" y2="1">
  <stop stop-color="#138d9b"/><stop offset=".18" stop-color="#0e9396"/><stop offset=".4" stop-color="#096c80"/><stop offset=".79" stop-color="#073456"/><stop offset="1" stop-color="#051b31"/>
 </linearGradient>
 <radialGradient id="pool">
 <stop stop-color="#a2f8ca" stop-opacity=".8"/><stop offset="1" stop-color="#8ff3c7" stop-opacity="0"/>
 </radialGradient>
 @glow@
 <linearGradient id="ray" x2="0" y2="1">
 <stop stop-color="#caffd5" stop-opacity=".52"/><stop offset="1" stop-color="#7de6bd" stop-opacity="0"/>
 </linearGradient>
 <linearGradient id="bottom" x2="0" y2="1">
 <stop stop-color="#051b31" stop-opacity="0"/><stop offset="1" stop-color="#051b31"/>
 </linearGradient>
</defs>""".replace("@glow@", glow)
]


def path(c, d, a=1):
    s.append(f'<path fill="{c}" opacity="{a}" d="{d}"/>')


def rect(c, x, y, w=1, h=1, a=1):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" opacity="{a}"/>')


def circle(c, x, y, rx, ry, a=1):
    s.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}" opacity="{a}"/>')


def start(x, y, k=1, flip=1):
    s.append(f'<g transform="translate({x} {y}) scale({k * flip} {k})">')


def stop():
    s.append("</g>")


def dot(c, x, y, a=1):
    path(c, f"M{x} {y}h1v2h2v1h-2v2h-1v-2h-2v-1h2Z", a)


rect("url(#sea)", 0, 0, 480, 288)
circle("url(#pool)", 253, 11, 210, 170)
for x, w, t in [
    (100, 13, 164),
    (121, 5, 123),
    (173, 42, 219),
    (220, 11, 144),
    (248, 26, 204),
    (278, 7, 156),
    (298, 9, 153),
    (323, 29, 197),
    (374, 10, 118),
    (409, 32, 191),
]:
    path("url(#ray)", f"M{x} 0h{w}l{-80 + w} {t}h-{w + 46}Z", 0.67)
for i in range(200):
    x = r.randrange(480)
    y = r.randrange(0, 40)
    w = r.randrange(2, 31)
    rect("#c0ffd5", x, y, w, r.randrange(1, 4), round(0.16 * (40 - y) / 40, 2))


def peaks(color, h, amp):
    d = "M-1 300"
    y = 0
    for x in range(0, 489, 7):
        y = int(0.76 * y + 0.24 * r.randint(-amp, amp))
        d += f"V{h + y + int(17 * math.sin(x / 38))}h7"
    path(color, d + "V300Z")


peaks("#126280", 160, 50)
peaks("#0c5171", 178, 57)


def kelp(x, y, h, col, lit, k=1, flip=1):
    start(x, y, k, flip)
    for i in range(h):
        j = int(math.sin(i * 0.77) * 4)
        rect(col, j, -i * 5, 4, 7)
        start(j + 1, -i * 5, 1, 1 if i % 2 else -1)
        path(col, "M0 3h6v-3h4v-4h2v-7H9v3H6v2H3v5H0Z")
        path(lit, "M6 -6h3v-2h3v-3H9v3H6Z")
        stop()
    stop()


for i in range(73):
    x = r.randrange(490)
    kelp(x, 200, r.randrange(4, 19), "#0a5170", "#0b5a74", 0.72)
for i in range(310):
    x = r.randrange(480)
    y = r.randrange(25, 227)
    rect(r.choice(["#9fefd8", "#5ce5c6", "#d6ffe0"]), x, y, 1, 1, round(r.uniform(0.15, 0.8), 2))
for x, y in [
    (136, 87),
    (162, 137),
    (206, 58),
    (282, 179),
    (341, 101),
    (316, 74),
    (226, 177),
    (91, 144),
    (424, 80),
    (299, 52),
]:
    dot("#e5ffd3", x, y, 0.86)


def fish(x, y, k, f, col, shine):
    start(x, y, k, f)
    path(col, "M0 0h2v1h2v1h2V0h3v-1h5v1h3v2h2v2h-2v1h-3v1H9V5H6V4H4v1H2v1H0Z")
    rect(shine, 9, -1, 5, 1)
    rect(shine, 6, 0, 3, 1)
    rect("#0d5068", 15, 1)
    stop()


for x, y, k, f in [
    (110, 82, 0.9, 1),
    (111, 95, 0.5, 1),
    (86, 89, 0.7, 1),
    (157, 169, 0.8, -1),
    (130, 157, 0.6, -1),
    (352, 124, 1, -1),
    (366, 114, 0.65, -1),
    (370, 131, 0.8, -1),
    (331, 116, 0.6, -1),
    (392, 127, 0.55, -1),
]:
    fish(x, y, k, f, "#ff9677", "#ffd47e")


def reef(side):
    start(0 if side == 1 else 480, 0, 1, side)
    for x in range(0, 136, 9):
        kelp(x, 228, r.randint(16, 31) - x // 10, "#093d59", "#0c5969", 1.04)
    path("#092c4a", "M0 139h34v22h22v7h19v14h9v14h45v9h20v27h114v62H0Z")
    for i in range(49):
        x = r.randrange(164)
        y = 181 + x // 2 + r.randrange(10, 36)
        rect("#0f3c59", x, y, r.randrange(4, 16), r.randrange(2, 7))
    for i in range(10):
        x = r.randrange(12, 143)
        kelp(x, 220 + x // 3, r.randint(9, 20), "#126577", "#24b799", 1.3, 1 if i % 2 else -1)
    path("#061e39", "M0 153h38v20h12v43h46v20h72v44h96v14H0Z")
    for i in range(7):
        x = r.randrange(40, 133)
        y = 190 + x // 3
        start(x, y, r.choice([1, 1.3]), r.choice([1, -1]))
        path(
            "#cb5077",
            "M-2 17V-3h-3v-4h-6v-8h-4v-9h4v6h4v7h4v-15h4v7h4v-12h4v9h4v-5h3v8H9v5H4v8H2v8h7v-9h4V6H3v11Z",
        )
        path("#ff9c7a", "M-15 -24h4v5h-4zm12 -2h4v6h-4zm8 -5h4v7H5zm8 4h3v6h-3zm-4 20h4v4H9Z")
        stop()
    for i in range(8):
        x = r.randrange(10, 122)
        kelp(x, 274, r.randint(9, 22), "#06485b", "#0b8179", 1.5)
    for x, y, k in [
        (24, 109, 1.1),
        (43, 139, 1.4),
        (56, 121, 0.8),
        (75, 184, 1),
        (110, 168, 0.84),
        (123, 195, 1.17),
        (155, 200, 0.75),
    ]:
        y += r.randrange(-18, 12)
        start(x, y, k)
        path("#0b5f69", "M-2 8h4v21H0v23h3v44h-4V54h-3V25h2Z")
        path("#35bb94", "M0 23h3v-4h5v-3h5v5h-3v3H6v3H0Zm-2 11h-6v-4h-6v3h3v4h4v3h5Z")
        circle("url(#glow)", 0, 2, 26, 26)
        path("#30c9a9", "M-6 5v-9h3v-3H3v3h3V6H3v3h-6V6Z")
        path("#e4ffac", "M-4 3v-7h2v-3H2v3h2V4H2v2h-4V4Z")
        rect("#fffde2", -2, -4, 3, 6)
        stop()
    for i in range(7):
        x = i * 24
        kelp(x, 290, r.randint(7, 17), "#051b31", "#072942", 1.45)
    stop()


reef(1)
reef(-1)


def bubble(x, y, k):
    start(x, y, k)
    path(
        "#9ff7d6",
        "M-4 -2h1v4h-1Zm7 0h1v4H3ZM-2 -4h4v1h-4Zm0 7h4v1h-4ZM-3 -3h1v1h-1Zm5 0h1v1H2ZM-3 2h1v1h-1Zm5 0h1v1H2Z",
        0.86,
    )
    rect("#e9ffce", -2, -2, 2, 1)
    stop()


for x, y, k in [(88, 138, 0.7), (95, 124, 0.36), (386, 94, 0.67), (374, 75, 0.42)]:
    bubble(x, y, k)
rect("url(#bottom)", 0, 232, 480, 56)
s.append("</svg>")
(output / "garden.svg").write_text("\n".join(s) + "\n")

# Each 224 by 124 tile shares a drawing. Only the paint, pilot and insignia vary.
s = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="896" height="372" viewBox="0 0 896 372" shape-rendering="crispEdges">',
    "<defs>" + glow,
    '<linearGradient id="beam"><stop stop-color="#e5ffd3" stop-opacity=".36"/><stop offset="1" stop-color="#e5ffd3" stop-opacity="0"/></linearGradient>',
    '<g id="sub">',
]
for x, y, k in [
    (-70, 7, 0.97),
    (-79, -1, 0.67),
    (-85, -12, 0.45),
    (-75, -21, 1.28),
    (-81, -34, 0.6),
    (-71, -46, 0.46),
    (51, -35, 0.52),
    (59, -50, 0.95),
    (54, -61, 0.52),
]:
    bubble(x, y, k)
# Hand-drawn profile. The lantern is repeated in the numeral zero.

ink = "#082e47"
amber = "var(--hull)"
light = "var(--rim)"
rust = "var(--shade)"
red = "#f37950"
metal = "#247688"
glass = "#0c485f"
path("url(#beam)", "M57 11l77 -35v78L57 23Z")
# Propeller and tail
path(ink, "M-37 4h-12v-10h-4v-5h-7v4h-2V1h4v5h-6v9h7v6h-4v7h2v3h8v-4h3V16h11Z")
path("#42cfad", "M-55 6V2h-3v-9h4v5h2v8Zm1 9h3v9h-2v3h-5v-5h2v-3h2Z")
rect(metal, -61, 9, 18, 3)
path(ink, "M-22 -11h-20v-11h-12v7h2v10h5v7h20ZM-31 20h-13v8h-6v12h10v-4h17Z")
path(red, "M-27 -8h-16v-5h-4v-6h-4v4h2v8h4v6h16ZM-29 24h-12v7h-5v5h4v-3h13Z")
# Stalk and leaves
path(ink, "M-17 -17v-16h-9v-3h-6v-4h-5v-13h10v2h8v5h6v-5h5v-5h8v-2h9v10H6v7H2v4h-6v3h-7v17Z")
path(
    "#3fd289", "M-15 -19v-18h-9v-3h-6v-4h-3v-6h6v2h7v5h6v5h2v-7h4v-5h4v-3H5v4H2v6h-5v4h-6v2h-4v18Z"
)
path("#c0fb87", "M-32 -50h5v2h7v4h-5v-2h-7Zm24 0h4v-3H5v3H0v2h-5v3h-3Z")
# Ballast skids
path(ink, "M-21 35h10v8h28v-8h9v9h8v-4h5v8h-6v3h-71v-3h-4v-8h6v4h15Z")
path(metal, "M-37 46h71v2h-71Z")
# Main shell
path(
    ink,
    "M-49 -4h5v-6h7v-5h8v-5h17v-4H7v3h19v5h8v6h8v8h6v8h6v16h-5v7h-7v6h-9v5h-16v2h-33v-2h-12v-4h-9v-6h-8v-8h-4Z",
)
path(
    rust,
    "M-46 -1h5v-6h7v-5h8v-5h16v-4H5v3h19v5h8v6h7v7h6v9h6v11h-6v7h-6v5h-8v5H15v2h-29v-2h-12v-4h-8v-6h-8v-7h-4Z",
)
path(
    amber,
    "M-46 -1h5v-6h7v-5h8v-5h16v-4H5v3h19v5h8v6h7v7h6v9h4v7h-6v5h-7v4h-9v4h-40v-2h-13v-4h-9v-6h-7v-6h-4Z",
)
path(light, "M-40 -7h6v-5h8v-5h16v-4H5v4h19v4h-44v3h-8v3h-5v5h-7Z")
rect("#fffac7", -24, -16, 10, 3)
rect("#fffac7", -33, -10, 5, 2)
for x in [-36, -30, -24]:
    rect(rust, x, 1, 3, 11)
    rect(ink, x, 1, 3, 8)
path(ink, "M-36 19h8v2h8v-2h11v8h-5v4h-9v-2h-8v-4h-5Z")
path(red, "M-33 21h5v2h8v-1h8v3h-6v3h-5v-2h-6v-2h-4Z")
# Glass dome, stepped brass rim
for c, h in [(ink, 32), (light, 29), (rust, 26), (ink, 24), (metal, 21), (glass, 19)]:
    start(15, 4)
    d = []
    for i in range(0, h, 3):
        w = round((h * h - (min(h - 0.6, i + 1.5)) ** 2) ** 0.5)
        d.append(f"M{-w} {i}h{w * 2}v3h-{w * 2}Zm0 -{2 * i + 3}h{2 * w}v3h-{2 * w}Z")
    path(c, "".join(d))
    stop()
# Tiny round passenger with two fins, whiskers and blush
path(ink, "M-3 13V4h3v-9h4v2h3v3h11v-3h4v-3h3V3h4v13H-3Z")
path("var(--fur)", "M-1 14V6h3v-8h2v2h3v3h11V1h4v-3h1v7h3v4h2v8h-3v3h-5v3H9v-2H4v-3H0Z")
path("var(--face)", "M2 7h4V4h14v2h4v10h-3v3H7v-3H2Z")
rect(ink, 8, 8, 3, 4)
rect(ink, 20, 8, 3, 4)
rect(ink, 14, 12, 3, 2)
rect(red, 4, 12, 4, 2)
rect(red, 23, 12, 4, 2)
path("#58d6ca", "M-3 -1v-5h3v-4h4v-3h5v-2h11v2h4v3h-7v-1h-7v2H5v3H2v5Z")
path("#edffcb", "M-1 -5v-2h3v-4h4v-2h5v3H7v2H4v3ZM16 -14h4v2h-4Z")
for x, y in [(-13, 2), (13, -24), (40, 2), (13, 29)]:
    rect(ink, x, y, 3, 3)
path(ink, "M43 7h12v3h5v16h-6v3H43Z")
rect(metal, 46, 10, 6, 16)
circle("url(#glow)", 57, 18, 25, 25)
rect("#fff6ab", 53, 11, 5, 14)
rect("#fffedf", 55, 13, 3, 9)
stop()
s.append("</defs>")
# Hull, rim, shade, fur, face, and a tiny decoration on the pilot.
palettes = [
    ("ffab44", "ffe187", "c65d42", "ffd596", "fff1be", ""),
    ("43d9b1", "b4ffe8", "14857f", "ffa38b", "ffe2b2", "tuft"),
    ("a18bf4", "f9d3ff", "7046aa", "b4cee9", "f2ffff", "moon"),
    ("fb7e83", "ffe6b5", "a54264", "f3c0f7", "fff1de", "bow"),
    ("47b7f8", "c6fbff", "2467b3", "a7e5a4", "efffaa", "tuft"),
    ("f7ce45", "fffabb", "d28335", "dfb6a5", "fff3e3", "mask"),
    ("fb94ce", "fff0f9", "9e508d", "f99a67", "ffc697", "moon"),
    ("aae95b", "f0ffa3", "3e9c6a", "97ceef", "d3f4ff", "bow"),
    ("59e6ea", "d0fbf4", "167ca2", "ac94f6", "ffe4fa", ""),
    ("f56b4a", "ffd067", "9b3847", "efac8f", "fff4ce", "mask"),
    ("728efb", "b8d8ff", "4551a0", "a7f5d0", "fffcf2", "bow"),
    ("f4efc5", "fffdf1", "bca978", "ffba85", "ffe5ab", "tuft"),
]
for i, (body, rim, shade, fur, face, decoration) in enumerate(palettes):
    start(88 + i % 4 * 224, 64 + i // 4 * 124)
    s.append(
        f'<use href="#sub" style="--hull:#{body};--rim:#{rim};--shade:#{shade};--fur:#{fur};--face:#{face}"/>'
    )
    if decoration == "bow":
        path("#d54776", "M17 0h3v2h3V0h3v6h-3V4h-3v2h-3Z")
        rect("#ffef86", 20, 2, 3, 2)
    if decoration == "tuft":
        path("#2d806a", "M13 5V2H9v-4h4v2h2v-3h5v4h-3v2h-2v2Z")
        rect("#b5f964", 16, -2, 3, 2)
    if decoration == "moon":
        path("#ffec6a", "M14 3h2v3h-5V2h3Z")
    if decoration == "mask":
        path(ink, "M4 7h22v3h-2v3h-6v-3h-5v3H7v-3H4Z")
        rect("#aef5df", 8, 8, 2, 2)
        rect("#aef5df", 19, 8, 2, 2)
    stop()
s.append("</svg>")
(output / "pilots.svg").write_text("\n".join(s) + "\n")
