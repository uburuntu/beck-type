"""Assemble one private, offline Roller Daze HTML from the accepted TTF and live art."""

import base64
import html
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ET.register_namespace("", "http://www.w3.org/2000/svg")


def data(mime, content):
    return f"data:{mime};base64," + base64.b64encode(content).decode("ascii")


def sprites(art):
    flyer = ET.parse(art / "flyer.svg").getroot()
    pieces = ET.parse(HERE / "prizes.svg").getroot()

    def part(root, name):
        node = root.find(f".//*[@id='{name}']")
        if node is None:
            raise ValueError(f"Missing drawing {name}")
        return ET.tostring(node, encoding="unicode")

    def sprite(bounds, body, defs=""):
        x, y, w, h = bounds
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" '
            f'width="{w * 2}" height="{h * 2}"><defs>{defs}</defs>{body}</svg>'
        )
        return data("image/svg+xml", svg.encode())

    boot = ET.parse(art / "skate.svg").getroot()
    # Replace the flyer's tilt with a rotation about the rolling wheel contact line.
    del boot.attrib["transform"]
    refs = "".join(part(flyer, key) for key in ["wheel", "lace", "spark", "inkdots", "peaches"])
    return {
        "skate": sprite((250, 480, 700, 630), ET.tostring(boot, encoding="unicode"), refs),
        "palm": sprite((-192, -136, 376, 518), part(flyer, "palm")),
        "star": sprite((-104, -104, 208, 208), part(pieces, "star"), part(flyer, "spark")),
        "cone": sprite((-104, -104, 208, 208), part(pieces, "cone")),
    }


def assemble(studio, output):
    source = studio / "03-shine"
    art = HERE.parents[1] / "outlines/sunwheel/art"
    text = (HERE / "index.html").read_text(encoding="utf-8")
    for key, value in {
        "CSS": (HERE / "style.css").read_text(),
        "FONT": data("font/ttf", (source / "Sunwheel.ttf").read_bytes()),
        "NOTICE": html.escape((source / "RIGHTS.txt").read_text().strip()),
        "SPRITES": json.dumps(sprites(art), separators=(",", ":")),
        "SCENE": (HERE / "scene.js").read_text(),
        "GAME": (HERE / "game.js").read_text(),
    }.items():
        text = text.replace("{{" + key + "}}", value)
    with output.open("x", encoding="utf-8") as file:
        file.write(text)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python3 -B build.py STUDIO-DIR GAME.html")
    assemble(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
