"""Shared, deterministic font I/O, metadata and shaping contracts."""
import hashlib
import io
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]


class Fault(Exception):
    def __init__(self, code, **details):
        self.detail = {"code": code, **details}
        super().__init__(code)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    digest = sha256(data)
    if digest != expected:
        raise Fault("SOURCE_CHANGED", path=str(path), actual=digest, expected=expected)
    return data


def as_bytes(font):
    stream = io.BytesIO()
    font.save(stream)
    return stream.getvalue()


def read_font(data):
    return TTFont(io.BytesIO(data), recalcTimestamp=False)


def woff2(data, verify):
    """Run the same family checks again on the decoded web font."""
    font = read_font(data)
    font.flavor = "woff2"
    compressed = as_bytes(font)
    decoded = read_font(compressed)
    decoded.flavor = None
    verify(as_bytes(decoded))
    return compressed


def rename_static(font, *, family, style, version, description, license_text):
    name = font["name"]
    ps = family.replace(" ", "") + "-" + style.replace(" ", "")
    fields = {1: family, 2: style, 3: f"{version};NONE;{ps}", 4: family + " " + style,
              5: "Version " + version, 6: ps, 8: "Beck Type", 10: description,
              13: license_text.rstrip(), 14: "https://openfontlicense.org/"}
    name.names = [n for n in name.names if n.nameID not in {*fields, 16, 17, 18, 20, 21, 22, 25}]
    for n, value in fields.items():
        name.setName(value, n, 3, 1, 0x409)
    font["head"].fontRevision = float(version)
    font["OS/2"].achVendID = "NONE"


def shape(font, text, settings=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, settings or {})
    return [(g.codepoint, g.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


def check_substitution(font, text, tag, expected, *, case, cell=None):
    """Require exactly the named changes by character index, preserving all placement."""
    off = shape(font, text, {tag: False})
    on = shape(font, text, {tag: True})
    if len(off) != len(text) or len(on) != len(text):
        raise Fault("GLYPH_COUNT", case=case, text=text, expected=len(text), off=len(off), on=len(on))
    for index, (before, after) in enumerate(zip(off, on)):
        wanted = (expected.get(index, before[0]), *before[1:])
        if not before[0] or not after[0]:
            raise Fault("COVERAGE", case=case, text=text, index=index)
        if (before[1] != index or after != wanted or (index in expected and before == after)
                or (cell is not None and before[2:] != (cell, 0, 0, 0))):
            raise Fault("SUBSTITUTION", case=case, text=text, index=index,
                        expected=wanted, actual=after, original=before, cell=cell)


def check_cell_sets(source, result, text, substitutions, *, case, cell):
    """Test every combination of independent, disjoint features against the source."""
    from itertools import product

    original = shape(source, text)
    if shape(result, text) != original:
        raise Fault("DEFAULT_CHANGED", case=case, text=text)
    occupied = {}
    for tag, changes in substitutions.items():
        for index in changes:
            if not 0 <= index < len(text) or index in occupied:
                raise Fault("CELL_CONFLICT", tags=[occupied.get(index), tag], index=index, case=case)
            occupied[index] = tag
        check_substitution(result, text, tag, changes, case=case, cell=cell)
    for flags in product((False, True), repeat=len(substitutions)):
        settings = dict(zip(substitutions, flags))
        expected = list(original)
        for tag, enabled in settings.items():
            if enabled:
                for i, gid in substitutions[tag].items():
                    expected[i] = (gid, *original[i][1:])
        if shape(result, text, settings) != expected:
            raise Fault("CELL_COMBINATION", case=case, tags=settings, text=text)
