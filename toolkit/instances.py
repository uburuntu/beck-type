"""Compile static TrueType instances with disjoint character-map switches.

The template provides all the drawings and contextual layout. A program only
touches indexed, aligned 16-bit fields in its cmap and Windows name records.
"""
from struct import pack, pack_into, unpack_from

from fontTools.ttLib.sfnt import calcChecksum
from fontTools.ttLib.tables._c_m_a_p import cmap_format_4

from .fonts import Fault, as_bytes, read_font, sha256


class ArrayMap(cmap_format_4):
    """One indexed glyph array per contiguous range, without delta compression."""

    def compile(self, ttFont):
        runs = []
        ids = []
        for cp, glyph in sorted(self.cmap.items()):
            if cp >= 0xFFFF:
                raise Fault("INSTANCE_BMP", character=cp)
            if not runs or cp != runs[-1][1] + 1:
                runs.append([cp, cp, len(ids)])
            runs[-1][1] = cp
            ids.append(ttFont.getGlyphID(glyph))
        # Format 4 ends in a sentinel segment with idDelta=1.
        count = len(runs) + 1
        size = 16 + count * 8 + len(ids) * 2
        if size > 65535:
            raise Fault("INSTANCE_CMAP_SIZE", size=size)
        selector = count.bit_length() - 1
        search = 2 << selector
        words = [4, size, self.language, count * 2, search, selector, 2 * count - search]
        words.extend(end for _, end, _ in runs)
        words.extend([65535, 0])
        words.extend(start for start, _, _ in runs)
        words.extend([65535, *([0] * (count - 1)), 1])
        words.extend(2 * (count - i + index) for i, (_, _, index) in enumerate(runs))
        words.extend([0, *ids])
        return pack(f">{len(words)}H", *words)


def template(font, maps, marker):
    """Consume a renamed static font and return an immutable template and program.

    The caller embeds marker + N zeros in the four install names. Map keys
    establish the profile order. The source tables must agree on Unicode.
    """
    if not maps or not marker or "fvar" in font or font.flavor or "glyf" not in font:
        raise Fault("INSTANCE_SOURCE")
    cmap = font.getBestCmap()
    if not cmap or any(t.format != 4 or not t.isUnicode() or t.cmap != cmap or t.language != 0
                       for t in font["cmap"].tables):
        raise Fault("INSTANCE_CMAP")
    tables = []
    for old in font["cmap"].tables:
        sub = ArrayMap(4)
        sub.platformID, sub.platEncID, sub.language, sub.cmap = old.platformID, old.platEncID, 0, cmap
        tables.append(sub)
    font["cmap"].tables = tables
    data = as_bytes(font)
    with read_font(data) as check:
        if check.getBestCmap() != cmap:
            raise Fault("INSTANCE_CMAP_ROUNDTRIP")

    checksums, starts = {}, {}
    for n in range(unpack_from(">H", data, 4)[0]):
        pos = 12 + 16 * n
        tag, _, offset, length = unpack_from(">4sIII", data, pos)
        checksums[tag] = pos + 4
        starts[tag] = offset, length
    start, length = starts[b"cmap"]
    # Both encoding records reference the one deduplicated format 4 array.
    glyphs = start + length - len(cmap) * 2
    slots = {cp: glyphs + 2 * i for i, cp in enumerate(sorted(cmap))}
    start, length = starts[b"name"]
    name = data[start:start + length]
    token = marker.encode("utf-16-be") + b"\x000" * len(maps)
    names = []
    pos = name.find(token)
    while pos >= 0:
        names.append(start + pos + len(marker.encode("utf-16-be")))
        pos = name.find(token, pos + len(token))
    # Family, unique ID, full name and PostScript name. A name table may
    # deduplicate suffixes, so require that all the records are present.
    if not names or any(token not in font["name"].getName(i, 3, 1, 1033).toBytes() for i in (1, 3, 4, 6)):
        raise Fault("INSTANCE_NAMES")
    occupied = {}
    writes = {}
    for index, (key, mapping) in enumerate(maps.items()):
        fields = []
        for cp, glyph in sorted(cmap.items()):
            if glyph not in mapping or glyph == mapping[glyph]:
                continue
            if cp in occupied:
                raise Fault("INSTANCE_CONFLICT", character=cp, features=[occupied[cp], key])
            occupied[cp] = key
            fields.append([slots[cp], font.getGlyphID(mapping[glyph]), checksums[b"cmap"]])
        if not fields:
            raise Fault("INSTANCE_EMPTY", feature=key)
        fields.extend([base + 2 * index, 49, checksums[b"name"]] for base in names)
        if any(offset % 2 for offset, _, _ in fields):
            raise Fault("INSTANCE_ALIGNMENT", feature=key)
        writes[key] = fields
    program = {"version": 1, "size": len(data), "sha256": sha256(data),
               "adjustment": starts[b"head"][0] + 8, "writes": writes}
    return data, program


def instance(data, program, choices):
    if program["version"] != 1 or sha256(data) != program["sha256"]:
        raise Fault("INSTANCE_TEMPLATE")
    if (not isinstance(choices, dict) or choices.keys() != program["writes"].keys()
            or not all(type(v) is bool for v in choices.values())):
        raise Fault("INSTANCE_CHOICES")
    buf = bytearray(data)
    adjust = program["adjustment"]
    total = 0
    for key, fields in program["writes"].items():
        if not choices[key]:
            continue
        for offset, value, checksum in fields:
            old = unpack_from(">H", buf, offset)[0]
            delta = (value - old) << (0 if offset & 2 else 16)
            pack_into(">H", buf, offset, value)
            current = unpack_from(">I", buf, checksum)[0]
            pack_into(">I", buf, checksum, (current + delta) & 0xFFFFFFFF)
            total += delta
    # Each change contributes once to the data and once to its directory entry.
    original = unpack_from(">I", buf, adjust)[0]
    pack_into(">I", buf, adjust, (original - 2 * total) & 0xFFFFFFFF)
    return bytes(buf)


def check_tables(data):
    if calcChecksum(data) != 0xB1B0AFBA:
        raise Fault("INSTANCE_CHECKSUM")
    with read_font(data) as font:
        for tag in ("cmap", "name"):
            if calcChecksum(font.reader[tag]) != font.reader.tables[tag].checkSum:
                raise Fault("INSTANCE_CHECKSUM", table=tag)
