"""Independently reopen Fathom Flora and shape every ordered pair and digit triple."""

import argparse
from io import BytesIO
from itertools import product
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont


def read(path):
    tt = TTFont(path, recalcTimestamp=False)
    tt.flavor = None
    data = BytesIO()
    tt.save(data)
    return tt, hb.Font(hb.Face(data.getvalue()))


def drawing(tt):
    glyphs = tt.getGlyphSet()
    for name in tt.getGlyphOrder():
        pen = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(pen)
        yield pen.value


def shape(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return tuple(
        (g.codepoint, g.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
    )


def check(directory):
    # This full export keeps glyph order. Include unmapped alternates.
    fonts = []
    original = directory / "sub/base.ttf"
    for path, edits in (
        (original, ""),
        (directory / "before.ttf", ""),
        (directory / "first/font.woff2", "0"),
        (directory / "rescue/font.woff2", "07"),
    ):
        tt, font = read(path)
        fonts.append(font)
        cmap = tt.getBestCmap()
        ids = {cp: tt.getGlyphID(name) for cp, name in cmap.items()}
        metrics = [tt["hmtx"][name] for name in tt.getGlyphOrder()]
        names = [tt["name"].getDebugName(i) for i in (0, 7, 9, 13, 14)]
        lines = [
            getattr(tt[table], field)
            for table, fields in {
                "head": ["unitsPerEm"],
                "hhea": ["ascent", "descent", "lineGap"],
                "OS/2": [
                    "sTypoAscender",
                    "sTypoDescender",
                    "sTypoLineGap",
                    "usWinAscent",
                    "usWinDescent",
                ],
            }.items()
            for field in fields
        ]
        records = (ids, metrics, names, lines)
        if path == original:
            assert len(ids) == 576 and not any(ord(c) in ids for c in "Ә漢")
            initial = records
            drawings = list(drawing(tt))
        else:
            assert records == initial, path
            changes = {
                i for i, (a, b) in enumerate(zip(drawings, drawing(tt), strict=True)) if a != b
            }
            assert changes == {ids[ord(c)] for c in edits}, (path, changes)
    for chars, count in ((map(chr, ids), 2), ("0123456789", 3)):
        total = 0
        for seq in product(chars, repeat=count):
            text = "".join(seq)
            expected = shape(fonts[0], text)
            for font in fonts[1:]:
                assert expected == shape(font, text), text
            total += 1
        print(
            f"HarfBuzz {hb.version_string()} · {total:,} runs of length {count} matched across all four fonts."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Retained build from build.py --keep")
    check(parser.parse_args().directory)
