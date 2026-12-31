"""Swap pre-checked quadratic outlines in the existing static TrueType glyph slots."""

import json
import sys
from io import BytesIO

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.otTraverse import dfs_base_table


class UnsafeRedraw(Exception):
    pass


def layout(font):
    tags = set(font.keys())
    if tags & {"fvar", "gvar", "cvar", "HVAR", "VVAR", "MVAR", "VARC"}:
        raise UnsafeRedraw("variable fonts are unsupported")
    if "glyf" not in font or tags & {"CFF ", "CFF2"}:
        raise UnsafeRedraw("expected TrueType outlines")
    if tags & {"COLR", "SVG ", "sbix", "CBDT", "EBDT", "bdat"}:
        raise UnsafeRedraw("color or bitmap glyphs can override the outline")
    if tags & {"mort", "morx", "Silf", "MATH"}:
        raise UnsafeRedraw("additional glyph substitutions are unsupported")
    if tags & {"bsln", "kerx", "lcar", "opbd"}:
        raise UnsafeRedraw("unsupported Apple contour point references")
    if any(table.format == 14 for table in font["cmap"].tables):
        raise UnsafeRedraw("variation selector mappings are unsupported")

    # An input to a substitution is fine. Its output could change other text.
    # Contextual rules refer to other lookups, all included in this traversal.
    outputs = set()
    for tag in ("GSUB", "GPOS", "GDEF", "BASE", "JSTF"):
        if tag not in font:
            continue
        for path in dfs_base_table(font[tag].table):
            item = path[-1].value
            if isinstance(item, ot.AttachList) or (
                isinstance(item, (ot.Anchor, ot.CaretValue, ot.BaseCoord)) and item.Format == 2
            ):
                raise UnsafeRedraw(f"{tag} uses contour point indices")
            if isinstance(item, ot.SingleSubst):
                outputs.update(item.mapping.values())
            elif isinstance(item, ot.MultipleSubst):
                for names in item.mapping.values():
                    outputs.update(names)
            elif isinstance(item, ot.AlternateSubst):
                for names in item.alternates.values():
                    outputs.update(names)
            elif isinstance(item, ot.LigatureSubst):
                outputs.update(lig.LigGlyph for group in item.ligatures.values() for lig in group)
            elif isinstance(item, ot.ReverseChainSingleSubst):
                outputs.update(item.Substitute)
    return outputs


def target(font, cp, outputs, components):
    name = (font.getBestCmap() or {}).get(cp)
    if not name or not font.getGlyphID(name):
        raise UnsafeRedraw("missing source glyph")
    for table in font["cmap"].tables:
        if table.isUnicode() and table.cmap.get(cp, name) != name:
            raise UnsafeRedraw("Unicode mappings disagree")
        if any(other != cp and glyph == name for other, glyph in table.cmap.items()):
            raise UnsafeRedraw("another character aliases this glyph")
    old = font["glyf"][name]
    if old.isComposite():
        raise UnsafeRedraw("the glyph is a composite")
    width, left = font["hmtx"][name]
    if old.numberOfContours <= 0 or not width:
        raise UnsafeRedraw("the glyph is blank or zero-width")
    if old.program.getBytecode():
        raise UnsafeRedraw("the glyph is hinted")
    if name in components:
        raise UnsafeRedraw("the glyph is a component of another glyph")
    if name in outputs:
        raise UnsafeRedraw("the glyph is a GSUB output")
    if old.xMin != left:
        raise UnsafeRedraw("the left bearing differs from the minimum control coordinate")
    return name


def bounds(glyph):
    return glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax


def replacement(font, name, drawing):
    if (drawing["width"], drawing["left"]) != font["hmtx"][name]:
        raise UnsafeRedraw("preserve the original advance and left bearing")
    pen = TTGlyphPen(None)
    for start, *operations in drawing["contours"]:
        pen.moveTo(tuple(start[0]))
        for points in operations:
            draw = pen.lineTo if len(points) == 1 else pen.qCurveTo
            draw(*map(tuple, points))
        pen.closePath()
    glyph = pen.glyph()
    glyph.recalcBounds(font["glyf"])
    if bounds(glyph) != bounds(font["glyf"][name]):
        raise UnsafeRedraw("preserve all four original control bounds")
    return glyph


def redraw(source, drawings):
    if not drawings:
        return source
    font = TTFont(BytesIO(source))
    character = next(iter(drawings))
    changes = {}
    try:
        outputs = layout(font)
        glyf = font["glyf"]
        components = {n for g in glyf.glyphs.values() for n in g.getComponentNames(glyf)}
        for character, drawing in drawings.items():
            name = target(font, ord(character), outputs, components)
            if drawing is not None:
                changes[name] = replacement(font, name, drawing)
    except UnsafeRedraw as error:
        return json.dumps({"error": f"Cannot redraw U+{ord(character):04X}: {error}."}).encode()
    if not changes:
        return source

    # Even reading layout tables before saving can cause a repack. Keep a fresh
    # writer with all other glyphs packed and the original name tables unloaded.
    out = TTFont(BytesIO(source), recalcTimestamp=False, recalcBBoxes=False)
    out.setGlyphOrder(font.getGlyphOrder())
    glyf, maxp = out["glyf"], out["maxp"]
    glyf.padding = 0 if out["head"].indexToLocFormat else 2
    for name, glyph in changes.items():
        glyf[name] = glyph
        maxp.maxPoints = max(maxp.maxPoints, len(glyph.coordinates))
        maxp.maxContours = max(maxp.maxContours, glyph.numberOfContours)
    data = BytesIO()
    out.save(data)
    return data.getvalue()


plans = json.loads(sys.stdin.buffer.readline())
sys.stdout.buffer.write(redraw(sys.stdin.buffer.read(), plans))
