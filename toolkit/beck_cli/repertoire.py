"""Check direct mappings for modern Cyrillic alphabets. See REPERTOIRES.md."""
import unicodedata

from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib import TTFont


def _profile(name, upper, sample, control, extra, guidance):
    alphabet = upper + upper.lower()
    decompositions = {}
    for char in alphabet + extra:
        nfd = unicodedata.normalize("NFD", char)
        if nfd != char:
            decompositions[char] = nfd
    # Belarusian Й decomposes to И + breve. Even the base can be outside
    # the alphabet, so include all additional characters in the review.
    components = extra + "".join(decompositions.values())
    return {
        "name": name, "alphabet": alphabet, "sample": sample, "control": control,
        "optional": [char for char in dict.fromkeys(components) if char not in alphabet],
        "decompositions": decompositions, "guidance": guidance,
    }


# Cased letters checked against CLDR 47 main exemplars. The review samples
# and selected additional characters are project choices, separate from counts.
PROFILES = {
    "ru": _profile(
        "Russian", "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ",
        "Ёж ёлка май замо́к", "Ее Ии замок", "\u0301",
        "Compare Ёё and Йй with their bases and decomposed spellings. Check stress placement.",
    ),
    "uk": _profile(
        "Ukrainian", "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ",
        "Ґанок ґрунт Єнот її Київ пʼять", "Гг Ее Іі Ии", "ʼ’'\u0301",
        "Distinguish Ґґ from Гг and Її from Іі. Check both dots on decomposed ї and apostrophe spacing.",
    ),
    "be": _profile(
        "Belarusian", "АБВГДЕЁЖЗІЙКЛМНОПРСТУЎФХЦЧШЫЬЭЮЯ",
        "Ёж ідзе ВОЎК воўк сям’я", "Ее Уу дж дз", "’'\u0301",
        "Compare Ўў with Уу and the decomposed forms. Check дж, дз and apostrophe spacing.",
    ),
    "bg": _profile(
        "Bulgarian", "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЬЮЯ",
        "България град път и ѝ", "Ии бгдпт", "Ѝѝ\u0300",
        "Compare и with ѝ. Review бгдпт with language bg and locl on and off in upright and italic.",
    ),
    "sr-Cyrl": _profile(
        "Serbian (Cyrillic)", "АБВГДЂЕЖЗИЈКЛЉМНЊОПРСТЋУФХЦЧЏШ",
        "Ђак Јован Љиљана њива кућа џеп", "Дд Лл Нн бгдпт", "\u0302",
        "Review бгдпт with language sr-Cyrl and locl on and off, especially in italic.",
    ),
}


def _missing(characters, cmap, glyphs, glyph_zero):
    missing = []
    for char in characters:
        glyph = cmap.get(ord(char))
        if glyph is None or glyph not in glyphs:
            reason = "unmapped"
        elif glyph in (glyph_zero, ".notdef"):
            reason = "notdef"
        else:
            # A space or collapsed contour can have a normal advance. Draw
            # through components and check the outline, including CFF curves.
            pen = AreaPen(glyphs)
            pen.skipMissingComponents = False
            glyphs[glyph].draw(pen)
            if pen.value:
                continue
            reason = "blank"
        missing.append({
            "character": char, "codepoint": f"U+{ord(char):04X}",
            "name": unicodedata.name(char), "reason": reason,
        })
    return missing


def coverage(font: TTFont, language: str) -> dict:
    """Inspect one open font at its default location without saving or closing it."""
    if language not in PROFILES:
        raise ValueError(f"Unknown repertoire {language!r}. Choose from {', '.join(PROFILES)}.")
    profile = PROFILES[language]
    alphabet = profile["alphabet"]
    cmap = (font.getBestCmap() or {}) if "cmap" in font else {}
    glyphs = font.getGlyphSet()
    zero = font.getGlyphName(0)
    missing = _missing(alphabet, cmap, glyphs, zero)
    review = {key: profile[key] for key in ("sample", "control", "guidance")}
    review["optional"] = profile["optional"].copy()
    review["decompositions"] = profile["decompositions"].copy()
    review["optional_missing"] = _missing(profile["optional"], cmap, glyphs, zero)
    return {
        "language": language, "name": profile["name"], "script": "Cyrl",
        "required": len(alphabet), "covered": len(alphabet) - len(missing),
        "complete": not missing, "missing": missing, "review": review,
        "scope": "Modern alphabet only. Direct Unicode mappings and nonzero signed outline area "
                 "at default axes. Shaping, localization and readability require separate review.",
    }
