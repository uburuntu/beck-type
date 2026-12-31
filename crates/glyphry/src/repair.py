"""FontTools adapter for repair.rs. Input is a single JSON line followed by sfnt bytes."""

import json
import sys
from copy import deepcopy
from io import BytesIO

try:
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont
    from fontTools.ttLib.tables.otBase import USE_HARFBUZZ_REPACKER
    from fontTools.varLib.instancer import OverlapMode, instantiateVariableFont
except ImportError:
    sys.exit("TrueType repair requires FontTools. Run in the locked uv environment.")


def rename(font, family):
    names = font["name"]
    ps = family.replace(" ", "") + "-Regular"
    if ps.lower() == (names.getDebugName(6) or "").lower() or (
        family.lower() == (names.getBestFamilyName() or "").lower()
    ):
        sys.exit("Choose a different family name for the derivative.")
    # Keep attribution, trademark, copyright and license records. Discard
    # variable PostScript prefixes and optional old menu names.
    for key in (1, 2, 3, 4, 5, 6, 16, 17, 18, 20, 21, 22, 25):
        names.removeNames(nameID=key)
    font["head"].fontRevision = 1.001
    for key, value in {
        1: family, 2: "Regular", 3: f"1.001;NONE;{ps}", 4: family + " Regular",
        5: "Version 1.001", 6: ps,
    }.items():
        names.setName(value, key, 3, 1, 0x409)


def compile_font(source, family, additions):
    font = TTFont(BytesIO(source), recalcTimestamp=False)
    if "glyf" not in font or font["OS/2"].usWeightClass != 400:
        sys.exit("Expected a Regular TrueType source.")
    if "fvar" in font:
        if [(a.axisTag, a.defaultValue) for a in font["fvar"].axes] != [("wght", 400)]:
            sys.exit("Expected a single weight axis with default 400.")
        instantiateVariableFont(
            font, {"wght": 400}, static=True, inplace=True,
            overlap=OverlapMode.KEEP_AND_DONT_SET_FLAGS,
        )
    # Never let optional Python packages change the layout table order.
    font.cfg[USE_HARFBUZZ_REPACKER] = False
    rename(font, family)
    tables = [t for t in font["cmap"].tables if t.isUnicode() and t.format in (4, 12)]
    donors = (font.getBestCmap() or {}).copy()
    if not tables or not donors:
        sys.exit("Expected a Unicode cmap in format 4 or 12.")
    glyf = font["glyf"]
    for item in additions:
        cp = ord(item["character"])
        name = f"uni{cp:04X}"
        if name in glyf or cp in donors or any(cp in t.cmap for t in tables):
            sys.exit(f"Refusing to overwrite existing U+{cp:04X}.")
        reference = ord(item.get("copy") or item["metrics"])
        donor = donors.get(reference)
        if not donor or not font.getGlyphID(donor):
            sys.exit(f"Missing source donor U+{reference:04X}.")
        advance, bearing = font["hmtx"][donor]
        if "copy" in item:
            glyph = deepcopy(glyf[donor])
        else:
            points = item["outline"]
            if min(x for x, y in points) != bearing:
                sys.exit(f"U+{cp:04X} must start at the donor left bearing {bearing}.")
            pen = TTGlyphPen(None)
            pen.moveTo(points[0])
            for point in points[1:]:
                pen.lineTo(point)
            pen.closePath()
            glyph = pen.glyph()
        glyf[name] = glyph
        font["hmtx"][name] = advance, bearing
        for table in tables:
            table.cmap[cp] = name
    output = BytesIO()
    font.save(output)
    return output.getvalue()


if __name__ == "__main__":
    family, additions = json.loads(sys.stdin.buffer.readline())
    sys.stdout.buffer.write(compile_font(sys.stdin.buffer.read(), family, additions))
