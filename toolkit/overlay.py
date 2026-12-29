"""Small, static outline proof for the first changed line of a diff report."""
from html import escape
from unicodedata import bidirectional

from fontTools.pens.boundsPen import ControlBoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.teePen import TeePen
from fontTools.pens.transformPen import TransformPen

from .fonts import read_font


def _number(value):
    return f"{value:.3f}".rstrip("0").rstrip(".")


def overlay(report, inputs):
    """Share a 1000-unit em, pen origin and baseline across both shaped runs."""
    match = next(((i, row) for i, row in enumerate(report["lines"], 1)
                  if any(c["changes"] for c in row["clusters"])), None)
    if not match:
        return ""
    index, row = match
    if len(row["text"]) > 128 or any(len(raw) > 16_777_216 for raw in inputs):
        return ""
    # The report groups clusters in logical order, keeping glyph order within each.
    direction = next((bidirectional(c) for c in row["text"] if bidirectional(c) in ("R", "AL", "L")), "L")
    groups = row["clusters"] if direction == "L" else row["clusters"][::-1]
    layers = []
    left = right = top = bottom = size = 0
    for role, raw in zip(("before", "after"), inputs, strict=True):
        if sum(len(c[role]) for c in groups) > 128:
            return ""
        with read_font(raw) as font:
            scale = 1000 / report[role]["upem"]
            glyphs = font.getGlyphSet()
            bounds = ControlBoundsPen(glyphs)
            x = y = 0
            paths = []
            for group in groups:
                for glyph in group[role]:
                    dx, dy = glyph["offset"]
                    matrix = (scale, 0, 0, -scale, (x + dx) * scale, -(y + dy) * scale)
                    pen = SVGPathPen(glyphs, ntos=_number)
                    glyphs[glyph["glyph"]].draw(TransformPen(TeePen(pen, bounds), matrix))
                    path = pen.getCommands()
                    size += len(path)
                    if size > 250_000:
                        return ""
                    if path:
                        paths.append(f'<path d="{path}" vector-effect="non-scaling-stroke"/>')
                    x += glyph["advance"][0]
                    y += glyph["advance"][1]
            if bounds.bounds:
                x0, y0, x1, y1 = bounds.bounds
                left, right = min(left, x0, x * scale), max(right, x1, x * scale)
                top, bottom = min(top, y0), max(bottom, y1)
            layers.append("".join(paths))
    if not size:
        return ""
    width, height = right - left + 200, bottom - top + 200
    box = " ".join(map(_number, (left - 100, top - 100, width, height)))
    return f"""<section aria-labelledby="overlay-title">
<h2 id="overlay-title">Outline overlay · Line {index}</h2>
<p>The gray fill shows the original shapes and <b style="color:#b13113">vermilion</b> traces the new outlines.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Outline comparison">
<svg role="img" aria-label="{escape(row["text"])}" viewBox="{box}"
 style="display:block;width:100%;min-width:{round(width * .045)}px;max-height:240px">
<path d="M{_number(left)} 0H{_number(right)}" stroke="#c9ceca" vector-effect="non-scaling-stroke"/>
<g fill="#66706b">{layers[0]}</g>
<g fill="#b13113" fill-opacity=".18" stroke="#b13113" stroke-width="1.5">{layers[1]}</g>
</svg></div></section>"""
