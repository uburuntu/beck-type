"""Verify each unhinted static endpoint against its own standalone master."""

import sys
from pathlib import Path

import freetype


def paint(face, code, size):
    face.set_pixel_sizes(0, size)
    face.load_char(code, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
    slot = face.glyph
    image = slot.bitmap
    return (
        slot.bitmap_left,
        slot.bitmap_top,
        slot.advance.x,
        image.width,
        image.rows,
        bytes(image.buffer),
    )


def endpoints(root, name, dest):
    for style in ["Regular", "Bold"]:
        first = freetype.Face(str(root / style / (name + ".ttf")))
        second = freetype.Face(str(root / dest / (style + ".ttf")))
        codes = {c for c, g in first.get_chars() if g}
        assert codes == {c for c, g in second.get_chars() if g}
        mismatches = [
            (chr(c), size)
            for size in [16, 28, 44, 96]
            for c in codes
            if paint(first, c, size) != paint(second, c, size)
        ]
        assert not mismatches, (style, len(mismatches), mismatches[:8])
        print(name, style, len(codes) * 4, "FreeType readings match the original")


if __name__ == "__main__":
    endpoints(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
