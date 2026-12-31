"""Vector seed packet, lettering fetched exclusively with glyphry paths.
Usage: python3 art.py path/to/Leaflet.ttf sketch.svg [--copy copy.json] [--labels traces]
Only edits the provided new file and (optional) fresh folder of shaped labels.
"""

import argparse
import json
import math
import random
import subprocess
from html import escape
from itertools import groupby
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("font", type=Path)
parser.add_argument("dest", type=Path)
parser.add_argument("--copy", type=Path, default=Path(__file__).with_name("copy.json"))
parser.add_argument("--labels", type=Path, help="Save shaped data into this new directory")
args = parser.parse_args()
font, dest, labels = args.font, args.dest, args.labels
copy = json.loads(args.copy.read_text())
if labels:
    labels.mkdir()
if dest.exists():
    raise FileExistsError(dest)
rng = random.Random(738)
ink = "#103D35"
dark = "#0A302C"
green = "#28644D"
fresh = "#6A9A5D"
lime = "#A9BC6D"
gold = "#F4BB50"
brass = "#C08E37"
cream = "#FFF0C8"
paper = "#F6E3AE"
white = "#FFFADE"
art = []
emit = art.append


def n(i):
    return f"{i:.2f}".rstrip("0").rstrip(".") or "0"


def tr(x, y, a=0, s=1, t=None):
    if t is None:
        t = s
    return f"translate({n(x)} {n(y)}) rotate({n(a)}) scale({n(s)} {n(t)})"


def group(transform="", attrs=""):
    emit(
        "<g"
        + (f' transform="{transform}"' if transform else "")
        + (" " + attrs if attrs else "")
        + ">"
    )


def end():
    emit("</g>")


def layer(tag, title):
    group("", f'id="{tag}" inkscape:groupmode="layer" inkscape:label="{escape(title)}"')


def path(d, c, attrs=""):
    emit(f'<path fill="{c}" d="{d}" {attrs}/>')


def line(d, c, w, attrs=""):
    path(
        d,
        "none",
        f'stroke="{c}" stroke-linecap="round" stroke-linejoin="round" stroke-width="{w}" {attrs}',
    )


