"""Write the SDK's verified quadratic contours using isolated FontTools."""

import json
import sys

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.otBase import USE_HARFBUZZ_REPACKER

family, copyright, ascent, descent, cap, drawings, pairs, positions, repeats, compositions = json.load(sys.stdin.buffer)
builder = FontBuilder(1000, isTTF=True)
cmap = {ord(c): f"u{ord(c):05X}" for c in drawings}
alternates = {c: cmap[ord(c)] + ".repeat" for c in repeats}
builder.setupGlyphOrder([".notdef", *cmap.values(), *alternates.values()])
builder.setupCharacterMap(cmap)
marks = {a["mark"]: a["anchor"] for a in positions}
nonspacing = set(marks) | {pair[1] for pair in compositions}
glyphs = {}
metrics = {}
# A missing character has a hollow box, distinct from a space.
box = [
    [[40, 0], [40, cap], [540, cap], [540, 0]],
    [[90, 50], [490, 50], [490, cap - 50], [90, cap - 50]],
]
drawings[None] = {"width": 580, "left": 40, "contours": [[[p] for p in path] for path in box]}
records = [(c, cmap[ord(c)] if c else ".notdef", d) for c, d in drawings.items()]
records.extend((c, alternates[c], d) for c, d in repeats.items())
for c, name, drawing in records:
    pen = TTGlyphPen(None)
    for start, *operations in drawing["contours"]:
        pen.moveTo(tuple(start[0]))
        for points in operations:
            draw = pen.lineTo if len(points) == 1 else pen.qCurveTo
            draw(*map(tuple, points))
        pen.closePath()
    glyphs[name] = pen.glyph()
    metrics[name] = (0 if c in nonspacing else drawing["width"]), drawing["left"]
builder.setupGlyf(glyphs)
builder.setupHorizontalMetrics(metrics)
builder.setupHorizontalHeader(ascent=ascent, descent=descent)
ps = family.replace(" ", "") + "-Regular"
builder.setupNameTable(
    dict(
        familyName=family,
        styleName="Regular",
        fullName=family + " Regular",
        uniqueFontIdentifier="1.000;NONE;" + ps,
        psName=ps,
        version="Version 1.000",
        copyright=copyright,
        licenseDescription="See accompanying rights record before distribution.",
    )
)
builder.setupOS2(
    version=4,
    usWeightClass=400,
    fsSelection=0xC0,
    sTypoAscender=ascent,
    sTypoDescender=descent,
    # Off-curve controls can extend beyond the requested typographic line.
    usWinAscent=max(ascent, *(g.yMax for g in glyphs.values() if g.numberOfContours)),
    usWinDescent=max(-descent, *(-g.yMin for g in glyphs.values() if g.numberOfContours)),
    sCapHeight=cap,
)
builder.setupPost()
if pairs or positions or repeats or compositions:
    # Only generated glyph names and typed integers enter the feature compiler.
    code = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", "languagesystem cyrl dflt;"]
    if positions or repeats or compositions:
        code.append("languagesystem grek dflt;")
    if compositions:
        code.append("feature ccmp {")
        for (base, mark), target in compositions.items():
            code.append(f"sub {cmap[ord(base)]} {cmap[ord(mark)]} by {cmap[ord(target)]};")
        code.append("} ccmp;")
    if repeats:
        code.append("feature calt {")
        for c, alternate in alternates.items():
            glyph = cmap[ord(c)]
            code.append(f"sub {glyph} {glyph}' by {alternate};")
        code.append("} calt;")
    if positions:
        for mark, (x, y) in sorted(marks.items()):
            glyph = cmap[ord(mark)]
            code.append(f"markClass {glyph} <anchor {x} {y}> @M{glyph};")
        for tag, kind in [("mark", "base"), ("mkmk", "mark")]:
            records = [a for a in positions if (a["on"] in marks) == (tag == "mkmk")]
            if records:
                code.append(f"feature {tag} {{")
                for rule in records:
                    host = cmap[ord(rule["on"])]
                    glyph = cmap[ord(rule["mark"])]
                    x, y = rule["at"]
                    code.append(f"pos {kind} {host} <anchor {x} {y}> mark @M{glyph};")
                code.append(f"}} {tag};")
    if pairs:
        code.append("feature kern {")
        for (a, b), delta in pairs.items():
            for left in [cmap[ord(a)]] + ([alternates[a]] if a in alternates else []):
                for right in [cmap[ord(b)]] + ([alternates[b]] if b in alternates else []):
                    code.append(f"pos {left} {right} {delta:d};")
        code.append("} kern;")
    addOpenTypeFeaturesFromString(builder.font, "\n".join(code))
# Optional web dependencies must not change the GPOS byte layout or
# invalidate a reviewed TTF digest. Use the same writer as repair.py.
builder.font.cfg[USE_HARFBUZZ_REPACKER] = False
builder.font.recalcTimestamp = False
builder.font["head"].created = builder.font["head"].modified = 3800000000
builder.save(sys.stdout.buffer)
