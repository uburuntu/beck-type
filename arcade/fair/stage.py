"""Editable fair artwork. All text on sign.svg is positioned by Glyphry."""

import json
import math
import os
import random
import subprocess
from functools import lru_cache
from html import escape
from pathlib import Path

NOTICE = Path(__file__).with_name("RIGHTS.txt").read_text(encoding="utf-8").strip()


def attr(**options):
    return " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in options.items())


def p(d, fill="none", stroke="none", sw=1, **a):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {attr(**a)}/>'


def c(x, y, r, f, **a):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" {attr(**a)}/>'


def oval(x, y, rx, ry, f, **a):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{f}" {attr(**a)}/>'


def g(content, transform="", **a):
    return f'<g transform="{transform}" {attr(**a)}>{content}</g>'


def place(x, y, art, scale=1, angle=0):
    return g(art, f"translate({x} {y}) rotate({angle}) scale({scale})")


def twin(art, x=0):
    return art + g(art, f"translate({2 * x} 0) scale(-1 1)")


def ref(name, **a):
    return f'<use href="#{name}" {attr(**a)}/>'


def glint(x, y, s, f, angle=0):
    return place(x, y, p("M0 -10Q1 -1 7 0Q1 1 0 10Q-1 1 -7 0Q-1 -1 0 -10Z", f), s, angle)


def lining(d, sw=2, colour="#efbe72"):
    return p(d, "none", colour, sw)


def rect(x, y, w, h, fill, r=0, **a):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {attr(**a)}/>'


def gradient(id, *colors, radial=False):
    stops = "".join(
        f'<stop offset="{i / (len(colors) - 1):.2f}" stop-color="{col}"/>'
        for i, col in enumerate(colors)
    )
    tag = "radialGradient" if radial else "linearGradient"
    orient = "" if radial else 'x1="0" y1="0" x2="0" y2="1"'
    return f'<{tag} {orient} id="{id}">{stops}</{tag}>'


def url(key):
    return f"url(#{key})"


