"""Prepare a trusted, fixed-layout TrueType template for the offline outline editor."""
import base64
from struct import pack, unpack_from
import string

from fontTools.ttLib.tables._g_l_y_f import Glyph

from .fonts import ROOT, Fault, as_bytes, read_font, rename_static, sha256
from .instances import ArrayMap
from .starter import choices, source_files, source_spec


def _drawing(font, glyph, label):
    # Flatten composites such as the colon and plain zero only for the editor.
    coordinates, ends, flags = font["glyf"][glyph].getCoordinates(font["glyf"])
    return {"label": label, "ends": list(ends),
            "points": [[x, y, bool(flag & 1)] for (x, y), flag in zip(coordinates, flags, strict=True)]}


def _editable_copy(drawing):
    """An unhinted simple glyph with one flag and two signed words per point."""
    x, y, flags = zip(*drawing["points"])
    ends = drawing["ends"]
    header = [len(ends), min(x), min(y), max(x), max(y), *ends, 0]  # no instructions
    deltas = [a - b for axis in (x, y) for a, b in zip(axis, (0, *axis[:-1]), strict=True)]
    return Glyph(pack(f">{len(header)}h", *header) + bytes(flags) + pack(f">{len(deltas)}h", *deltas))


def _template(raw, glyphs, names, license_text):
    # A fresh read leaves the entire upstream glyf data in its original encoding.
    font = read_font(raw)
    font.recalcBBoxes = False
    del font["DSIG"]
    # A 32-letter family reserves enough UTF-16 space in all four install names.
    rename_static(font, family="BeckTypeOutlineWorkbenchTemplate", style="Regular",
                  version="0.100", description="Based on IBM Plex Mono Regular.",
                  license_text=license_text.replace("\r\n", "\n"))
    for i, sub in enumerate(font["cmap"].tables):
        if sub.isUnicode():
            array = ArrayMap(4)
            array.platformID, array.platEncID = sub.platformID, sub.platEncID
            array.language, array.cmap = sub.language, sub.cmap
            font["cmap"].tables[i] = array

    # Never replace a component used by an accent, or redirect other characters
    # sharing its glyph. Each variant gets an unencoded copy for coordinate edits.
    metrics, glyf = font["hmtx"], font["glyf"]
    for char, variants in glyphs.items():
        for name, drawing in zip(names[char], variants, strict=True):
            metrics[name + ".edit"] = metrics[name]
            glyf[name + ".edit"] = _editable_copy(drawing)
    return as_bytes(font)


def _program(data, names):
    """Locate writable fields once, at build time, never from an imported project."""
    font = read_font(data)
    tables = font.reader.tables
    checksums = []
    for i in range(len(tables)):
        pos = 12 + 16 * i
        tag = data[pos:pos + 4].decode()
        if tag in ("glyf", "hmtx", "cmap", "name"):
            checksums.append([pos + 4, tables[tag].offset, tables[tag].length])

    base = tables["name"].offset
    _, count, strings = unpack_from(">3H", data, base)
    records = {}
    for i in range(count):
        pos = base + 6 + 12 * i
        field, size, offset = unpack_from(">3H", data, pos + 6)
        if field in (1, 3, 4, 6):
            records[field] = [pos + 8, base + strings + offset, size]

    maps = _cmap_positions(font, data, names)
    slots = {}
    longs = font["hhea"].numberOfHMetrics
    for char, variants in names.items():
        slots[char] = []
        for name in variants:
            gid = font.getGlyphID(name + ".edit")
            # Long metrics hold an advance and bearing. Trailing entries omit the advance.
            bearing = tables["hmtx"].offset + 2 * (gid + min(longs, gid + 1))
            outline = tables["glyf"].offset + font["loca"][gid]
            slots[char].append({"original": font.getGlyphID(name), "id": gid,
                                "bearing": bearing, "outline": outline})
    return {"maps": maps, "slots": slots, "names": records, "checksums": checksums,
            "adjustment": tables["head"].offset + 8}


def _cmap_positions(font, data, names):
    base = font.reader.tables["cmap"].offset
    maps = {char: [] for char in names}
    for i, table in enumerate(font["cmap"].tables):
        start = base + unpack_from(">I", data, base + 8 + 8 * i)[0]
        fmt, size = unpack_from(">HH", data, start)
        if fmt == 4 and table.isUnicode():
            # ArrayMap ends in one contiguous array ordered by code point.
            first = start + size - 2 * len(table.cmap)
            slots = {cp: first + 2 * n for n, cp in enumerate(sorted(table.cmap))}
        elif fmt == 6 and (table.platformID, table.platEncID) == (1, 0):
            first, count = unpack_from(">HH", data, start + 6)
            slots = {ord(bytes([first + n]).decode("mac_roman")): start + 10 + 2 * n
                     for n in range(count)}
        else:
            raise Fault("OUTLINE_CMAP", format=fmt)
        for char, positions in maps.items():
            slot = slots[ord(char)]
            if unpack_from(">H", data, slot)[0] != font.getGlyphID(names[char][0]):
                raise Fault("OUTLINE_CMAP", character=char)
            if slot not in positions:  # the Unicode subtables share storage
                positions.append(slot)
    return maps


def outline_source():
    """Public drawings and metrics plus the trusted template and its patch locations."""
    spec = source_spec(ROOT)
    raw, license_data = source_files(ROOT, spec)
    font = read_font(raw)
    cmap = font.getBestCmap()
    alphabet = string.ascii_letters + string.digits + "ß" + string.punctuation
    names = {char: [cmap[ord(char)]] for char in alphabet}
    glyphs = {char: [_drawing(font, cmap[ord(char)], "Original")] for char in alphabet}
    plain_zero = {"character": "0", "glyph": "zero.alt02", "label": "Plain zero"}
    for choice in [*choices(), plain_zero]:
        char, glyph = choice["character"], choice["glyph"]
        names[char].append(glyph)
        glyphs[char].append(_drawing(font, glyph, choice["label"].split()[0]))
    data = _template(raw, glyphs, names, license_data.decode())
    return {"sha256": spec["sha256"], "font": base64.b64encode(data).decode(),
            "templateSha256": sha256(data), "program": _program(data, names),
            "units": font["head"].unitsPerEm, "cell": font["hhea"].advanceWidthMax,
            "ascent": font["hhea"].ascent, "descent": font["hhea"].descent,
            "capHeight": font["OS/2"].sCapHeight, "xHeight": font["OS/2"].sxHeight,
            "glyphs": glyphs, "license": license_data.decode()}
