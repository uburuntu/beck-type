"""The opt-in Wayline arrow alphabet for fixed-pitch Regular and Bold faces.

RULES maps each complete ASCII token to its output glyph names, one per
source character. BLOCKERS forbid matches inside longer operator runs.
GLYPHS is the ordered set of added, unencoded outlines. Coordinates below
are design units on a 1000-unit em. The optical fit belongs to each source.
"""
from dataclasses import dataclass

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


@dataclass(frozen=True)
class ArrowHead:
    half_stroke: int
    inset: int
    neck: int
    inner: tuple[int, int]
    outer: tuple[int, int]
    tip: int


@dataclass(frozen=True)
class Design:
    cell: int
    axis: int
    overlap: int
    regular: ArrowHead
    bold: ArrowHead

    def head(self, weight):
        if weight not in (400, 700):
            raise ValueError("Wayline requires a static Regular or Bold source")
        return self.regular if weight == 400 else self.bold


PLEX = Design(
    cell=600, axis=305, overlap=20,
    regular=ArrowHead(36, 100, 382, (150, 542), (198, 595), 518),
    bold=ArrowHead(60, 88, 312, (130, 526), (210, 610), 532),
)
CELL = PLEX.cell


def _outlines(weight, design):
    head = design.head(weight)
    cell, axis, overlap = design.cell, design.axis, design.overlap
    lo, hi = axis - head.half_stroke, axis + head.half_stroke
    # Full thickness to the exact cell edge. Chamfer the overhang at 45°
    # so antialiasing two overlapping strokes doesn't thicken every seam.
    edge = [(0, lo), (-overlap, lo + overlap), (-overlap, hi - overlap), (0, hi)]
    upper = [(head.neck, hi), head.inner, head.outer]
    right = edge + upper + [(head.tip, axis)] + [(x, 2 * axis - y) for x, y in reversed(upper)]
    end = [(cell - x, y) for x, y in reversed(edge)]
    return {
        START: [(head.inset, lo), (head.inset, hi)] + end,
        MIDDLE: edge + end,
        RIGHT: right,
        LEFT: [(cell - x, y) for x, y in reversed(right)],
    }


def check_joins(font: TTFont, design=PLEX) -> int:
    """Check the shaft and both overhangs at each join in a compiled font."""
    half = design.head(font["OS/2"].usWeightClass).half_stroke
    overlap = design.overlap
    if not 0 < overlap < half:
        raise ValueError("WAYLINE_JOIN: unsupported stroke or overlap")
    count = 0
    for token, names in RULES.items():
        for index, (left, right) in enumerate(zip(names, names[1:]), start=1):
            for name, edge, direction in ((left, design.cell, 1), (right, 0, -1)):
                message = f"WAYLINE_JOIN: {token} join {index}, {name}"
                if name not in font["glyf"] or name not in font["hmtx"].metrics:
                    raise ValueError(f"{message}: missing glyph or metrics")
                glyph = font["glyf"][name]
                if glyph.numberOfContours != 1 or any(not (flag & 1) for flag in glyph.flags):
                    raise ValueError(f"{message}: expected one straight-edged contour")
                if font["hmtx"][name] != (design.cell, min(x for x, _ in glyph.coordinates)):
                    raise ValueError(f"{message}: incorrect advance or side bearing")
                # Express both seams as signed distances outwards from the cell.
                actual = sorted((direction * (x - edge), y - design.axis)
                                for x, y in glyph.coordinates if direction * (x - edge) >= 0)
                expected = [(0, -half), (0, half), (overlap, overlap - half), (overlap, half - overlap)]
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


def add_arrows(font: TTFont, design=PLEX) -> None:
    """Keep Pairwise profile version 2 on its three-token, four-outline contract."""
    install(font, design, BLOCKERS, _rules, outlines)


def outlines(weight, design):
    """One or more closed contours per glyph."""
    return {name: [points] for name, points in _outlines(weight, design).items()}


def install(font, design, blockers, rules, draw):
    weight = font["OS/2"].usWeightClass
    cmap = font.getBestCmap()
    names = {c: cmap.get(ord(c)) for c in blockers}
    if ("fvar" in font or font["head"].unitsPerEm != 1000 or weight not in (400, 700)
            or any(not name or font["hmtx"][name][0] != design.cell for name in names.values())):
        raise ValueError(f"Expected static Regular or Bold with 1000 UPM and {design.cell}-unit operators")
    records = font["GSUB"].table.FeatureList.FeatureRecord
    drawings = draw(weight, design)
    if set(drawings).intersection(font.getGlyphOrder()) or any(r.FeatureTag == FEATURE for r in records):
        raise ValueError("Wayline glyph names or ss06 already in use")

    glyf = font["glyf"]
    for name, contours in drawings.items():
        pen = TTGlyphPen(None)
        for points in contours:
            pen.moveTo(points[0])
            for point in points[1:]:
                pen.lineTo(point)
            pen.closePath()
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        font["hmtx"][name] = design.cell, glyph.xMin
    font.setGlyphOrder(glyf.glyphOrder)
    font["maxp"].numGlyphs = len(glyf.glyphOrder)
    add_cell_feature(font, FEATURE, "Wayline arrows", rules(names))
