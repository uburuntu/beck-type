"""A tide chart printed with the two original drawings from the editor."""
from math import sin
from pathlib import Path
from string import Template

from fontTools.pens.svgPathPen import SVGPathPen

from toolkit.fonts import read_font
from toolkit.workbench import CONTROL, LOG


HERE = Path(__file__).parent


def plate(data):
    with read_font(data) as font:
        glyphs = font.getGlyphSet()
        cuts = []
        for char in "O0":
            pen = SVGPathPen(glyphs)
            glyphs[font.getBestCmap()[ord(char)]].draw(pen)
            cuts.append(pen.getCommands())

    # Reflect the *same* two drawings in narrow strips. A different horizontal
    # offset on each strip keeps the reading above the water perfectly still.
    strips = []
    for i in range(24):
        y = 388 + 7 * i
        dx = round((5 + i * 1.5) * sin(i * 2.33) + 4 * sin(i * 1.17))
        strips.append(f'<svg x="0" y="{y}" width="740" height="{5 - i // 7}" '
                      f'viewBox="0 {y} 740 {5 - i // 7}" overflow="hidden">'
                      f'<use href="#pair" transform="translate({dx} 766) scale(1 -1)"/></svg>')
    ticks = ''.join(f'M0 {y}h{46 if i % 10 == 0 else 28 if i % 5 == 0 else 16}'
                    for i, y in enumerate(range(24, 550, 8)))
    return f'''<g id="pair" fill="currentColor">
    <path transform="translate(114 370) scale(.44 -.44)" d="{cuts[0]}"/>
    <path transform="translate(390 370) scale(.44 -.44)" d="{cuts[1]}"/>
  </g>
  <path d="{ticks}" stroke="currentColor" stroke-width="2"/>
  <path d="M0 384H740" stroke="currentColor" stroke-width="2"/>
  <path fill="var(--flare)" d="M0 371l23 13-23 13zm740 0-23 13 23 13z"/>
  {''.join(strips)}'''


def render(out):
    page = Template((HERE / "challenge.html").read_text(encoding="utf8")).substitute(
        mark=(HERE / "monogram.html").read_text(encoding="utf8"),
        plate=plate(out.files[Path("site/workbench/source/IBMPlexMono-Regular.ttf")]),
        log=LOG, control=CONTROL, css=(HERE / "challenge.css").read_text(encoding="utf8"),
        js=(HERE / "return.js").read_text(encoding="utf8") + "\n" +
           (HERE / "challenge.js").read_text(encoding="utf8"))
    out.add("site/challenge/index.html", page.encode())
