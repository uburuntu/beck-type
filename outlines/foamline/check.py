"""Compare two exported TrueType fonts with the original Foamline signwriter study."""

import argparse
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path

from fontTools.ttLib import TTFont
import uharfbuzz as hb


# Frozen from the signwriter's independent FontTools builds. Each row records
# advance, left bearing and the first 16 hex digits of the outline digest.
PLAIN = {
    "T": (687,  5, "7935a0b3194070ee"),
    "I": (429, 26, "82674d95c9df1039"),
    "D": (737, 35, "586951a356370301"),
    "E": (624, 32, "4e85c0fb02714da1"),
    "П": (738, 32, "e531b2f7890d9990"),
    "Р": (664, 34, "fdec3de16e86f26d"),
    "И": (781, 35, "e5a7f418625a9c5b"),
    "Л": (729, 14, "16c7d6a87b3795f3"),
    "В": (686, 35, "2ad7a397054caa15"),
    "/": (474,  6, "d76ee979db3894a0"),
    "-": (392, 34, "41f27ccba35ad7c3"),
    "–": (609, 36, "5b5b21f35adc7cd7"),
    " ": (180,  0, "5ae1625b488b3935"),
    "0": (632, 24, "94c4aa8bde798d00"),
    "1": (632, 44, "1b28a5e8716f5cc7"),
    "2": (632, 25, "6604b019a550cc50"),
    "3": (632, 28, "5ccc83a39f752692"),
    "4": (632, 14, "2b887194268d4b18"),
    "5": (632, 30, "7b48ebf0c460ea9e"),
    "6": (632, 28, "eec8ffed012b7d76"),
    "7": (632, 25, "729508cc64c7b33e"),
    "8": (632, 24, "efc96d3c0ed91e18"),
    "9": (632, 24, "8cb18070de28da54"),
}
WAVE = {**PLAIN, "0": (632, 24, "9061ccf7722708f3")}
KERN = {"TI": -10, "ПР": -15, "ИЛ": -10, "ЛИ": -10, "ИВ": -9}
TITLE = "TIDE / ПРИЛИВ"
FIGURES = "01 02 03 04 05 06 07 08 09"


def outline(glyf, name):
    points, ends, flags = glyf[name].getCoordinates(glyf)
    # Keep signed coordinates, contour boundaries and on-curve bits. Ignore
    # TrueType packing, hints, glyph IDs, names, timestamps and unmapped glyphs.
    data = [list(points), list(ends), [flag & 1 for flag in flags]]
    return sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()[:16]


def check_run(path, font, ids, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    if len(buf.glyph_infos) != len(text):
        raise SystemExit(f"{path} unexpected glyph count in {text!r}")
    for index, (info, pos) in enumerate(zip(buf.glyph_infos, buf.glyph_positions)):
        char = text[index]
        advance = PLAIN[char][0] + KERN.get(text[index:index + 2], 0)
        if (info.cluster, info.codepoint) != (index, ids[char]):
            raise SystemExit(f"{path} unexpected glyph at {index} in {text!r}")
        placement = pos.x_advance, pos.y_advance, pos.x_offset, pos.y_offset
        if placement != (advance, 0, 0, 0):
            raise SystemExit(
                f"{path} {text!r} at {index} expected ({advance}, 0, 0, 0), got {placement}"
            )


def check(path, reference):
    data = path.read_bytes()
    with TTFont(BytesIO(data)) as font:
        if font["head"].unitsPerEm != 1000:
            raise SystemExit(f"{path} expected 1000 units per em")
        cmap = {chr(cp): name for cp, name in font.getBestCmap().items()}
        if cmap.keys() != reference.keys():
            raise SystemExit(f"{path} mappings differ for {sorted(cmap.keys() ^ reference.keys())}")
        ids = {c: font.getGlyphID(name) for c, name in cmap.items()}
        drawings = {}
        for char, name in cmap.items():
            if not ids[char]:
                raise SystemExit(f"{path} {char!r} maps to .notdef")
            metrics = font["hmtx"][name]
            drawings[char] = outline(font["glyf"], name)
            if metrics != reference[char][:2]:
                raise SystemExit(
                    f"{path} {char!r} expected advance and bearing "
                    f"{reference[char][:2]}, got {metrics}"
                )
            if drawings[char] != reference[char][2]:
                raise SystemExit(f"{path} {char!r} differs from the expected drawing")
    shaping = hb.Font(hb.Face(data))
    for text in (TITLE, "ПРИЛИВ", TITLE + " 01–09", FIGURES):
        check_run(path, shaping, ids, text)
    for a, b in product(reference, repeat=2):
        check_run(path, shaping, ids, a + b)
    return drawings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plain", type=Path)
    parser.add_argument("wave", type=Path)
    args = parser.parse_args()
    before = check(args.plain, PLAIN)
    after = check(args.wave, WAVE)
    if {c for c in before if before[c] != after[c]} != {"0"}:
        raise SystemExit("Expected only the drawing of 0 to change")
    print("23 mappings match both studies. Only 0 changed. Metrics, title, figures and 529 pairs match.")


if __name__ == "__main__":
    main()