def circle(x, y, r, c):
    emit(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{c}"/>')


def oval(x, y, w, h, c):
    emit(f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(w)}" ry="{n(h)}" fill="{c}"/>')


def rect(x, y, w, h, c, r=0):
    emit(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')


def text(tag, label, x, y, w, color, tracking=0, radius=None, shade=None, lang="en", maxEm=200):
    if not label.strip():
        raise ValueError(f"Empty label for {tag}")
    raw = subprocess.check_output(["glyphry", "paths", font, label, "--language", lang])
    if labels:
        (labels / f"{tag}.json").write_bytes(raw)
    data = json.loads(raw)
    assert data["direction"] == "ltr" and not data["shaped_missing"]
    clusters = [
        list(g) for _, g in groupby(data["glyphs"], key=lambda g: (g["byte"], g["byte_end"]))
    ]
    full = sum(g["advance"] for g in data["glyphs"]) + tracking * (len(clusters) - 1)
    scale = min(w / full, maxEm / data["upem"])
    emit(
        f'<g id="{tag}" aria-label="{escape(label)}" inkscape:label="{escape(label)}"><title>{escape(label)}</title>'
    )
    for dy, fill in [(10, shade), (5, shade), (0, color)] if shade else [(0, color)]:
        group(f"translate({x} {y + dy})", f'fill="{fill}"')
        pen = -full / 2
        start = 0
        for cluster in clusters:
            advance = sum(g["advance"] for g in cluster)
            mid = start + advance / 2
            pos = (pen + advance / 2) * scale
            alpha = pos / radius if radius else 0
            u, v = (
                (radius * math.sin(alpha), radius * (1 - math.cos(alpha))) if radius else (pos, 0)
            )
            group(
                f"translate({n(u)} {n(v)}) rotate({n(math.degrees(alpha))}) scale({scale:.8f} {-scale:.8f})"
            )
            for g in cluster:
                d = data["paths"][str(g["id"])]
                if d:
                    emit(
                        f'<path transform="translate({n(g["x"] - mid)} {n(g["y_offset"])})" d="{d}"/>'
                    )
            end()
            pen += advance + tracking
            start += advance
        end()
    end()


def kind(tag, x, y, color, lang="en", shade=None):
    spec = copy[tag]
    text(
        tag,
        spec["label"],
        x,
        y,
        spec["width"],
        color,
        spec["tracking"],
        spec.get("radius"),
        shade,
        lang,
        spec["maxEm"],
    )


def star(x, y, s, c):
    group(tr(x, y, 0, s))
    path("M0 -18Q2 -2 12 0Q2 2 0 18Q-2 2 -12 0Q-2 -2 0 -18Z", c)
    end()


def flourish(x, y, angle, s, c, mirror=False):
    group(tr(x, y, angle, -s if mirror else s, s))
    line("M0 0Q-66 -17 -129 13", c, 3)
    for u, v, a, z in [
        (-12, -3, 12, 0.55),
        (-45, -5, 8, 0.78),
        (-83, -1, -8, 0.84),
        (-108, 6, -17, 1),
    ]:
        group(tr(u, v, a, z))
        path("M0 0Q-27 0 -46 -30Q-12 -29 0 0Z", c)
        end()
    for u, v, a, z in [(-32, -4, -5, 0.65), (-66, -3, -15, 0.8), (-101, 3, -19, 0.9)]:
        group(tr(u, v, a, z))
        path("M0 0Q-26 -5 -46 26Q-11 31 0 0Z", c)
        end()
    path("M-123 11Q-161 3 -183 31Q-148 37 -123 11Z", c)
    end()


def shavings():
    # Vector flecks, no raster or external filter dependency.
    emit('<pattern id="dust" width="171" height="163" patternUnits="userSpaceOnUse">')
    for c, op, m in [(white, 0.17, 1130), ("#451F13", 0.18, 1240)]:
        ds = []
        for _ in range(m):
            x, y = rng.uniform(0, 171), rng.uniform(0, 163)
            w, h = rng.uniform(0.45, 2.3), rng.uniform(0.45, 1.65)
            ds.append(f"M{n(x)} {n(y)}l{n(w)} {n(h * 0.33)} {-round(w * 0.5, 2)} {n(h * 0.8)}z")
        path("".join(ds), c, f'opacity="{op}"')
    emit("</pattern>")


emit(
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="1000" height="1320" viewBox="0 0 1000 1320">'
)
emit(
    "<title>"
    + escape(copy["title"]["label"] + " • " + copy["subtitle"]["label"])
    + " • Leaflet</title><desc>Two scarlet paper poppies and a golden bumblebee on a dark green seed packet. All lettering has been shaped with the private Leaflet alphabet.</desc><defs>"
)
shavings()
emit("</defs>")

layer("border", "Stock and two-colour frame")
rect(0, 0, 1000, 1320, paper)
rect(10, 9, 980, 1302, ink, 3)
rect(25, 24, 950, 1272, brass, 2)
rect(28, 27, 944, 1266, ink, 2)


def trim(m, r):
    return f"M{m} {m + r}q{r} 0 {r} {-r}H{1000 - m - r}q0 {r} {r} {r}V{1320 - m - r}q{-r} 0 {-r} {r}H{m + r}q0 {-r} {-r} {-r}Z"


path(trim(40, 64), ink, f'stroke="{gold}" stroke-width="5"')
line(trim(53, 61), brass, 1.7)
for x, y, a in [(45, 44, 0), (955, 44, 90), (955, 1276, 180), (45, 1276, 270)]:
    group(tr(x, y, a))
    path(
        "M0 0Q30 2 20 21Q0 30 0 0Z M30 6Q43 -4 49 0Q40 17 30 6Z M6 30Q-3 40 0 49Q17 40 6 30Z", gold
    )
    end()
end()
layer("banner", "Lettering along the sign")
for m in [-1, 1]:
    group(tr(500, 0, 0, m, 1))
    line("M92 94Q227 102 365 156", brass, 2.8)
    line("M161 101Q274 116 356 151", gold, 1.6)
    circle(76, 93, 4.7, gold)
    end()
star(500, 91, 1.25, gold)
star(462, 93, 0.61, gold)
star(538, 93, 0.61, gold)
kind("title", 500, 255, cream, shade="#A84428")
kind("subtitle", 500, 370, gold, lang="ru")
flourish(286, 364, -8, 0.95, gold)
flourish(714, 364, 8, 0.95, gold, True)
end()


def foliage(x, y, a, s=1, mirror=1, base=green, light=fresh):
    group(tr(x, y, a, s * mirror, s))
    # Deeply lobed leaves with uneven incisions on alternating sides.
    path(
        "M-2 8Q-13 -20 -47 -30Q-101 -50 -92 -90L-71 -77Q-84 -99 -69 -116Q-59 -74 -18 -68Q-73 -135 -59 -165L-45 -144Q-55 -180 -43 -192Q-18 -144 -11 -151Q-30 -218 -8 -267Q36 -195 9 -142Q34 -165 49 -188Q53 -162 44 -150L67 -168Q59 -117 15 -86Q58 -85 73 -114L72 -94L93 -110Q85 -55 41 -40Q8 -23 4 10Z",
        base,
    )
    path(
        "M1 1Q1 -83 -8 -247Q7 -196 2 -117Q34 -146 47 -174Q44 -145 2 -105L4 -54Q42 -67 80 -98Q66 -59 4 -45Z",
        light,
    )
    path(
        "M-2 -35Q-42 -64 -68 -88Q-56 -64 -3 -26Z M-2 -111Q-22 -131 -40 -170Q-34 -137 -3 -101Z",
        light,
    )
    end()


def shoot(x, y, a, s, side, col):
    group(tr(x, y, a, side * s, s))
    line("M0 0Q-5 -147 -55 -253", col, 4.5)
    for j in range(5):
        up = (j + 1) * 43
        group(tr(-0.00082 * up**2, -up, -8 - j * 4, 1 - j * 0.1))
        path("M0 0Q-63 -17 -55 -86Q-22 -72 0 0Z M4 12Q11 -40 46 -61Q54 -9 4 12Z", col)
        end()
    path("M-54 -250Q-92 -282 -77 -326Q-35 -300 -54 -250Z", col)
    end()


layer("field", "Wild shoots and stems")
for x, y, z in [
    (195, 446, 0.8),
    (121, 626, 0.52),
    (152, 819, 1.1),
    (104, 883, 0.55),
    (850, 433, 0.88),
    (876, 670, 0.58),
    (817, 641, 0.48),
    (853, 1014, 0.95),
    (492, 1012, 0.5),
    (279, 966, 0.73),
    (598, 489, 0.7),
]:
    star(x, y, z, gold)
for x, y, z in [
    (109, 724, 3),
    (174, 485, 2.5),
    (152, 499, 4),
    (235, 428, 3),
    (851, 700, 4),
    (829, 456, 3),
    (893, 476, 2.8),
    (255, 943, 4),
    (306, 934, 2),
    (300, 983, 3.6),
    (462, 1023, 3),
    (520, 974, 4),
    (564, 1019, 2),
    (601, 458, 3),
    (563, 445, 5),
    (863, 1050, 3),
    (807, 1046, 2.5),
    (143, 839, 3),
    (143, 915, 4),
]:
    circle(x, y, z, gold)
shoot(680, 1038, 41, 0.87, -1, green)
shoot(436, 1127, -54, 1.03, 1, green)
foliage(560, 1125, -26, 1.07, 1, green, fresh)
foliage(638, 1033, 66, 0.87, -1, green, fresh)
foliage(297, 881, -53, 0.81, 1, green, fresh)
foliage(695, 800, 44, 0.89, 1, green, fresh)
shoot(369, 1083, -68, 1.02, -1, fresh)
shoot(626, 1114, 69, 0.94, 1, fresh)
shoot(299, 830, -27, 0.9, 1, fresh)
shoot(701, 848, 21, 0.95, -1, fresh)
# Slender stalks and a pendant bud. Keep individual surfaces separate.
line("M488 1150C374 1010 509 809 396 678", fresh, 16)
line("M491 1150C380 1010 517 809 400 677", lime, 4)
line("M510 1163C540 994 685 1018 705 814", fresh, 14)
line("M508 1163C535 995 682 1018 703 814", lime, 4)
line("M526 1117C577 897 664 786 631 623C601 460 680 423 721 519", fresh, 11)
line("M529 1117C582 897 668 786 634 623C604 465 682 423 723 519", lime, 3)
group(tr(715, 498, -24))
path("M0 0C-70 42 -62 123 4 145C67 114 55 37 0 0Z", fresh)
path("M0 0Q-55 97 4 145Q71 103 0 0Z", lime)
path("M-7 31C-5 68 27 106 4 145Q-24 111 -7 31Z", green)
path("M-4 75Q14 112 4 145Q-18 123 -4 75Z", "#F34F32")
for i in [-1, 1]:
    for j in range(6):
        u = i * (15 + 23 * math.sin(j * 0.55))
        v = 20 + j * 20
        line(f"M{n(u)} {v}l{i * 8} -8", fresh, 2)
end()
foliage(505, 1122, 45, 0.76, -1, fresh, lime)
foliage(431, 1101, -38, 1.02, 1, fresh, lime)
end()


# Petals hand drawn in local coordinates. Radial veins cut from tapered curves.
def petal(angle, sx, sy, fill, shade, highlight, variant):
    group(tr(0, 0, angle, sx, sy))
    edges = [
        "M-31 36C-83 5 -174 -70 -173 -141Q-170 -189 -113 -204Q-84 -245 -17 -244Q-22 -227 -16 -218Q-2 -253 51 -245Q90 -241 104 -229Q127 -209 124 -197Q180 -197 182 -147C189 -83 72 17 26 42Z",
        "M-19 25C-84 -7 -184 -85 -170 -157Q-177 -200 -95 -219Q-79 -250 -6 -241Q34 -253 65 -227L73 -211Q85 -228 120 -208Q159 -206 168 -170L154 -146L181 -156C192 -98 100 -11 35 31Z",
        "M-21 30C-90 2 -194 -91 -164 -154Q-172 -201 -103 -202Q-72 -242 8 -241Q47 -237 54 -225Q126 -231 161 -185L140 -162Q155 -173 180 -157C186 -118 94 -1 21 29Z",
    ]
    path(edges[variant % 3], fill, f'stroke="{shade}" stroke-width="3"')
    if variant % 3 == 0:
        path(
            "M-165 -142Q-176 -178 -115 -199Q-85 -237 -26 -239Q-81 -220 -88 -210L-69 -208Q-145 -184 -165 -142Z M-11 -226Q52 -272 115 -207Q49 -244 -11 -226Z",
            highlight,
        )
    elif variant % 3 == 1:
        path(
            "M-167 -167Q-165 -202 -93 -214Q-76 -246 -13 -235Q-77 -227 -66 -211Q-124 -201 -167 -167Z M-8 -231Q29 -248 69 -218Q15 -233 -8 -231Z",
            highlight,
        )
    else:
        path(
            "M-160 -166Q-153 -199 -100 -197Q-52 -248 29 -232Q-53 -231 -86 -185L-101 -190Z M97 -219Q136 -215 153 -187Q121 -211 96 -211Z",
            highlight,
        )
    path(
        "M-32 19Q-113 -27 -152 -125Q-108 -78 -77 -77L-110 -126Q-34 -59 3 -86L49 -114L43 -87Q100 -99 159 -150Q112 -48 27 24Z",
        shade,
        'opacity=".64"',
    )
    for k in range(-8, 9):
        a = k * 4.7 + rng.uniform(-2, 2)
        height = rng.uniform(140, 206)
        width = rng.uniform(2.4, 9)
        inward = rng.uniform(39, 100)
        group(tr(0, 0, a))
        path(
            f"M0 -{n(inward)}Q-{n(width * 2)} -115 0 -{n(height)}Q-{n(width * 0.6)} -125 0 -{n(inward)}Z",
            shade if k % 3 else highlight,
            'opacity=".8"',
        )
        if k % 2:
            path(f"M10 -{n(height - 9)}q3 -8 3 -24q-9 19 -3 24Z", highlight)
        end()
    for i in range(16):
        a = rng.uniform(-37, 36)
        group(tr(0, 0, a))
        v = rng.uniform(167, 201)
        path(
            f"M0 -{n(v)}q2 -4 3 -{rng.randint(8, 19)}Q0 -{n(v + 8)} 0 -{n(v)}Z",
            highlight,
            'opacity=".6"',
        )
        end()
    path(
        "M-53 -16Q-67 -21 -77 -60L-58 -52L-64 -71L-42 -65L-45 -91Q-14 -99 5 -86Q14 -93 33 -90L33 -72L48 -80Q49 -64 42 -55L77 -63Q53 -1 13 27Z",
        "#551E28",
    )
    end()


def flower(x, y, angle, s, tilt, colors):
    group(tr(x, y, angle, s, s * tilt))
    hot, deep, hi, shade, bright = colors
    petal(82, 1, 0.99, hot, shade, hi, 0)
    petal(-89, 1.13, 0.93, deep, shade, hi, 1)
    petal(-8, 0.99, 0.98, hot, deep, bright, 2)
    petal(178, 1.11, 0.87, hot, deep, hi, 0)
    # Inky anthers, short gold pollen filaments and a starry seed head.
    for i in range(14):
        group(tr(0, 0, i * 360 / 14))
        oval(0, -46, 18 + rng.uniform(1, 7), rng.uniform(23, 36), dark)
        end()
    circle(0, 0, 57, dark)
    for i in range(38):
        a = i * 360 / 38 + rng.uniform(-2.3, 2.3)
        height = rng.randrange(60, 102)
        group(tr(0, 0, a))
        path(f"M-1 -34Q-12 -54 2 -{height}Q-6 -58 2 -33Z", brass if i % 3 else paper)
        oval(1, -height, 4.2, 7.8, gold if i % 4 else cream)
        end()
    for i in range(15):
        group(tr(0, 0, i * 24 + 4))
        oval(0, -43, 3.5, 5, cream)
        end()
    circle(0, 0, 33, green)
    for i in range(10):
        group(tr(0, 0, i * 36))
        path("M-4 0Q-15 -32 0 -34Q16 -32 4 0Z", lime)
        path("M1 0Q-3 -20 0 -29Q4 -16 1 0Z", green)
        end()
    circle(0, 0, 10, gold)
    end()


layer("flowers", "Corn poppies")
flower(392, 685, -17, 1.065, 0.96, ("#F54827", "#C61F23", "#FF9B53", "#941D2A", "#FFAE60"))
flower(704, 824, 27, 0.74, 0.78, ("#FF7136", "#DB3524", "#FFC77C", "#992328", "#FFCA6B"))
end()
layer("bee", "Golden visitor")
group(tr(846, 524, 26, 0.91))
for sign in [-1, 1]:
    group(tr(0, 0, 0, 1, sign))
    line("M-8 6L8 27L22 33 M-2 10L-8 23L-4 27 M-22 7L-32 20L-40 21", gold, 2.5)
    path("M-12 3C-12 38 6 66 34 53Q52 40 21 24C42 42 70 37 64 16Q60 3 26 2Z", cream)
    path("M-9 3Q2 31 30 48Q6 28 -4 2Z M2 1Q38 24 57 16Q37 18 8 1Z", brass)
    line("M19 36L22 24 M11 30L12 44 M35 16L48 9", brass, 1)
    line("M-27 0Q-37 24 -48 15", gold, 2.5)
    circle(-48, 15, 2, gold)
    end()
path("M-27 0C-20 -24 21 -24 40 0C19 22 -24 25 -27 0Z", gold, f'stroke="{dark}" stroke-width="4"')
path("M-3 -17Q8 0 -3 17L7 16Q18 0 7 -16Z M18 -14Q25 0 18 14L25 10Q34 0 25 -10Z", dark)
circle(-16, 0, 16, dark)
circle(-32, 0, 10, gold)
circle(-32, 0, 8, dark)
circle(-34, -3, 2.8, cream)
path("M-26 -12Q-17 -17 -9 -12Q-15 -12 -20 -10Z", gold)
end()
end()

layer("footer", "Seed count")
path(
    "M78 1098H389Q428 1051 500 1051Q572 1051 611 1098H922V1197H610Q578 1264 500 1264Q422 1264 390 1197H78Z",
    ink,
)
line("M94 1116H399 M601 1116H906 M94 1207H399 M601 1207H906", brass, 2)
for x in (99, 901):
    star(x, 1163, 1.3, gold)
for x in (120, 373, 627, 880):
    circle(x, 1116, 4, gold)
    circle(x, 1207, 4, gold)
for radius, c in [(94, brass), (91, ink), (83, gold), (81, ink)]:
    circle(500, 1158, radius, c)
kind("left", 245, 1189, cream)
kind("right", 756, 1189, cream, lang="ru")
kind("count", 500, 1195, gold)
end()
layer("surface", "Paper flecks")
rect(0, 0, 1000, 1320, "url(#dust)")
end()
emit("</svg>")
dest.write_text("\n".join(art) + "\n")
