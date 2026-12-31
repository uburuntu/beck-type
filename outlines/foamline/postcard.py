"""Set the signwriter's original Foamline postcard from an exported font."""

import argparse
from io import BytesIO
from pathlib import Path
import subprocess

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb


def postcard(data):
    """Use HarfBuzz positions and outlines from the same binary, without installation."""
    card = Path(__file__).with_name("shore.svg").read_text(encoding="utf-8")
    shaping = hb.Font(hb.Face(data))
    font = TTFont(BytesIO(data))
    glyphs = font.getGlyphSet()

    def label(text, cx, bottom, width, shadow=False):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(shaping, buf)
        scale = width / sum(pos.x_advance for pos in buf.glyph_positions)
        commands = [
            f'<g aria-label="{text}" transform="translate({cx-width/2:g} {bottom:g}) '
            f'scale({scale} {-scale})">'
        ]
        x = 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if not info.codepoint:
                raise SystemExit(f"Missing glyph in {text!r} at {info.cluster}")
            pen = SVGPathPen(glyphs)
            glyphs[font.getGlyphName(info.codepoint)].draw(pen)
            d = pen.getCommands()
            color = ' fill="#dc5636"' if text[info.cluster] == "/" and not shadow else ""
            if d:
                commands.append(
                    f'<path transform="translate({x+pos.x_offset} {pos.y_offset})"'
                    f'{color} d="{d}"/>'
                )
            x += pos.x_advance
        commands.append("</g>")
        return "\n".join(commands)

    title = "TIDE / ПРИЛИВ"
    card = card.replace("<!--TITLE-->", label(title, 900, 265, 1600))
    card = card.replace("<!--SHADOW-->", label(title, 900, 265, 1600, shadow=True))
    for i in range(1, 10):
        card = card.replace(f"<!--0{i}-->", label(f"0{i}", 180 * i, 1116, 112))
    font.close()
    return card


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path, help="Fresh SVG path")
    parser.add_argument("--png", action="store_true", help="Render a PNG beside the SVG with Inkscape")
    args = parser.parse_args()
    png = args.output.with_suffix(".png")
    if args.output.suffix != ".svg":
        parser.error("Choose an output ending in .svg")
    if args.output.exists() or (args.png and png.exists()):
        parser.error("Choose fresh output paths")
    svg = postcard(args.font.read_bytes())
    with args.output.open("xb") as out:
        out.write(svg.encode("utf-8"))
    print(args.output)
    if args.png:
        subprocess.run(
            ["inkscape", args.output.absolute(), "--export-width=1800", "-o", png.absolute()],
            check=True,
        )
        print(png)


if __name__ == "__main__":
    main()
