"""Render an offline pair of bilingual paper illustrations with exact Glyphry shaping."""

import base64
import functools
import html
import re
import json
from pathlib import Path
from random import Random
import subprocess


def read(file):
    return Path(file).read_text()


def encoded(file):
    return base64.b64encode(Path(file).read_bytes()).decode("ascii")


rights = read("font/RIGHTS.txt").strip()
for parent in ("trial", "winter"):
    assert read(parent + "/RIGHTS.txt").strip() == rights


@functools.lru_cache(None)
def shape(folder, text):
    data = subprocess.check_output(["glyphry", "paths", f"{folder}/PuffinPocket.ttf", text])
    info = json.loads(data)
    assert not info["missing_direct"] and not info["shaped_missing"] and not info["unrendered"]
    return info


def label(folder, text, name, x, y, size, fill, shadow=None):
    info = shape(folder, text)
    glyphs = info["glyphs"]
    scale = size / info["upem"]
    width = sum(g["advance"] for g in glyphs)
    print(folder, text, "width", round(width * scale, 1))
    parts = ""
    for g in glyphs:
        path = info["paths"].get(str(g["id"]))
        if path:
            pos = g["x"] + g["x_offset"]
            parts += f'<path transform="translate({pos} {g["y_offset"]})" d="{path}"/>'
    start = x - width * scale / 2
    title = html.escape(text)
    key = f"{folder}-{name}"
    artwork = f'<g id="{key}" transform="translate({start:g} {y}) scale({scale:g} -{scale:g})">{parts}</g>'
    layers = f'<use href="#{key}" fill="{fill}"/>'
    if shadow:
        layers = f'<use href="#{key}" fill="{shadow}" transform="translate(1.5 7)"/>' + layers
    return f'<g aria-label="{title}"><title>{title}</title><defs>{artwork}</defs>{layers}</g>'


def make_scene(font):
    rng = Random(63)
    dust = ""
    for _ in range(95):
        x = rng.randrange(1100)
        y = rng.randrange(382)
        if 48 < x < 530 and 70 < y < 310:
            continue
        r = round(rng.uniform(1, 4.2), 1)
        opacity = round(rng.uniform(0.27, 0.95), 2)
        dust += f'<circle cx="{x}" cy="{y}" r="{r}" fill="#f5fded" opacity="{opacity}"/>'
    uses = lambda item, numbers: "".join(
        f'<use href="#{item}" transform="translate({x} {y}) scale({scale})"/>'
        for x, y, scale in numbers
    )
    pines = uses(
        "pine",
        [
            (-1, 467, 1.14),
            (49, 470, 0.91),
            (101, 448, 0.60),
            (150, 435, 0.42),
            (435, 433, 0.43),
            (461, 428, 0.48),
            (508, 421, 0.56),
            (547, 420, 0.48),
            (949, 444, 0.84),
            (1007, 435, 0.61),
            (1078, 417, 1.12),
        ],
    )
    twinkle = uses(
        "twinkle",
        [
            (57, 117, 1.25),
            (116, 58, 0.51),
            (365, 65, 1.14),
            (539, 106, 0.70),
            (516, 340, 0.65),
            (627, 39, 0.55),
            (1090, 150, 1.12),
            (956, 41, 0.66),
            (1028, 219, 0.70),
            (409, 346, 0.76),
        ],
    )
    words = label(font, "Miri!", "name", 295, 227, 221, "#fff6d7", "#c26454")
    words += label(font, "Ёжик Мири", "russian", 286, 300, 72, "#ffe19c", "#30546b")
    words += label(font, "One more ride?", "ride", 264, 515, 49, "#144661")
    words += label(font, "Ещё раз?", "again", 264, 562, 43, "#a54138")
    return (
        read("scene.svg.in")
        .replace("@NAME@", font)
        .replace("@WORDS@", words)
        .replace("@NOTICE@", rights)
        .replace("@SNOW@", dust)
        .replace("@FLARES@", twinkle)
        .replace("@PINES@", pines)
    )


if __name__ == "__main__":
    winter = make_scene("trial")
    Path("Miri.svg").write_text(winter)
    if Path("proof.html.in").exists():
        original = re.search(r'<g id="button"><path d="([^"]+)', read("before.svg")).group(1)
        flake = re.search(r'<g id="button"><path d="([^"]+)', read("snow.svg")).group(1)
        proof = (
            read("proof.html.in")
            .replace("@BUTTON@", original)
            .replace("@FLAKE@", flake)
            .replace("@WINTER@", encoded("trial/PuffinPocket.ttf"))
            .replace("@PLAIN@", encoded("font/PuffinPocket.ttf"))
            .replace("@NOTICE@", rights)
            .replace("@ART2@", encoded("Miri.svg"))
            .replace("@ART1@", base64.b64encode(make_scene("font").encode()).decode())
        )
        Path("Miri.html").write_text(proof)
