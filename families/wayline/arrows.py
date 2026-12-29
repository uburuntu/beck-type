"""The opt-in Wayline arrow alphabet for IBM Plex Mono Regular and Bold.

RULES maps each complete ASCII token to its output glyph names, one per
source character. BLOCKERS forbid matches inside longer operator runs.
GLYPHS is the ordered set of added, unencoded outlines. Coordinates below
are design units on the source's 1000-unit em and 600-unit cell.
"""
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from toolkit.opentype import CellRule, add_cell_feature


FEATURE = "ss06"
BLOCKERS = "<>-=!"
START, MIDDLE, RIGHT, LEFT = GLYPHS = (
    "wayline.start", "wayline.middle", "wayline.right", "wayline.left",
)
RULES = {
    "-->": (START, MIDDLE, RIGHT),
    "---->": (START, MIDDLE, MIDDLE, MIDDLE, RIGHT),
    "<-->": (LEFT, MIDDLE, MIDDLE, RIGHT),
}

CELL = 600
AXIS = 305  # Match the mathematical operators, slightly below the cap center.
OVERLAP = 20  # Per side of a join to absorb fractional cell placement.
HALF_STROKE = {400: 36, 700: 60}


def _outlines(weight):
    # Tail inset, inner junction, inside and outside ends of
    # the top wing, tip. The broader Bold wing has a deeper open notch.
    inset, neck, inner, outer, tip = {
        400: (100, 382, (150, 542), (198, 595), 518),
        700: (88, 312, (130, 526), (210, 610), 532),
    }[weight]
    half = HALF_STROKE[weight]
    lo, hi = AXIS - half, AXIS + half
    # Full thickness to the exact cell edge. Chamfer the overhang at 45°
    # so antialiasing two overlapping strokes doesn't thicken every seam.
    edge = [(0, lo), (-OVERLAP, lo + OVERLAP), (-OVERLAP, hi - OVERLAP), (0, hi)]
    upper = [(neck, hi), inner, outer]
    right = edge + upper + [(tip, AXIS)] + [(x, 2 * AXIS - y) for x, y in reversed(upper)]
    end = [(CELL - x, y) for x, y in reversed(edge)]
    return {
        START: [(inset, lo), (inset, hi)] + end,
        MIDDLE: edge + end,
        RIGHT: right,
        LEFT: [(CELL - x, y) for x, y in reversed(right)],
    }


def check_joins(font: TTFont) -> int:
    """Check the shaft and both overhangs at each join in a compiled font."""
    half = HALF_STROKE.get(font["OS/2"].usWeightClass)
    if half is None or not 0 < OVERLAP < half:
        raise ValueError("WAYLINE_JOIN: unsupported stroke or overlap")
    count = 0
    for token, names in RULES.items():
        for index, (left, right) in enumerate(zip(names, names[1:]), start=1):
            for name, edge, direction in ((left, CELL, 1), (right, 0, -1)):
                message = f"WAYLINE_JOIN: {token} join {index}, {name}"
                if name not in font["glyf"] or name not in font["hmtx"].metrics:
                    raise ValueError(f"{message}: missing glyph or metrics")
                glyph = font["glyf"][name]
                if glyph.numberOfContours != 1 or any(not (flag & 1) for flag in glyph.flags):
                    raise ValueError(f"{message}: expected one straight-edged contour")
                if font["hmtx"][name] != (CELL, min(x for x, _ in glyph.coordinates)):
                    raise ValueError(f"{message}: incorrect advance or side bearing")
                # Express both seams as signed distances outwards from the cell.
                actual = sorted((direction * (x - edge), y - AXIS)
                                for x, y in glyph.coordinates if direction * (x - edge) >= 0)
                expected = [(0, -half), (0, half), (OVERLAP, OVERLAP - half), (OVERLAP, half - OVERLAP)]
                if actual != expected:
                    raise ValueError(f"{message}: expected {expected}, got {actual}")
            count += 1
    return count


def _rules(names):
    """Guard both ends against partial matches in longer operator runs."""
    blockers = [names[c] for c in BLOCKERS]
    yield CellRule([{names[c]: names[c] for c in "-<"}], before=[blockers], ignore=True)
    for token, output in RULES.items():
        cells = [{names[char]: glyph} for char, glyph in zip(token, output, strict=True)]
        yield CellRule(cells[:1], after=[list(cell) for cell in cells[1:]] + [blockers], ignore=True)
        yield CellRule(cells)


def add_arrows(font: TTFont) -> None:
    """Append the four arrow outlines and register ss06 in place, once."""
    weight = font["OS/2"].usWeightClass
    cmap = font.getBestCmap()
    names = {c: cmap[ord(c)] for c in BLOCKERS}
    if (font["head"].unitsPerEm != 1000 or weight not in (400, 700)
            or any(font["hmtx"][name][0] != CELL for name in names.values())):
        raise ValueError("Expected a Regular or Bold Plex Mono source")
    records = font["GSUB"].table.FeatureList.FeatureRecord
    if set(GLYPHS).intersection(font.getGlyphOrder()) or any(r.FeatureTag == FEATURE for r in records):
        raise ValueError("Wayline glyph names or ss06 already in use")

    glyf = font["glyf"]
    for name, points in _outlines(weight).items():
        pen = TTGlyphPen(None)
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        font["hmtx"][name] = CELL, glyph.xMin
    font.setGlyphOrder(glyf.glyphOrder)
    font["maxp"].numGlyphs = len(glyf.glyphOrder)
    add_cell_feature(font, FEATURE, "Wayline arrows", _rules(names))
