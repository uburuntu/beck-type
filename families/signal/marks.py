"""Signal's fixed-pitch progress, trend and status marks for IBM Plex Mono.

The sparkline uses ten heights, a rounded segment for each ordered pair
of heights and a dot for the final value. All ten billion series fit in
110 data glyphs. No ligatures, substitutions across lines or private Unicode.
"""
from collections.abc import Iterable
from math import hypot, sqrt

from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from toolkit.opentype import CellRule, add_cell_feature


FEATURES = {"bars": "ss07", "sparks": "ss08", "status": "ss09"}
CELL = 600
CENTER = CELL // 2
AXIS = 349
LEVELS = tuple(25 + 72 * i for i in range(10))
OPEN, CLOSE = "signal.open", "signal.close"
FILLS = {"#": "signal.fill", "-": "signal.empty"}
BADGES = {"+": "signal.check", "-": "signal.cross", "!": "signal.alert"}
LEFT, RIGHT = "signal.left", "signal.right"
DOTS = tuple(f"signal.dot{i}" for i in range(10))
SEGMENTS = tuple(tuple(f"signal.line{i}{j}" for j in range(10)) for i in range(10))
BLEED = 16


def glyphs_for(token):
    """Return the expected glyph sequence for one complete standalone token."""
    if len(token) == 3 and token[0] == "(" and token[-1] == ")" and token[1] in BADGES:
        return LEFT, BADGES[token[1]], RIGHT
    if len(token) == 12 and token[0] == "[" and token[-1] == "]":
        cells = token[1:-1]
        if set(cells) <= FILLS.keys() and "-#" not in cells:
            return (OPEN, *(FILLS[c] for c in cells), CLOSE)
        if cells.isascii() and cells.isdigit():
            values = list(map(int, cells))
            lines = (SEGMENTS[i][j] for i, j in zip(values, values[1:]))
            return (OPEN, *lines, DOTS[values[-1]], CLOSE)
    raise ValueError(f"SIGNAL_TOKEN: {token!r}")


def _polygon(pen, *points):
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()


def _mirror(pen):
    return TransformPen(ReverseContourPen(pen), (-1, 0, 0, 1, CELL, 0))


def _cap(pen, x, y, dx, dy):
    """A clockwise semicircle from (x - dy, y + dx) through (x + dx, y + dy)."""
    k = sqrt(2) - 1
    pen.qCurveTo((x - dy + k*dx, y + dx + k*dy), (x + dx - k*dy, y + dy + k*dx),
                 (x + dx, y + dy))
    pen.qCurveTo((x + dx + k*dy, y + dy - k*dx), (x + dy + k*dx, y - dx + k*dy),
                 (x + dy, y - dx))


def _dot(pen, height, radius):
    pen.moveTo((CENTER, height + radius))
    _cap(pen, CENTER, height, radius, 0)
    _cap(pen, CENTER, height, -radius, 0)
    pen.closePath()


def _segment(pen, start, end, radius):
    # A round-capped stroke reaches from this cell's center to its neighbor's.
    # Using the unit tangent keeps steep lines as thick as level ones.
    scale = radius / hypot(CELL, end - start)
    dx, dy = CELL * scale, (end - start) * scale
    pen.moveTo((CENTER - dy, start + dx))
    pen.lineTo((CENTER + CELL - dy, end + dx))
    _cap(pen, CENTER + CELL, end, dx, dy)
    pen.lineTo((CENTER + dy, start - dx))
    _cap(pen, CENTER, start, -dx, -dy)
    pen.closePath()


def _frame(pen, stroke):
    _polygon(pen, (228, 28), (228, 670), (276, 718), (562, 718),
             (562, 718 - stroke), (228 + stroke, 718 - stroke),
             (228 + stroke, stroke - 20), (562, stroke - 20), (562, -20), (276, -20))


def _border(pen, stroke):
    """Left half of a capsule, with beveled overhangs at both horizontal joins."""
    outer = 406
    inner = outer - stroke
    pen.moveTo((CELL, AXIS - outer))
    _cap(pen, CELL, AXIS, -outer, 0)
    for point in [(CELL + BLEED, AXIS + outer - BLEED), (CELL + BLEED, AXIS + inner + BLEED),
                  (CELL, AXIS + inner)]:
        pen.lineTo(point)
    # The counter runs back toward the baseline along the inside of the arc.
    k = (sqrt(2) - 1) * inner
    pen.qCurveTo((CELL - k, AXIS + inner), (CELL - inner, AXIS + k), (CELL - inner, AXIS))
    pen.qCurveTo((CELL - inner, AXIS - k), (CELL - k, AXIS - inner), (CELL, AXIS - inner))
    pen.lineTo((CELL + BLEED, AXIS - inner - BLEED))
    pen.lineTo((CELL + BLEED, AXIS - outer + BLEED))
    pen.closePath()


