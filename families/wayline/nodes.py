"""Opt-in labels with a bracket cap at each end and one framed glyph per cell."""
from dataclasses import dataclass
from string import ascii_letters, digits

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

from toolkit.opentype import add_cell_feature, bounded_span
from . import arrows

TAG = "ss10"
MAX = 12
ALPHABET = ascii_letters + digits
CELLS = "[" + ALPHABET + " ]"
# These glyphs can enter the bracket run through an earlier upstream lookup.
_ALTERNATES = {
    600: ("a.alt01", "g.alt01", "zero.alt01", "zero.alt02"),
    500: ("zero.zero", "zero.ss02"),
}


def glyph(char):
    return f"wayline.node{ord(char):02X}"


GLYPHS = tuple(map(glyph, CELLS))


def glyphs(design):
    return GLYPHS + tuple("wayline.node." + alt for alt in _ALTERNATES[design.cell])


@dataclass(frozen=True)
class Frame:
    bottom: int
    top: int
    stroke: int
    inset: int
    offset: int


def frame(design, weight):
    """Outer edges straddle the arrow axis. Offset centers the source's ink."""
    if design.cell == 600:
        return Frame(design.axis - 534, design.axis + 534, 52 if weight == 400 else 68, 162, 89)
    return Frame(design.axis - 471, design.axis + 471, 46 if weight == 400 else 58, 135, 116)


def _draw(pen, info, design, cap):
    cell, overlap = design.cell, design.overlap
    lo, hi, width, radius = info.bottom, info.top, info.stroke, info.inset

    # Chamfer the overhangs as for arrows, leaving full thickness to the edge.
    def join(y):
        return [(0, y), (-overlap, y + overlap), (-overlap, y + width - overlap), (0, y + width)]

    if cap:
        # Draw a single clockwise contour, starting on the lower rail.
        if cap == "]":
            pen = TransformPen(ReverseContourPen(pen), (-1, 0, 0, 1, cell, 0))
        x = info.inset
        pen.moveTo((cell, lo))
        pen.lineTo((x + radius, lo))
        pen.qCurveTo((x, lo), (x, lo + radius))
        pen.lineTo((x, hi - radius))
        pen.qCurveTo((x, hi), (x + radius, hi))
        for u, v in reversed(join(hi - width)):
            pen.lineTo((cell - u, v))
        pen.lineTo((x + radius, hi - width))
        pen.qCurveTo((x + width, hi - width), (x + width, hi - radius))
        pen.lineTo((x + width, lo + radius))
        pen.qCurveTo((x + width, lo + width), (x + radius, lo + width))
        for u, v in reversed(join(lo)[1:]):
            pen.lineTo((cell - u, v))
        pen.closePath()
        return
    for y in (lo, hi - width):
        edge = join(y)
        pen.moveTo(edge[0])
        for point in edge[1:]:
            pen.lineTo(point)
        for u, v in reversed(edge):
            pen.lineTo((cell - u, v))
        pen.closePath()


def install(font, design=arrows.PLEX):
    """Install ss10 independently of ss06, retaining the original text metrics."""
    weight = font["OS/2"].usWeightClass
    if ("fvar" in font or font["head"].unitsPerEm != 1000 or weight not in (400, 700)
            or design.cell not in _ALTERNATES):
        raise ValueError("Wayline nodes require a supported static 1000 UPM source")
    cmap = font.getBestCmap()
    source = [cmap.get(ord(c)) for c in CELLS] + list(_ALTERNATES[design.cell])
    if (len(set(source)) != len(source)
            or any(font["hmtx"].metrics.get(g, (0,))[0] != design.cell for g in source)):
        raise ValueError(f"Expected {design.cell}-unit label cells and native alternates")
    targets = glyphs(design)
    if (set(targets).intersection(font.getGlyphOrder())
            or any(r.FeatureTag == TAG for r in font["GSUB"].table.FeatureList.FeatureRecord)):
        raise ValueError("Wayline node glyphs or ss10 already in use")

    names = dict(zip(source, targets, strict=True))
    info = frame(design, weight)
    glyf = font["glyf"]
    glyphset = font.getGlyphSet()
    caps = {cmap[ord(c)]: c for c in "[]"}
    for original, target in names.items():
        pen = TTGlyphPen(None)
        _draw(pen, info, design, caps.get(original))
        if original not in caps and original != cmap[ord(" ")]:
            # Decompose first so the i and j in Narrow keep their original dots.
            # Instructions tied to the old coordinate grid cannot follow the fit.
            record = DecomposingRecordingPen(glyphset)
            glyphset[original].draw(record)
            record.replay(TransformPen(pen, (.92, 0, 0, .80, design.cell * .04, info.offset)))
        drawing = pen.glyph()
        drawing.recalcBounds(glyf)
        glyf[target] = drawing
        font["hmtx"][target] = design.cell, drawing.xMin
    font.setGlyphOrder(glyf.glyphOrder)
    font["maxp"].numGlyphs = len(glyf.glyphOrder)
    left, right = caps
    interior = {name: out for name, out in names.items() if name not in (left, right)}
    edge = {name: out for name, out in interior.items() if name != cmap[ord(" ")]}
    add_cell_feature(font, TAG, "Wayline nodes", bounded_span(
        {left: names[left]}, interior, {right: names[right]}, MAX, edge=edge))