def svg(w, h, art, label, defs=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}" stroke-linecap="round" stroke-linejoin="round">
<title>{escape(label)}</title>
<desc>{escape(NOTICE)}</desc>
<defs>{defs}</defs>
{art}
</svg>'''


@lru_cache(maxsize=80)
def trace(font, label):
    report = json.loads(
        subprocess.check_output([os.environ.get("GLYPHRY", "glyphry"), "paths", str(font), label])
    )
    assert not report["shaped_missing"] and not report["unrendered"], label
    return report


def letterart(
    font,
    label,
    x,
    y,
    width,
    color,
    track=0,
    curve=0,
    depth=0,
    stroke=0,
    ink="#16243a",
    edge="#c34539",
    tag="line",
):
    r = trace(font, label)
    glyphs = r["glyphs"]
    total = sum(z["advance"] for z in glyphs) + (len(glyphs) - 1) * track
    scale = width / total
    title = []
    for i, z in enumerate(glyphs):
        d = r["paths"][str(z["id"])]
        if not d:
            continue
        cx = (z["x"] + track * i + z["advance"] / 2) * scale - width / 2
        cy = curve * (2 * cx / width) ** 2
        angle = math.degrees(math.atan(8 * curve * cx / width**2))
        title.append(
            f'<path transform="translate({cx:.2f} {cy:.2f}) rotate({angle:.2f}) scale({scale:.6f} {-scale:.6f}) translate({-z["advance"] / 2} {z["y_offset"]})" d="{d}"/>'
        )
    content = f'<defs><g id="{tag}">' + "".join(title) + "</g></defs>"
    if depth:
        content += ref(
            tag,
            fill=ink,
            stroke=ink,
            stroke_width=stroke + 40,
            transform=f"translate(0 {depth + 4})",
        )
        for i in range(depth, 0, -2):
            content += ref(
                tag, fill=edge, stroke=edge, stroke_width=stroke + 5, transform=f"translate(0 {i})"
            )
    if stroke:
        content += ref(tag, fill=ink, stroke=ink, stroke_width=stroke)
    content += ref(tag, fill=color)
    return g(content, f"translate({x} {y})", aria_label=escape(label))


# Six inks plus their shadow and highlight tones
night = "#111e35"
indigo = "#203456"
petrol = "#124653"
mint = "#7cdabe"
jade = "#318d83"
rose = "#ec6261"
red = "#9c313c"
gold = "#efb95f"
ivory = "#fff1bb"
cream = "#fff5da"
copper = "#bf703e"
brown = "#613347"
blue = "#365a7a"


def laurels():
    ans = lining("M0 0Q-37 -41 -15 -115T-16 -172", 3)
    for i in range(5):
        cx = [-12, -20, -21, -16, -11][i]
        cy = -16 - i * 30
        for side in (-1, 1):
            leaf = p("M0 0Q-22 -13 -8 -46Q14 -25 0 0Z", [jade, mint][(i + side + 1) % 2]) + lining(
                "M0 0L-5 -24", 1.5, petrol
            )
            ans += place(cx, cy, leaf, round(0.9 - 0.06 * i, 2), side * (49 - i * 4))
    return ans + c(-17, -171, 7, rose) + c(-3, -160, 4, gold) + c(-27, -152, 5, rose)


def moth():
    # Eyed wings, fan-shaped antennae and an inlaid breastplate
    wing = p(
        "M-4 -18C-58 -53 -112 -60 -126 -43C-133 -37 -114 -8 -83 8Q-48 34 -6 19Z", night, gold, 3
    )
    wing += p("M-10 -9Q-66 -53 -115 -40Q-111 -15 -74 0Q-43 14 -10 12Z", mint)
    wing += p("M-94 -38Q-74 -29 -66 -5Q-45 11 -22 9Q-41 -31 -94 -38Z", jade)
    wing += p("M-121 -40Q-103 -23 -94 -9Q-81 -6 -40 6L-96 -24Z", petrol)
    wing += p("M-7 12C-64 -6 -86 19 -80 37Q-72 52 -52 46Q-28 70 -12 37Z", night, gold, 3)
    wing += p("M-15 20C-61 2 -76 22 -71 32Q-66 41 -50 36Q-32 51 -15 20Z", rose)
    wing += c(-49, 23, 11, red) + c(-49, 23, 6, ivory)
    wing += c(-76, -24, 11, night) + c(-76, -24, 7, gold) + c(-75, -26, 4, cream)
    wing += lining("M-7 -22Q-9 -49 -35 -57Q-46 -61 -42 -51", 3, gold)
    wing += lining("M-18 -41L-18 -53M-24 -46L-27 -55M-32 -49L-36 -56", 2, ivory)
    return (
        twin(wing)
        + oval(0, 10, 12, 38, gold, stroke=night, stroke_width=3)
        + oval(0, -8, 14, 21, night, stroke=gold, stroke_width=3)
        + glint(0, -8, 1.3, ivory)
        + lining("M-7 18H7M-7 28H7", 3, red)
    )


def lantern():
    return (
        lining("M0 -22V-10M0 58V81", 3, gold)
        + p("M-8 -12H8L28 0L22 46L0 61L-22 46L-28 0Z", night, gold, 3)
        + p("M-21 4H21L16 42L0 52L-16 42Z", rose)
        + p("M-9 4H9L7 45L0 51L-7 45Z", gold)
        + glint(0, 25, 1.8, ivory)
        + c(0, 77, 5, gold)
        + p("M-2 84L-6 102H6L2 84Z", rose)
    )


def fox():
    coat = p("M-159 287C-148 128 -81 99 -33 90H33C102 97 151 175 158 287Z", petrol, night, 8)
    coat += twin(
        p("M-145 262Q-130 138 -56 128L-3 280Z", jade)
        + lining("M-145 261Q-120 151 -80 154L-42 244", 4, gold)
    )
    coat += p("M-76 109H74L8 281Z", ivory, night, 6)
    coat += twin(
        p("M-58 102L-113 161L-53 166L-82 193L0 280Z", indigo, night, 6)
        + lining("M-58 112L-103 155L-37 161L-68 194L0 266", 3)
    )
    for i in (-97, 97):
        coat += c(i, 219, 11, gold, stroke=night, stroke_width=3) + c(i - 2, 218, 4, copper)
    collar = p("M0 141Q-81 88 -78 155Q-79 192 0 154Z", rose, night, 5)
    collar += p("M-27 150Q-62 117 -64 167Q-49 166 -27 150Z", red) + lining(
        "M-54 147L-23 147", 3, ivory
    )
    coat += (
        twin(collar)
        + c(0, 148, 22, gold, stroke=night, stroke_width=5)
        + c(0, 148, 14, red)
        + glint(0, 148, 1.1, ivory)
    )
    head = twin(
        p("M-42 -60Q-99 -141 -142 -155Q-162 -97 -130 2Z", "#e88045", night, 8)
        + p("M-62 -60Q-108 -120 -134 -135Q-136 -64 -111 -31Z", brown)
        + p("M-120 -101L-84 -66L-90 -41L-111 -43L-111 -66L-123 -62Z", rose)
    )
    head += p(
        "M-116 -32Q-79 -106 0 -106Q79 -106 116 -32L154 -4L127 2L163 38L139 39L154 66C103 65 46 120 0 120C-46 120 -103 65 -154 66L-139 39L-163 38L-127 2L-154 -4Z",
        "#df683f",
        night,
        8,
    )
    half = p("M0 -94C-71 -88 -85 -57 -118 -18Q-67 -63 -29 1L0 70Z", "#f59146")
    half += p("M-11 -22L-42 -47L-32 -24L-54 -28L-31 2L-10 49Z", "#ee7740")
    half += p(
        "M0 73C-36 51 -42 8 -96 4L-140 13L-112 20L-145 34L-114 37L-139 58C-71 59 -34 117 0 116Z",
        ivory,
    )
    half += p("M-98 42Q-70 63 -1 71L0 107Q-51 78 -98 42Z", "#efbc75")
    half += oval(-75, 2, 25, 35, night) + oval(-70, -7, 8, 9, cream) + c(-84, 14, 3, mint)
    half += p("M-101 -29Q-84 -64 -57 -43Q-73 -41 -101 -29Z", night)
    half += oval(-104, 36, 14, 7, "#ef8261")
    half += lining("M-33 79Q-10 89 0 72", 4, night) + lining(
        "M-58 66L-87 62M-63 73L-94 76", 2, night
    )
    head += (
        twin(half)
        + p("M-23 48Q0 38 23 48Q34 58 0 76Q-34 58 -23 48Z", night)
        + oval(-8, 52, 5, 2.7, cream)
    )
    head += lining("M-6 -66Q-2 -30 0 -23Q7 -32 8 -66", 4, gold)
    hat = p("M-76 -176Q-15 -194 75 -174L57 -78H-58Z", indigo, night, 7)
    hat += p("M-62 -162L-38 -168L-28 -98L-49 -91Z", blue)
    hat += p("M-64 -133Q-7 -146 64 -129L59 -94H-59Z", red, night, 4)
    hat += lining("M-64 -132Q-7 -144 64 -128", 3)
    hat += p(
        "M-89 -111Q-12 -125 89 -107Q102 -99 85 -90Q0 -84 -86 -93Q-103 -100 -89 -111Z",
        petrol,
        night,
        5,
    )
    hat += lining("M-85 -106Q0 -118 84 -102", 3)
    hat += p("M42 -116Q53 -210 108 -201Q110 -155 42 -116Z", jade, night, 4) + lining(
        "M44 -115Q66 -165 99 -191", 3, ivory
    )
    hat += c(43, -117, 13, gold, stroke=night, stroke_width=4) + glint(43, -117, 0.9, night)
    return coat + g(head + g(hat, "rotate(-8 0 -88)"), "rotate(-6)")


def owl():
    wing = p("M-30 112Q-116 64 -152 208L-168 292Q-105 300 -79 264Z", indigo, night, 8)
    wing += p("M-92 150Q-144 179 -151 263Q-115 253 -74 192Z", blue)
    for i in range(3):
        wing += lining(f"M{-119 + i * 11} {194 + i * 13}q-10 27 -17 42", 3, mint)
    body = twin(wing) + oval(0, 163, 119, 138, indigo, stroke=night, stroke_width=6)
    body += oval(0, 176, 86, 114, ivory, stroke=gold, stroke_width=7)
    for y in range(167, 255, 24):
        for i in (-1, 0, 1):
            body += place(i * 40, y, p("M-13 -5Q0 4 13 -5Q9 11 0 12Q-8 10 -13 -5Z", copper))
    scarf = p("M-19 121L-125 155Q-139 179 -85 181Q-98 213 -50 204L0 155Z", jade, night, 6)
    scarf += lining("M-15 132L-106 162L-67 171L-72 192L-26 169", 3, ivory)
    body += (
        twin(scarf) + c(0, 146, 26, rose, stroke=night, stroke_width=6) + glint(0, 146, 2.2, gold)
    )
    head = p(
        "M0 -105Q-51 -100 -95 -111L-130 -141Q-155 -94 -132 -54C-184 93 -66 125 0 137C66 125 184 93 132 -54Q155 -94 130 -141L95 -111Q51 -100 0 -105Z",
        blue,
        night,
        8,
    )
    half = p("M-13 -63Q-80 -61 -126 -112Q-131 -31 -94 -19Z", mint)
    half += p("M-1 121Q-95 107 -123 46Q-158 -54 -60 -59Q-28 -60 0 -26Z", ivory)
    half += p("M-114 -30Q-77 -77 0 -22L0 29Q-43 -21 -114 -30Z", gold)
    half += c(-66, 16, 59, petrol, stroke=night, stroke_width=6)
    half += c(-66, 16, 52, gold, stroke=ivory, stroke_width=4)
    half += c(-66, 16, 41, night)
    half += (
        c(-73, 8, 25, indigo) + c(-71, 14, 22, night) + c(-79, -2, 10, cream) + c(-51, 24, 4, mint)
    )
    half += lining("M-96 77Q-74 88 -51 86M-69 95L-38 98", 3, copper)
    half += p("M-6 -57L-33 -79L-25 -58L-55 -65L0 -25Z", mint)
    head += (
        twin(half)
        + p("M-5 59L5 59L5 119H-5Z", ivory)
        + p("M-23 48Q0 21 23 48L0 86Z", "#f59842", night, 5)
        + p("M-14 47L0 42L0 73Z", ivory)
    )
    hat = p("M-99 -92Q-58 -179 47 -221Q7 -174 82 -87Z", red, night, 8)
    hat += p("M-91 -97Q-47 -173 32 -207Q5 -170 24 -99Z", rose)
    hat += p("M-100 -97Q-42 -125 81 -90L99 -71Q72 -52 -7 -71L-102 -71Z", petrol, night, 5)
    hat += lining("M-98 -93Q-23 -118 78 -86", 3, gold)
    hat += (
        glint(-26, -138, 1.5, ivory)
        + glint(11, -174, 0.7, gold)
        + glint(24, -118, 0.6, gold)
        + c(48, -220, 19, gold, stroke=night, stroke_width=5)
        + glint(47, -221, 1.2, cream)
    )
    return body + g(head + hat, "rotate(7)")


def wheel():
    spin = ""
    for i in range(12):
        spin += g(
            lining("M0 0L0 -108", 2.5, gold) + lining("M0 -106L53 -92", 1.6, rose),
            f"rotate({i * 30})",
        )
        spin += place(
            round(111 * math.cos(i * math.pi / 6), 2),
            round(111 * math.sin(i * math.pi / 6), 2),
            p("M-13 0H13L11 14Q0 26 -11 14Z", rose, night, 2)
            + lining("M-12 -4Q0 -16 12 -4", 3, gold)
            + c(0, 1, 4, ivory),
        )
    return (
        spin
        + c(0, 0, 95, "none", stroke=gold, stroke_width=4)
        + c(0, 0, 71, "none", stroke=gold, stroke_width=1.5)
        + lining("M-62 172L0 0L62 172", 9, night)
        + lining("M-62 172L0 0L62 172", 2.5, gold)
        + c(0, 0, 17, rose, stroke=gold, stroke_width=4)
        + glint(0, 0, 1.4, ivory)
    )


def booth():
    tent = rect(-63, -33, 126, 86, red) + rect(-51, -28, 102, 78, ivory)
    for x in (-52, -30, 19, 41):
        tent += rect(x, -23, 11, 74, rose)
    tent += rect(-18, -28, 36, 78, night)
    tent += lining("M0 -120V-82", 3, gold) + p("M2 -119Q27 -126 45 -113Q34 -114 2 -101Z", rose)
    tent += p("M-76 -27Q-19 -47 0 -94Q22 -46 76 -27Z", rose)
    tent += twin(p("M-53 -28Q-20 -47 0 -93Q-5 -63 -21 -27Z", ivory))
    tent += lining("M-76 -28H76", 5, gold)
    for x in range(-64, 65, 26):
        tent += p(
            f"M{x - 13} -27h26q-1 27 -13 25q-12 1 -13 -25Z", gold if (x + 64) % 52 == 0 else red
        )
    return tent


def pine():
    return p("M0 -79L-11 -43L-6 -46L-18 -24L-10 -26L-27 0H27L10 -26L18 -24L6 -46L11 -43Z", night)


def sign(font):
    rng = random.Random(223)
    defs = gradient("midnight", "#082339", "#173d59", "#22636b", "#da7b58") + gradient(
        "velvet", "#124254", "#10293e", "#161c38"
    )
    defs += gradient("ribbon", "#ee7050", "#d74a4a", "#a33043") + gradient(
        "gild", "#fff0a1", "#efae51", "#ca753e"
    )
    defs += gradient("mist", "#3e8886", "#214b5f") + gradient(
        "dusk", "#1b4759", "#15344d", "#122d46", radial=True
    )
    defs += f'<clipPath id="curtain">{rect(13, 13, 1414, 674, night, 38)}</clipPath>'
    defs += f'<g id="sprig">{laurels()}</g><g id="tent">{booth()}</g><g id="light">{lantern()}</g><g id="tree">{pine()}</g>'
    sky = rect(0, 0, 1440, 700, url("midnight"))
    for i in range(190):
        x = rng.randrange(24, 1415)
        y = rng.randrange(30, 545)
        sky += c(
            x,
            y,
            round(rng.uniform(0.8, 2.3), 2),
            rng.choice([mint, ivory, gold]),
            opacity=rng.choice([0.5, 0.8, 1]),
        )
    for i in range(39):
        x = rng.randrange(28, 1412)
        y = rng.randrange(38, 411)
        sky += glint(
            x,
            y,
            rng.choice([0.64, 1.05, 0.89, 1.35]),
            rng.choice([gold, ivory, mint]),
            rng.randrange(-15, 15),
        )
    sky += p(
        "M-18 473Q90 303 305 405Q510 495 712 415Q932 344 1143 412Q1308 396 1477 364V710H-18Z",
        url("mist"),
    )
    sky += p("M-35 573Q288 413 555 507Q714 574 969 497Q1156 422 1442 467V715H-35Z", petrol)
    sky += p("M10 601Q428 490 733 569Q1204 452 1472 589V700H10Z", indigo)
    for j in range(35):
        sky += place(
            rng.randrange(40, 1420),
            rng.randrange(468, 590),
            ref("tree"),
            round(rng.uniform(0.6, 2), 2),
        )
    fair = place(384, 465, wheel(), 0.97) + place(1059, 465, wheel(), 0.97)
    fair += (
        place(410, 575, ref("tent"), 1.03)
        + place(493, 578, ref("tent"), 0.71)
        + place(1020, 579, ref("tent"), 1.12)
        + place(952, 585, ref("tent"), 0.67)
    )
    fair += p("M-35 571Q293 655 720 587Q1045 658 1470 571V710H-35Z", night)
    sky += fair
    cord = lining("M-20 29Q118 165 310 60Q488 189 702 6", 2.5, gold)
    cord += lining("M305 59V18M307 58V83M114 99V124M38 71V123", 2, ivory)
    for x, y, scale in [(115, 123, 0.48), (306, 90, 0.79), (39, 128, 0.54)]:
        cord += place(x, y, ref("light"), scale)
    for i in range(1, 17):
        t = i / 17
        x = -20 * (1 - t) ** 2 + 236 * (t * (1 - t)) + 310 * t * t
        y = 29 * (1 - t) ** 2 + 330 * t * (1 - t) + 60 * t * t
        cord += c(round(x, 2), round(y + 6, 2), 4, ivory if i % 2 else rose)
    for i in range(1, 10):
        t = i / 10
        x = 310 * (1 - t) ** 2 + 976 * t * (1 - t) + 702 * t * t
        y = 60 * (1 - t) ** 2 + 378 * t * (1 - t) + 6 * t * t
        cord += place(
            round(x, 2),
            round(y, 2),
            p("M-13 1L0 27L13 1Z", [rose, gold, mint][i % 3]),
            1,
            round(37 - 8 * i),
        )
    sky += twin(cord, 720)

    # The central cartouche
    center = oval(720, 318, 420, 245, url("dusk"), stroke=night, stroke_width=14)
    center += oval(720, 318, 417, 243, "none", stroke=gold, stroke_width=3)
    center += oval(720, 318, 408, 234, "none", stroke=copper, stroke_width=1.8)
    for idx in range(43):
        a = math.pi * (1.01 + idx * 0.98 / 42)
        center += c(
            round(720 + 395 * math.cos(a), 1),
            round(318 + 221 * math.sin(a), 1),
            3.5,
            ivory if idx % 2 else gold,
        )
    center += p("M548 143Q720 36 892 143L951 194Q720 112 489 194Z", night)
    center += c(720, 119, 92, night, stroke=gold, stroke_width=3) + c(
        720, 119, 80, blue, stroke=copper, stroke_width=2
    )
    center += c(720, 119, 69, ivory) + c(720, 119, 63, gold) + c(720, 119, 60, ivory)
    center += place(720, 127, moth(), 1.15)
    center += twin(
        glint(540, 154, 2.2, gold) + glint(515, 175, 1, mint) + glint(565, 136, 0.9, ivory), 720
    )
    center += letterart(
        font,
        "MOTHLIGHT",
        720,
        309,
        747,
        cream,
        track=22,
        curve=42,
        depth=10,
        stroke=37,
        tag="marquee",
    )
    # Red banner and etched folds
    banner = p("M489 408L344 451L389 482L379 539L553 474Z", red, night, 6)
    banner += lining("M466 423L362 454L402 481L390 525L528 477", 2.5, gold)
    banner += p("M437 497L533 470L530 517Z", brown, night, 5)
    center += twin(banner, 720)
    center += p("M429 401Q720 319 1011 401L998 502Q720 427 442 502Z", url("ribbon"), night, 9)
    center += lining("M430 401Q720 319 1010 401L998 502Q720 427 442 502Z", 3.5, gold)
    center += lining("M442 409Q720 331 998 409M451 490Q720 420 989 490", 2, ivory)
    center += letterart(
        font,
        "FAIR",
        720,
        441,
        228,
        ivory,
        track=130,
        curve=7,
        depth=5,
        stroke=24,
        ink=brown,
        edge=red,
        tag="fair",
    )
    ornament = (
        glint(509, 435, 2.2, ivory) + glint(479, 443, 0.98, gold) + glint(552, 427, 1.18, gold)
    )
    center += twin(ornament, 720)
    center += p("M552 522Q720 476 888 522L936 563Q720 526 504 563Z", petrol)
    center += p(
        "M533 517Q720 482 907 517L940 551Q953 588 903 608H538Q487 588 500 551Z", night, gold, 3
    )
    center += letterart(font, "DUSK TILL DAWN", 720, 571, 351, ivory, track=110, tag="time")
    center += twin(glint(531, 561, 1.3, mint) + lining("M562 588H696", 1.5, gold), 720) + glint(
        720, 588, 0.97, rose
    )

    critters = place(183, 387, fox(), 0.97) + place(1257, 387, owl(), 0.97)
    front = p(
        "M0 608Q201 687 420 627Q488 611 604 629Q720 655 837 629Q972 605 1136 647Q1281 676 1440 608V710H0Z",
        night,
    )
    front += lining(
        "M0 608Q201 687 420 627Q488 611 604 629Q720 655 837 629Q972 605 1136 647Q1281 676 1440 608",
        3,
        gold,
    )
    side = (
        place(39, 640, ref("sprig"), 1.08, 16)
        + place(257, 655, ref("sprig"), 0.82, 75)
        + place(438, 633, ref("sprig"), 0.76, 88)
    )
    side += place(385, 640, ref("sprig"), 0.58, -32)
    side += glint(616, 648, 0.8, mint) + glint(670, 649, 1.34, gold)
    front += twin(side, 720) + glint(720, 650, 2, ivory)
    border = rect(9, 9, 1422, 682, "none", 44, stroke=gold, stroke_width=4) + rect(
        19, 19, 1402, 662, "none", 35, stroke=copper, stroke_width=2
    )
    corners = p("M30 70Q23 21 77 30Q46 35 30 70Z", gold) + glint(43, 43, 1.1, ivory)
    border += twin(corners, 720) + g(twin(corners, 720), "translate(0 700) scale(1 -1)")
    layers = (
        g(sky, id="sky")
        + g(center, id="signboard")
        + g(critters, id="ushers")
        + g(front, id="hedge")
    )
    return svg(
        1440,
        700,
        rect(0, 0, 1440, 700, night, 50) + g(layers, clip_path=url("curtain")) + border,
        "Mothlight Fair · dusk till dawn. A fox in a top hat and a wide-eyed owl welcome you under a moonlit moth.",
        defs,
    )
