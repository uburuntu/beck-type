"""Set the Orbit Ticket shop from a 1000-unit TrueType export."""

import argparse
from io import BytesIO
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb


def shop(data):
    # The illustration reserves an empty, labelled group for each display run.
    root = ET.parse(Path(__file__).with_name("saturn.svg")).getroot()
    namespace = "http://www.w3.org/2000/svg"
    ET.register_namespace("", namespace)
    shaping = hb.Font(hb.Face(data))
    with TTFont(BytesIO(data)) as font:
        if font["head"].unitsPerEm != 1000:
            raise SystemExit("Orbit Ticket needs 1000 units per em")
        glyphs = font.getGlyphSet()
        for group in root.findall(".//{*}g[@aria-label]"):
            text = group.get("aria-label")
            tracking = int(group.get("data-tracking", "0"))
            buf = hb.Buffer()
            buf.add_str(text)
            buf.guess_segment_properties()
            hb.shape(shaping, buf)
            x = 0
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
                if not info.codepoint:
                    raise SystemExit(f"Missing glyph in {text!r} at {info.cluster}")
                pen = SVGPathPen(glyphs)
                glyphs[font.getGlyphName(info.codepoint)].draw(pen)
                d = pen.getCommands()
                if d:
                    move = f"translate({x + pos.x_offset} {pos.y_offset})"
                    ET.SubElement(group, f"{{{namespace}}}path", transform=move, d=d)
                x += pos.x_advance + tracking
    return ET.tostring(root, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path, help="Fresh SVG path")
    parser.add_argument("--png", action="store_true", help="Also render a 960 px preview in Inkscape")
    args = parser.parse_args()
    png = args.output.with_suffix(".png")
    if args.output.suffix != ".svg":
        parser.error("Choose an output ending in .svg")
    if args.output.exists() or (args.png and png.exists()):
        parser.error("Choose fresh output paths")
    svg = shop(args.font.read_bytes())
    with args.output.open("xb") as out:
        out.write(svg)
    print(args.output)
    if args.png:
        subprocess.run(
            ["inkscape", args.output.absolute(), "--export-width=960", "-o", png.absolute()],
            check=True,
        )
        print(png)