def _badge(pen, symbol, stroke, bold):
    for lo in (AXIS - 406, AXIS + 406 - stroke):
        hi = lo + stroke
        _polygon(pen, (0, lo), (-BLEED, lo + BLEED), (-BLEED, hi - BLEED), (0, hi),
                 (CELL, hi), (CELL + BLEED, hi - BLEED), (CELL + BLEED, lo + BLEED), (CELL, lo))
    if symbol == "+":
        d = 84 if bold else 61
        _polygon(pen, (8, 339), (8 + d, 339 + d), (220, 127 + 2*d),
                 (596 - d, 503 + d), (596, 503), (220, 127))
    elif symbol == "-":
        d, w = (87, 224) if bold else (62, 210)
        arm = [(0, d), (w - d, w), (w, w - d)]
        points = []
        for _ in range(4):
            points.extend((CENTER + x, AXIS + y) for x, y in arm)
            arm = [(y, -x) for x, y in arm]
        _polygon(pen, *points)
    else:
        r = 73 if bold else 53
        _polygon(pen, (CENTER-r, 587), (CENTER+r, 587), (CENTER+r-23, 293), (CENTER-r+23, 293))
        _dot(pen, 176, r + 5)


def _selection(keys):
    """Validate a single batch before changing the source. Installation order is fixed."""
    try:
        keys = tuple(keys)
    except TypeError as exc:
        raise ValueError("SIGNAL_SELECTION: expected an iterable of feature keys") from exc
    if (not keys or any(not isinstance(k, str) or k not in FEATURES for k in keys)
            or len(set(keys)) != len(keys)):
        raise ValueError(f"SIGNAL_SELECTION: expected a nonempty subset of {tuple(FEATURES)}, got {keys!r}")
    return tuple(k for k in FEATURES if k in keys)


def _draw(weight, keys):
    bold = weight == 700
    radius, stroke = (53, 82) if bold else (36, 56)
    pens = {}

    def pen(name):
        pens[name] = TTGlyphPen(None)
        return pens[name]

    if "bars" in keys or "sparks" in keys:
        _frame(pen(OPEN), stroke)
        _frame(_mirror(pen(CLOSE)), stroke)
    if "bars" in keys:
        inset, rise = (27, 266) if bold else (39, 246)
        lo, hi = AXIS - rise, AXIS + rise
        _polygon(pen(FILLS["#"]), (inset, lo), (inset, hi), (CELL - inset, hi), (CELL - inset, lo))
        _polygon(pen(FILLS["-"]), (146, AXIS-radius), (146, AXIS+radius),
                 (454, AXIS+radius), (454, AXIS-radius))
    if "sparks" in keys:
        for i, start in enumerate(LEVELS):
            _dot(pen(DOTS[i]), start, 96 if bold else 78)
            for j, end in enumerate(LEVELS):
                _segment(pen(SEGMENTS[i][j]), start, end, radius)
    if "status" in keys:
        _border(pen(LEFT), stroke)
        _border(_mirror(pen(RIGHT)), stroke)
        for symbol, name in BADGES.items():
            _badge(pen(name), symbol, stroke, bold)
    return {name: p.glyph() for name, p in pens.items()}


def _bounded(start, end, bodies):
    """Reject doubled outer delimiters while accepting touching complete tokens."""
    yield CellRule([start], before=[list(start)], ignore=True)
    for body in bodies:
        cells = [start, *body, end]
        yield CellRule(cells, after=[list(end)], ignore=True)
        yield CellRule(cells)


