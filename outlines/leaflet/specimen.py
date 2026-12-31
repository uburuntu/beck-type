"""One page of every mapped character in reading order."""

import json
import subprocess
import sys
from pathlib import Path

font = Path(sys.argv[1])
dest = Path(sys.argv[2])
if dest.exists():
    raise FileExistsError(dest)
paper = "#FAECC7"
green = "#103D35"
red = "#AC3322"
brass = "#AD7D34"
out = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1360" viewBox="0 0 1280 1360">',
    "<title>Leaflet • all characters</title>",
    f'<rect width="1280" height="1360" fill="{paper}"/>',
    f'<rect x="26" y="26" width="1228" height="1308" rx="5" fill="none" stroke="{green}" stroke-width="3"/>',
]


def label(row, x, y, em, tracking, color, lang="en"):
    d = json.loads(subprocess.check_output(["glyphry", "paths", font, row, "--language", lang]))
    glyphs = d["glyphs"]
    assert len(glyphs) == len(row)
    width = sum(g["advance"] for g in glyphs) + tracking * (len(glyphs) - 1)
    scale = em / d["upem"]
    offset = x - scale * width / 2
    assert offset > 45, (row, offset)
    out.append(
        f'<g aria-label="{row}" transform="translate({offset:.3f} {y}) scale({scale} {-scale})" fill="{color}">'
    )
    for j, g in enumerate(glyphs):
        path = d["paths"][str(g["id"])]
        if path:
            out.append(
                f'<path transform="translate({g["x"] + tracking * j} {g["y_offset"]})" d="{path}"/>'
            )
    out.append("</g>")


def rule(y):
    out.append(f'<path fill="none" stroke="{brass}" stroke-width="2" d="M82 {y}H1198"/>')
    for x in (82, 1198):
        out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{brass}"/>')


latin = ["ABCDEFGHIJKLM", "NOPQRSTUVWXYZ"]
ru = ["АБВГДЕЁЖЗИЙ", "КЛМНОПРСТУФ", "ХЦЧШЩЪЫЬЭЮЯ"]
figures = ["0123456789", ". , : · ! ? ' - — / + ✿"]
coverage = "".join(latin + ru + figures)
expected = json.loads((font.parent / "project.json").read_text())["required"]
assert set(coverage) == set(expected)
label("LEAFLET", 640, 175, 154, 26, red)
for x in [222, 1058]:
    label("✿", x, 149, 81, 0, green)
rule(221)
for j, row in enumerate(latin):
    label(row, 640, 352 + j * 136, 120, 65, green)
rule(542)
for j, row in enumerate(ru):
    label(row, 640, 676 + j * 132, 120, 70, green, "ru")
rule(1005)
label(figures[0], 640, 1130, 123, 108, red)
label(figures[1], 640, 1263, 115, 67, green)
out.append("</svg>")
dest.write_text("\n".join(out) + "\n")
