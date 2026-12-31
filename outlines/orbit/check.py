"""Check three Orbit Ticket exports against the independent lettering study."""

import argparse
from hashlib import sha256
from io import BytesIO
from itertools import product
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb

# Advance, left bearing and SHA-256 prefix of SVGPathPen commands, from the
# study TTFs. Compare drawn curves so a duplicate starting point on ◆ is harmless.
FIRST = {
    " ": (346,  0, "e3b0c44298fc1c14"),
    ".": (308, 68, "c212296740023a17"),
    "/": (496, 25, "c3596b0fa014a64d"),
    "0": (748, 66, "969855ee588e422a"),
    "1": (748, 97, "e1501391fddf4a27"),
    "2": (748, 68, "32c5aa492c93c1df"),
    "3": (748, 70, "c09be72724dec263"),
    "4": (748, 43, "b82b6554b0b949fd"),
    "5": (748, 74, "3f53d9d6855915e8"),
    "6": (748, 66, "aa9b8400743a88fb"),
    "7": (748, 66, "006904a8563fb7da"),
    "8": (748, 66, "af3dc82eaeacfe11"),
    "9": (748, 66, "1d44a233e57d43ff"),
    "B": (796, 66, "f8bd5b33c1e7d2cc"),
    "I": (293, 68, "78d34044b5feed11"),
    "O": (884, 56, "d4e9666975fda955"),
    "R": (791, 66, "0530937981e24d4e"),
    "T": (737, 24, "a21ddb7370466c92"),
    "А": (844, 26, "2c55c063843ebf8f"),
    "Б": (792, 66, "345f779403836eb3"),
    "И": (817, 66, "8d83ee9567f1eab0"),
    "О": (884, 56, "d4e9666975fda955"),
    "Р": (763, 66, "bbcaae930757dc74"),
    "Т": (737, 24, "a21ddb7370466c92"),
    "◆": (864, 72, "97f4bbf89322f8fe"),
}
SPLIT = (884, 56, "a56b6b3d51385729")
LETTER = {**FIRST, "O": SPLIT, "О": SPLIT}
REVISED = {**LETTER, "0": (748, 66, "1556081e141d5861")}
DIGITS = "0123456789"
# FreeType measurements of the study's 1050.80 in pixels.
WIDTHS = {16: 76.734375, 32: 153.484375, 64: 306.96875, 139: 666.625}


def shape(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return buf


def check(path, expected):
    data = path.read_bytes()
    with TTFont(BytesIO(data)) as font:
        hhea, os2 = font["hhea"], font["OS/2"]
        metrics = (
            font["head"].unitsPerEm, hhea.ascent, hhea.descent, hhea.lineGap,
            os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap,
            os2.usWinAscent, os2.usWinDescent, os2.sCapHeight,
        )
        if metrics != (1000, 840, -160, 0, 840, -160, 0, 840, 160, 720):
            raise SystemExit(f"{path} em or vertical metrics changed")
        names = {chr(cp): name for cp, name in font.getBestCmap().items()}
        if names.keys() != expected.keys():
            raise SystemExit(f"{path} mappings differ for {sorted(names.keys() ^ expected.keys())}")
        ids = {c: font.getGlyphID(name) for c, name in names.items()}
        glyphs = font.getGlyphSet()
        for char, name in names.items():
            if not ids[char]:
                raise SystemExit(f"{path} {char!r} maps to .notdef")
            if font["hmtx"][name] != expected[char][:2]:
                raise SystemExit(f"{path} {char!r} advance or bearing changed")
            pen = SVGPathPen(glyphs)
            glyphs[name].draw(pen)
            digest = sha256(pen.getCommands().encode()).hexdigest()[:16]
            if digest != expected[char][2]:
                raise SystemExit(f"{path} {char!r} differs from the expected drawing")

    shaping = hb.Font(hb.Face(data))
    runs = ["ORBIT / ОРБИТА", "ОРБИТА", DIGITS, "◆ 1028.00", "1050.80", "07/80", "195"]
    runs.extend(a + b for a, b in product(expected, repeat=2))
    for text in runs:
        buf = shape(shaping, text)
        actual = [
            (i.cluster, i.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)
        ]
        if actual != [(i, ids[c], expected[c][0], 0, 0, 0) for i, c in enumerate(text)]:
            raise SystemExit(f"{path} mapping or placement changed in {text!r}")

    prices = ["1050.80"] + [d * 4 + "." + d * 2 for d in DIGITS]
    for size, width in WIDTHS.items():
        shaping.scale = (size * 64, size * 64)
        for price in prices:
            run = shape(shaping, price)
            measured = sum(p.x_advance for p in run.glyph_positions) / 64
            if measured != width:
                raise SystemExit(f"{path} {price} at {size}px expected {width}px, got {measured}px")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("letter", type=Path)
    parser.add_argument("revised", type=Path)
    args = parser.parse_args()
    check(args.first, FIRST)
    check(args.letter, LETTER)
    check(args.revised, REVISED)
    print("25 mappings match all three studies. Only O and О change, then 0.")
    print("Metrics, 625 pairs and 11 prices at 16, 32, 64 and 139 px match.")
