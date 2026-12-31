"""Typeset a private game roster using the actual shaped outlines. No external assets."""

from pathlib import Path
import json, subprocess, sys, os
from html import escape

here = Path(__file__).resolve().parent
font = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "art" / "PuffinPocket.ttf"
glyphry = os.environ.get("GLYPHRY", "glyphry")
names = json.loads((here / "names.json").read_text())
scene = (here / "meadow.svg").read_text()
scene = scene.replace("{NOTICE}", escape((font.parent / "RIGHTS.txt").read_text().strip()))
defs = {}


def run(text, attr="", spacing=0):
    j = json.loads(subprocess.check_output([glyphry, "paths", str(font), text]))
    assert not (j["shaped_missing"] or j["missing_direct"])
    pen = 0
    art = ""
    for i, g in enumerate(j["glyphs"]):
        path = j["paths"][str(g["id"])]
        pen += g["advance"] + (spacing if i else 0)
        if not path:
            continue
        key = "letter" + str(g["id"])
        defs[key] = f'<path id="{key}" d="{path}"/>'
        x = g["x"] + i * spacing
        art += f'<use href="#{key}" transform="translate({x} {g["y_offset"]})"/>'
    return f'<g transform="translate({-pen / 2} 0)" {attr}>{art}</g>', pen


def label(text, x, y, size, colour, spacing=0, maxwidth=999, outline=False):
    art, width = run(text, spacing=spacing)
    scale = min(size / 1000, maxwidth / width)
    name = escape(text)
    body = ""
    if outline:
        defs["headline"] = f'<g id="headline">{art}</g>'
        body = (
            '<use href="#headline" transform="translate(0 -65)" fill="#de6980" stroke="#de6980" stroke-width="135"/>'
            '<use href="#headline" fill="#fffbef" stroke="#fffbef" stroke-width="135"/>'
        )
    return (
        f'<g aria-label="{name}" fill="{colour}" stroke-linejoin="round" transform="translate({x} {y}) scale({scale:.6f} {-scale:.6f})">'
        f"{body}{art}</g>"
    )


scene = scene.replace("{BLOOM}", label("•", 0, 26, 100, "inherit"))
scene = scene.replace(
    "{TITLE}", label("Puffin Pocket", 600, 222, 135, "#1b4251", maxwidth=870, outline=True)
)
scene = scene.replace("{TAG}", label("SPRING EDITION", 600, 85, 30, "#236363", 125))
scene = scene.replace("{HERO}", label(names[0], 600, 760, 121, "#fffbee"))
for i, name in enumerate(names[1:]):
    scene = scene.replace("{NAME" + str(i) + "}", label(name, 0, 21, 73, "#193c4e", maxwidth=256))
scene = scene.replace("<!-- font paths -->", "\n".join(defs.values()))
assert "{" not in scene
out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("Pocket-Parade.svg")
out.write_text(scene)
