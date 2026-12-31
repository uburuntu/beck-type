"""Serialize SDK geometry via the pinned FontTools implementation."""
import json
import sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

family, copyright, drawings = json.load(sys.stdin.buffer)
builder = FontBuilder(1024, isTTF=True)
cmap = {cp: f"uni{cp:04X}" for cp, _, _ in drawings}
builder.setupGlyphOrder([".notdef", *cmap.values()])
builder.setupCharacterMap(cmap)
glyphs = {}
metrics = {}
box = [[(0, 9), (6, 9), (6, 0), (0, 0)], [(1, 8), (1, 1), (5, 1), (5, 8)]]
for cp, width, paths in [(None, 7, box), *drawings]:
    name = cmap.get(cp, ".notdef")
    pen = TTGlyphPen(None)
    for path in paths:
        for i, (x, y) in enumerate(path):
            (pen.lineTo if i else pen.moveTo)((64*x, 64*y))
        pen.closePath()
    glyphs[name] = pen.glyph()
    metrics[name] = (width*64, min((64*x for p in paths for x, _ in p), default=0))
builder.setupGlyf(glyphs)
builder.setupHorizontalMetrics(metrics)
builder.setupHorizontalHeader(ascent=768, descent=-256)
ps = family.replace(" ", "") + "-Regular"
builder.setupNameTable(dict(familyName=family, styleName="Regular", fullName=family+" Regular",
    uniqueFontIdentifier="1.000;NONE;"+ps, psName=ps, version="Version 1.000",
    copyright=copyright, licenseDescription="See accompanying rights record before distribution."))
builder.setupOS2(sTypoAscender=768, sTypoDescender=-256, usWinAscent=768, usWinDescent=256,
    fsSelection=192, version=4, sxHeight=getattr(glyphs.get(cmap.get(120)), "yMax", 0),
    sCapHeight=getattr(glyphs.get(cmap.get(72)), "yMax", 0))
builder.setupPost()
builder.setupMaxp()
builder.font["head"].created = builder.font["head"].modified = 3800000000
builder.font.recalcTimestamp = False
builder.save(sys.stdout.buffer)
