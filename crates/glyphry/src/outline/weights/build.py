"""Serialize approved quadratic masters as a UFO fork or a variable family."""

import json
import sys
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import buildPairPosClassesSubtable, buildStatTable
from fontTools.otlLib.optimize.gpos import compact
from fontTools.pens.pointPen import ReverseContourPointPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otBase import USE_HARFBUZZ_REPACKER
from fontTools.ufoLib import UFOWriter
from fontTools.varLib import build
from fontTools.varLib.instancer import OverlapMode, instantiateVariableFont


def names(font, family, style, weight):
    font.cfg[USE_HARFBUZZ_REPACKER] = False
    font.recalcTimestamp = False
    linked = style in ("Regular", "Bold")
    full = f"{family} {style}"
    ps = family.replace(" ", "") + "-" + style
    labels = {
        1: family if linked else full,
        2: style if linked else "Regular",
        3: "1.000;NONE;" + ps,
        4: full,
        6: ps,
        16: family,
        17: style,
    }
    for key, value in labels.items():
        for platform in [(3, 1, 1033), (1, 0, 0)]:
            font["name"].setName(value, key, *platform)
    font["OS/2"].usWeightClass = weight
    font["OS/2"].fsSelection = 0x80 | (0x20 if weight == 700 else 0x40)
    font["head"].macStyle = int(weight == 700)


def class_pairs(font, classes):
    # ttf-parser 0.25.1 bounds Format 1's PairSet to its records. This
    # loses the trailing VariationIndex devices. Use Format 2. Only
    # generated masters enter here. Preserve the original sparse row
    # encoding for earlier handoffs and ungrouped designs.
    if "GPOS" not in font:
        return
    def membership(side):
        cmap = font.getBestCmap()
        result = {}
        for group in classes[side]:
            members = tuple(sorted(cmap[ord(c)] for c in group))
            for glyph in members:
                result[glyph] = members
        return result

    if classes:
        left = membership("left")
        right = membership("right")
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup.LookupType != 2:
            continue
        by_left = {}
        for sub in lookup.SubTable:
            if sub.Format != 1:
                raise ValueError("expected explicit master pairs")
            for name, group in zip(sub.Coverage.glyphs, sub.PairSet, strict=True):
                for record in group.PairValueRecord:
                    if classes:
                        key = left[name], right[record.SecondGlyph]
                        # varLib would flatten all these rows into a single
                        # class matrix anyway. Build it just once.
                        row = by_left.setdefault(None, {})
                    else:
                        key = ((name,), (record.SecondGlyph,))
                        row = by_left.setdefault(name, {})
                    row[key] = (record.Value1, None)
        glyph_map = font.getReverseGlyphMap()
        lookup.SubTable = [
            buildPairPosClassesSubtable(pairs, glyph_map) for pairs in by_left.values()
        ]
        lookup.SubTableCount = len(lookup.SubTable)


def figures(font):
    # Real alternate glyphs keep kerning off tabular digits, even in
    # applications that leave proportional kerning enabled by default.
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    digits = [cmap[ord(c)] for c in "0123456789"]
    cell = max(font["hmtx"][n][0] for n in digits)
    code = ["feature tnum {"]
    for n in digits:
        alt = n + ".tnum"
        glyph = deepcopy(glyf[n])
        width, left = font["hmtx"][n]
        dx = (cell - width + 1) // 2
        glyph.coordinates.translate((dx, 0))
        glyph.recalcBounds(glyf)
        glyf[alt] = glyph
        font["hmtx"][alt] = (cell, left + dx)
        code.append(f"    sub {n} by {alt};")
    font.setGlyphOrder(glyf.glyphOrder)
    code.append("} tnum;")
    return "\n".join(code) + "\n"


def canonical(font, compositions):
    if not compositions:
        return ""
    cmap = font.getBestCmap()
    lines = ["feature ccmp {"]
    for (base, mark), target in compositions.items():
        lines.append(f"    sub {cmap[ord(base)]} {cmap[ord(mark)]} by {cmap[ord(target)]};")
    return "\n".join(lines + ["} ccmp;", ""])


SYSTEMS = "".join(
    f"languagesystem {tag} dflt;\n" for tag in ("DFLT", "latn", "cyrl", "grek")
)