def install(font: TTFont, keys: Iterable[str] = tuple(FEATURES)) -> None:
    """Install the selected sets together so bars and sparklines share one frame."""
    keys = _selection(keys)
    weight = font["OS/2"].usWeightClass
    cmap = font.getBestCmap()
    inputs = {"bars": "[#-]", "sparks": "[0123456789]", "status": "(+!-)"}
    names = {c: cmap.get(ord(c)) for k in keys for c in inputs[k]}
    if (weight not in (400, 700) or font["head"].unitsPerEm != 1000
            or any(n is None or font["hmtx"][n][0] != CELL for n in names.values())):
        raise ValueError("SIGNAL_SOURCE: expected Regular or Bold Plex Mono")
    drawings = _draw(weight, keys)
    tags = {r.FeatureTag for r in font["GSUB"].table.FeatureList.FeatureRecord}
    occupied = tags.intersection(FEATURES[k] for k in keys)
    collisions = set(drawings).intersection(font.getGlyphOrder())
    if occupied or collisions:
        raise ValueError(f"SIGNAL_CONFLICT: tags {sorted(occupied)}, glyphs {sorted(collisions)}")
    glyf = font["glyf"]
    for name, glyph in drawings.items():
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        font["hmtx"][name] = CELL, glyph.xMin
    font.setGlyphOrder(glyf.glyphOrder)
    font["maxp"].numGlyphs = len(glyf.glyphOrder)

    if "bars" in keys or "sparks" in keys:
        start, end = {names["["]: OPEN}, {names["]"]: CLOSE}
    if "bars" in keys:
        filled, empty = {names["#"]: FILLS["#"]}, {names["-"]: FILLS["-"]}
        bars = ([filled] * n + [empty] * (10 - n) for n in range(11))
        add_cell_feature(font, FEATURES["bars"], "Signal progress bars", _bounded(start, end, bars))

    if "sparks" in keys:
        # First recognize a complete series, then replace each point except the
        # final dot by a segment chosen from the current and following heights.
        digits = {names[str(i)]: name for i, name in enumerate(DOTS)}
        for zero in ("zero.alt01", "zero.alt02"):
            if zero in glyf:
                digits[zero] = DOTS[0]
        slopes = [CellRule([{dot: SEGMENTS[i][j] for i, dot in enumerate(DOTS)}], after=[[next_dot]])
                  for j, next_dot in enumerate(DOTS)]
        add_cell_feature(font, FEATURES["sparks"], "Signal sparklines",
                         _bounded(start, end, [[digits] * 10]), slopes)
    if "status" in keys:
        symbols = {names[c]: name for c, name in BADGES.items()}
        add_cell_feature(font, FEATURES["status"], "Signal status marks",
                         _bounded({names["("]: LEFT}, {names[")"]: RIGHT}, [[symbols]]))


def verify(font: TTFont, keys: Iterable[str] = tuple(FEATURES)) -> dict[str, int]:
    """Verify the selected outlines, endpoint connections and badge seams."""
    keys = _selection(keys)
    drawings = _draw(font["OS/2"].usWeightClass, keys)
    glyf = font["glyf"]
    encoded = set(font.getBestCmap().values())
    for name, expected in drawings.items():
        if name not in glyf or name in encoded:
            raise ValueError(f"SIGNAL_GLYPH: expected unencoded glyph {name}")
        actual = glyf[name]
        if (actual.numberOfContours != expected.numberOfContours
                or actual.endPtsOfContours != expected.endPtsOfContours
                or actual.coordinates != expected.coordinates
                or [f & 1 for f in actual.flags] != [f & 1 for f in expected.flags]):
            raise ValueError(f"SIGNAL_OUTLINE: {name}")
        if font["hmtx"].metrics.get(name) != (CELL, min(x for x, _ in actual.coordinates)):
            raise ValueError(f"SIGNAL_METRICS: {name}")

    counts = {"outlines": len(drawings), "segments": 0, "badge_joins": 0}
    if "sparks" in keys:
        counts["segments"] = _verify_segments(glyf)
    if "status" in keys:
        counts["badge_joins"] = _verify_badges(glyf)
    return counts


def _verify_segments(glyf):
    # Opposite corners of a segment's shaft must straddle its data points.
    # All incoming and outgoing segments then share exactly the same center.
    for i, row in enumerate(SEGMENTS):
        dot = glyf[DOTS[i]]
        if dot.yMin + dot.yMax != 2 * LEVELS[i] or dot.xMin + dot.xMax != 2 * CENTER:
            raise ValueError(f"SIGNAL_POINT: {DOTS[i]}")
        for j, name in enumerate(row):
            p = glyf[name].coordinates
            for a, b, x, y in [(0, 8, CENTER, LEVELS[i]), (1, 7, CENTER + CELL, LEVELS[j])]:
                if (p[a][0] + p[b][0], p[a][1] + p[b][1]) != (2*x, 2*y):
                    raise ValueError(f"SIGNAL_JOIN: {name} at {(x, y)}")

    return len(SEGMENTS) ** 2


def _verify_badges(glyf):
    def seam(name, edge, direction):
        return sorted((direction * (x-edge), y) for x, y in glyf[name].coordinates
                      if direction * (x-edge) >= 0)

    for name in BADGES.values():
        for left, right in [(LEFT, name), (name, RIGHT)]:
            a, b = seam(left, CELL, 1), seam(right, 0, -1)
            if len(a) != 8 or a != b or a[-1][0] != BLEED:
                raise ValueError(f"SIGNAL_BADGE_JOIN: {left} / {right}")
    return 2 * len(BADGES)
