"""Embed artwork, rights and the actual approved TrueType in a single private file."""

import base64
import json
import random
import sys
from pathlib import Path

base = Path(__file__).resolve().parent
target = Path(sys.argv[1])


def read(file):
    return (base / file).read_text(encoding="utf-8")


def vector(name):
    return read("art/" + name + ".svg")


def toy(n, id, lean, edge, ink):
    out = read("toy.html")
    for k, v in zip(
        ("drawing", "id", "n", "lean", "edge", "ink"), (vector(id), id, n, lean, edge, ink)
    ):
        out = out.replace("@" + k, str(v))
    return out


def stars():
    rng = random.Random(3246)
    spots = []
    for i in range(98):
        x = rng.randrange(145, 1295)
        y = rng.randrange(165, 570)
        spots.append(
            f'<circle class="faint" fill="#ffebb1" cx="{x}" cy="{y}" r="{rng.choice([1.6, 2.2, 3, 3.9])}"/>'
        )
    for x, y, s in [
        (554, 355, 0.8),
        (150, 449, 0.8),
        (96, 304, 0.67),
        (1290, 454, 0.84),
        (1019, 409, 0.8),
        (980, 588, 0.65),
        (472, 399, 0.65),
        (436, 551, 0.7),
        (962, 333, 1),
        (724, 551, 0.9),
        (299, 189, 0.67),
        (974, 192, 0.5),
        (526, 586, 0.6),
        (1277, 222, 0.73),
    ]:
        spots.append(
            f'<use class="faint" href="#twinkle" fill="#ffeb92" transform="translate({x} {y}) scale({s})"/>'
        )
    return "".join(spots)


toys = (
    toy(0, "dragon", -3, "#168b88", "#0d6267")
    + toy(1, "pilot", 1, "#e44857", "#43284e")
    + toy(2, "bunny", 3, "#ee6483", "#ad3150")
)
font = base64.b64encode((target / "final" / "PuffinPocket.ttf").read_bytes()).decode()
notice = (target / "RIGHTS.txt").read_text().strip()
src = read("pocket.html")
for name, value in dict(
    PALETTE=vector("palette"),
    SHOP=vector("shop"),
    BOX=vector("parcel"),
    MASTHEAD=vector("masthead"),
    TOYS=toys,
    STARS=stars(),
    FONT=font,
    NOTICE=notice,
).items():
    src = src.replace("{{" + name + "}}", value)
(target / "index.html").write_text(src, encoding="utf-8")

report = json.loads((target / "verified.json").read_text())
specimen = read("letterbox.html")
for key, value in dict(
    FONT=font,
    PALETTE=vector("palette"),
    PILOT=vector("pilot"),
    NOTICE=notice,
    CHARS=json.dumps(report["chars"], ensure_ascii=False),
).items():
    specimen = specimen.replace("{{" + key + "}}", value)
(target / "letterbox.html").write_text(specimen, encoding="utf-8")