def export_ufo(path, font, family, style, pairs, positions, feature, repeats=()):
    cmap = {chr(c): n for c, n in font.getBestCmap().items()}
    codes = {n: [ord(c)] for c, n in cmap.items()}
    anchors = {}
    for rule in positions:
        mark = cmap[rule["mark"]]
        host = cmap[rule["on"]]
        anchors.setdefault(mark, {})["_" + mark] = rule["anchor"]
        anchors.setdefault(host, {})[mark] = rule["at"]
    alternates = {c: cmap[c] + ".repeat" for c in repeats}
    if alternates:
        feature += "feature calt {\n"
        for c, alternate in alternates.items():
            glyph = cmap[c]
            feature += f"    sub {glyph} {glyph}' by {alternate};\n"
        feature += "} calt;\n"
    kerning = {}
    for (a, b), value in pairs.items():
        for left in [cmap[a]] + ([alternates[a]] if a in alternates else []):
            for right in [cmap[b]] + ([alternates[b]] if b in alternates else []):
                kerning[left, right] = value
    os2 = font["OS/2"]
    info = SimpleNamespace(
        familyName=family,
        styleName=style,
        copyright=font["name"].getDebugName(0),
        unitsPerEm=1000,
        ascender=os2.sTypoAscender,
        descender=os2.sTypoDescender,
        capHeight=os2.sCapHeight,
        openTypeOS2WeightClass=os2.usWeightClass,
        openTypeOS2Type=[],
        openTypeOS2Selection=[7],
        openTypeOS2TypoAscender=os2.sTypoAscender,
        openTypeOS2TypoDescender=os2.sTypoDescender,
        openTypeOS2TypoLineGap=0,
        openTypeOS2WinAscent=os2.usWinAscent,
        openTypeOS2WinDescent=os2.usWinDescent,
        openTypeHheaAscender=os2.sTypoAscender,
        openTypeHheaDescender=os2.sTypoDescender,
        openTypeHheaLineGap=0,
    )
    with UFOWriter(path, formatVersion=3) as writer:
        writer.writeInfo(info)
        lib = {"public.glyphOrder": font.getGlyphOrder()}
        if positions and pairs:
            # Keep kerning adjacent, like serialize.py. Otherwise the default
            # ufo2ft kern writer skips the acute in ко́т and kerns от across it.
            lib["com.github.googlei18n.ufo2ft.featureWriters"] = [
                {"class": "CursFeatureWriter"},
                {"class": "KernFeatureWriter", "options": {"ignoreMarks": False}},
                {"class": "MarkFeatureWriter"},
                {"class": "GdefFeatureWriter"},
            ]
        writer.writeLib(lib)
        writer.writeKerning(kerning)
        # ufo2ft may create a latn script for kerning. Without explicit
        # language systems it would leave anchor lookups only in DFLT.
        writer.writeFeatures(SYSTEMS + feature)
        glyphs = writer.getGlyphSet()
        for name in font.getGlyphOrder():
            data = SimpleNamespace(
                width=font["hmtx"][name][0],
                unicodes=codes.get(name, []),
                anchors=[
                    {"name": k, "x": x, "y": y}
                    for k, (x, y) in anchors.get(name, {}).items()
                ],
            )
            # UFO editors and fontmake expect PostScript winding.
            glyph = font["glyf"][name]
            glyphs.writeGlyph(
                name,
                data,
                lambda pen, g=glyph: g.drawPoints(
                    ReverseContourPointPen(pen), font["glyf"]
                ),
            )
        glyphs.writeContents()
        writer.writeLayerContents()


def main():
    request = json.load(sys.stdin.buffer)
    if isinstance(request, dict):
        root = Path(request["root"]).resolve()
        with TTFont(root / "Original.ttf", recalcTimestamp=False) as font:
            export_ufo(
                root / "Regular.ufo",
                font,
                request["family"],
                "Regular",
                *request["master"],
                canonical(font, request["compositions"]),
                request["repeats"],
            )
        return
    root, family, tag, cuts, masters, tnum, compositions, classes = request
    root = Path(root).resolve()
    src = root / "Sources"
    src.mkdir()
    doc = DesignSpaceDocument()
    axis = "Weight" if tag == "wght" else "Optical Size"
    start = cuts[0][0]
    doc.addAxisDescriptor(
        name=axis, tag=tag, minimum=start, maximum=cuts[-1][0], default=start
    )
    for (weight, style), (pairs, positions) in zip(
        [cuts[0], cuts[-1]], masters, strict=True
    ):
        path = src / (style + ".ufo")
        tmp = root / ("input-" + style + ".ttf")
        with TTFont(tmp, recalcTimestamp=False, lazy=False) as font:
            names(font, family, style, weight if tag == "wght" else 400)
            class_pairs(font, classes)
            feature = canonical(font, compositions)
            if tnum:
                # Compiling the GSUB table replaces prior substitutions.
                # Include both features and preserve legacy tnum-only builds.
                feature += figures(font)
                code = (SYSTEMS if compositions else "") + feature
                addOpenTypeFeaturesFromString(font, code, tables=["GSUB"])
            export_ufo(path, font, family, style, pairs or {}, positions, feature)
            doc.addSourceDescriptor(
                name=style,
                familyName=family,
                styleName=style,
                path=str(path),
                location={axis: weight},
                font=font,
            )
            font.ensureDecompiled()
        tmp.unlink()
    for weight, style in cuts:
        doc.addInstanceDescriptor(
            familyName=family, styleName=style, location={axis: weight}
        )
    doc.write(src / "Family.designspace")
    variable, _, _ = build(doc)
    names(variable, family, "Regular", 400)
    # Avoid a PostScript name collision with the static Regular.
    for platform in [(3, 1, 1033), (1, 0, 0)]:
        ps = family.replace(" ", "") + "-Variable"
        variable["name"].setName(ps, 6, *platform)
        variable["name"].setName("1.000;NONE;" + ps, 3, *platform)
    values = [{"name": s, "value": w, "flags": 2 if w == start else 0} for w, s in cuts]
    if tag == "wght":
        values[0]["linkedValue"] = 700
    buildStatTable(variable, [{"tag": tag, "name": axis, "values": values}])
    if classes:
        compact(variable, 5)
    variable.save(root / "Variable.ttf")
    # Reload the encoded table versions before instancing. A GDEF
    # promoted to 1.3 by varLib can still have 1.0 fields in memory.
    variable = TTFont(root / "Variable.ttf", recalcTimestamp=False, lazy=False)
    for weight, style in cuts:
        # Every static cut is checked for intersections. Do not mark
        # these simple contours as overlapping, which changes FreeType
        # rasterization even at the exact master coordinates.
        font = instantiateVariableFont(
            variable,
            {tag: weight},
            static=True,
            overlap=OverlapMode.KEEP_AND_DONT_SET_FLAGS,
        )
        names(font, family, style, weight if tag == "wght" else 400)
        # Instancing expands the matrix again and zeroes some entries.
        if classes:
            compact(font, 5)
        font.save(root / (style + ".ttf"))


try:
    main()
except Exception as exc:  # noqa: BLE001 - return the compiler diagnostic across the process boundary
    print(json.dumps(f"{type(exc).__name__}: {str(exc)[:400]}"))
