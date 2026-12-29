"""Wayline 0.2 connections. Pairwise M profiles retain the three original rules."""
from toolkit.opentype import CellRule
from . import arrows

MIN, MAX = 2, 8
BLOCKERS = arrows.BLOCKERS + "."
END, DASH, D_START, D_MIDDLE, D_END, D_LEFT, D_RIGHT = EXTRA = (
    "wayline.end", "wayline.dash", "wayline.doubleStart", "wayline.doubleMiddle",
    "wayline.doubleEnd", "wayline.doubleLeft", "wayline.doubleRight",
)
GLYPHS = (*arrows.GLYPHS, *EXTRA)


def _tokens():
    # One input glyph per cell. Cell counts include the head at each active end.
    for char, start, middle, end, left, right in (
        ("-", arrows.START, arrows.MIDDLE, END, arrows.LEFT, arrows.RIGHT),
        (".", arrows.START, DASH, END, arrows.LEFT, arrows.RIGHT),
        ("=", D_START, D_MIDDLE, D_END, D_LEFT, D_RIGHT),
    ):
        for length in range(MAX, MIN - 1, -1):
            shaft = char * length
            body = (middle,) * (length - 1)
            yield shaft + ">", (start, *body, right)
            yield "<" + shaft + ">", (left, middle, *body, right)
            yield "<" + shaft, (left, *body, end)


RULES = dict(_tokens())


def _outlines(weight, design):
    cell, axis, overlap = design.cell, design.axis, design.overlap
    head = design.head(weight)
    single = arrows.outlines(weight, design)
    # The gap sits inside a cell. No join depends on a subpixel gap between glyphs.
    cut = round(cell * .33)
    lo, hi = axis - head.half_stroke, axis + head.half_stroke
    fragment = [(0, lo), (-overlap, lo + overlap), (-overlap, hi - overlap),
                (0, hi), (cut, hi), (cut, lo)]

    def mirror(path):
        return [(cell - x, y) for x, y in reversed(path)]

    # Two lighter rails leave an open channel right up to the tip.
    half, offset = (42, 104) if weight == 700 else (28, 84)
    lo, hi = axis + offset - half, axis + offset + half
    bevel = [(0, lo), (-overlap, lo + overlap), (-overlap, hi - overlap), (0, hi)]
    edge = [(cell - x, y) for x, y in reversed(bevel)]
    shaft = bevel + edge
    start = [(head.inset, lo), (head.inset, hi)] + edge
    # Keep the head's outer silhouette. Intersect the inner diagonal at
    # each rail height to avoid overlapping contours at the shoulder.
    x, y = head.inner

    def neck(height):
        return round(head.neck + (x - head.neck) * (height - head.half_stroke) /
                     (y - axis - head.half_stroke))

    def lower(path):
        return [(x, 2 * axis - y) for x, y in reversed(path)]

    upper = [(neck(offset - half), lo), *bevel, (neck(offset + half), hi), head.inner, head.outer]
    right = upper + [(head.tip, axis)] + lower(upper) + [(neck(0), axis)]
    return {
        **single,
        END: [mirror(single[arrows.START][0])], DASH: [fragment, mirror(fragment)],
        D_START: [start, lower(start)], D_MIDDLE: [shaft, lower(shaft)],
        D_END: [mirror(start), mirror(lower(start))], D_LEFT: [mirror(right)], D_RIGHT: [right],
    }


def check_joins(font, design):
    """Check every serialized point, including rails, intentional gaps and seams."""
    weight = font["OS/2"].usWeightClass
    reference = _outlines(weight, design)
    for name, paths in reference.items():
        if name not in font["glyf"] or name not in font["hmtx"].metrics:
            raise ValueError(f"WAYLINE_JOIN: missing {name} or metrics")
        glyph = font["glyf"][name]
        points = [point for path in paths for point in path]
        boundaries = [sum(len(p) for p in paths[:i]) - 1 for i in range(1, len(paths) + 1)]
        if (glyph.numberOfContours != len(paths) or glyph.endPtsOfContours != boundaries
                or list(glyph.coordinates) != points
                or any(not (flag & 1) for flag in glyph.flags)
                or font["hmtx"][name] != (design.cell, min(x for x, _ in points))):
            raise ValueError(f"WAYLINE_JOIN: outline or metrics for {name}")
    # Translate both sides of each seam into the same half-plane.
    def edge(name, x, sign):
        return sorted((sign * (px - x), y) for path in reference[name] for px, y in path
                      if sign * (px - x) >= 0)

    count = 0
    for token, names in RULES.items():
        for i, (a, b) in enumerate(zip(names, names[1:]), 1):
            right = edge(a, design.cell, 1)
            if len(right) != (8 if "=" in token else 4) or right != edge(b, 0, -1):
                raise ValueError(f"WAYLINE_JOIN: {token} join {i}, {a} to {b}")
            count += 1
    return count


def _rules(names):
    # Keep input glyphs as singleton classes. Reserve the shared blocker class for
    # backtrack and lookahead so fontTools can emit one format 2 subtable.
    blockers = [names[c] for c in BLOCKERS]
    for c in "-.=<":
        yield CellRule([{names[c]: names[c]}], before=[blockers], ignore=True)
    # A closing head makes a match unambiguous. Try short, common forms first.
    # Then handle left-only forms from longest to shortest to reject prefixes.
    ordered = sorted(RULES, key=lambda t: (0, len(t)) if t.endswith(">") else (1, -len(t)))
    for token in ordered:
        output = RULES[token]
        cells = [{names[char]: glyph} for char, glyph in zip(token, output, strict=True)]
        yield CellRule(cells, after=[blockers], ignore=True)
        yield CellRule(cells)


def install(font, design=arrows.PLEX):
    """Append the opt-in connections to a static 1,000 UPM source."""
    arrows.install(font, design, BLOCKERS, _rules, _outlines)
