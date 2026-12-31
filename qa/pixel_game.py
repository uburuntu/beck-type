"""Independent file checks for the pixel game trial. No Glyphry or network dependency."""

import argparse
from hashlib import sha256
from pathlib import Path
from string import ascii_letters, digits

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

PIXELIFY = "9ba86cd010a4de309d263ceff8e8044092c9db7efda869620cb9ff1c4389e8a5"
RUSSIAN = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
GAME_TEXT = ascii_letters + RUSSIAN + RUSSIAN.lower() + digits + " !:-"


def gaps(font):
    """Find missing mappings, empty ink bounds and unusable advances in this trial."""
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap() or {}
    for char in GAME_TEXT:
        name = cmap.get(ord(char))
        if not name or not font.getGlyphID(name) or font["hmtx"][name][0] <= 0:
            yield char
        elif char != " ":
            pen = BoundsPen(glyphs)
            glyphs[name].draw(pen)
            if pen.bounds is None or pen.bounds[0] == pen.bounds[2] or pen.bounds[1] == pen.bounds[3]:
                yield char


def outline(glyphs, name):
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    return pen.value


def compare(source, result):
    """Strict default-instance control for a repair confined to missing letters."""
    if source["head"].unitsPerEm != result["head"].unitsPerEm:
        raise ValueError("Changed units per em")
    before, after = source.getGlyphSet(), result.getGlyphSet()
    cmap = result.getBestCmap() or {}
    for cp, original in source.getBestCmap().items():
        current = cmap.get(cp)
        if not current or not result.getGlyphID(current):
            raise ValueError(f"Lost mapping U+{cp:04X}")
        if source["hmtx"][original] != result["hmtx"][current]:
            raise ValueError(f"Changed horizontal metrics U+{cp:04X}")
        if outline(before, original) != outline(after, current):
            raise ValueError(f"Changed drawing U+{cp:04X}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", help="Game font at its default instance")
    parser.add_argument("--pixelify", type=Path, help="Pinned source for the repair comparison")
    args = parser.parse_args()
    if not args.pixelify and not args.candidate:
        parser.error("Supply a candidate, the pinned source, or both")
    if args.pixelify:
        if sha256(args.pixelify.read_bytes()).hexdigest() != PIXELIFY:
            parser.error("Unexpected Pixelify Sans digest. See references/PIXEL_GAME.md")
        source = TTFont(args.pixelify)
        missing = list(gaps(source))
        if missing != ["О", "П"]:
            parser.error(f"Expected the two known gaps, found {missing}")
        print("Source control reproduced. Missing U+041E and U+041F.")
    if args.candidate:
        result = TTFont(args.candidate)
        missing = list(gaps(result))
        if missing:
            parser.error("Unusable game characters " + ", ".join(f"U+{ord(c):04X}" for c in missing))
        print(f"Basic file checks passed for {len(GAME_TEXT)} characters. Verify shaping and rendering separately.")
        if args.pixelify:
            try:
                compare(source, result)
            except ValueError as error:
                parser.error(str(error))
            print(f"Preserved drawings and horizontal metrics for {len(source.getBestCmap())} mappings.")


if __name__ == "__main__":
    main()
