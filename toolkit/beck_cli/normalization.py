"""Compare the shaped NFC and NFD spellings of required alphabet letters."""
import unicodedata

from fontTools.ttLib import TTFont
import uharfbuzz as hb

from .compare import _locations, _properties
from .repertoire import PROFILES
from .shaping import _face


def _run(font, language, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = language
    buf.guess_segment_properties()
    hb.shape(font, buf)
    # Cluster indices refer to two different input strings. Keep every
    # glyph in order, including both components of advances and offsets.
    return [
        {"gid": g.codepoint, "advance": [p.x_advance, p.y_advance], "offset": [p.x_offset, p.y_offset]}
        for g, p in zip(buf.glyph_infos or (), buf.glyph_positions or (), strict=True)
    ]


def _review(face, language, locations):
    profile = PROFILES[language]
    pairs = {c: text for c, text in profile["decompositions"].items() if c in profile["alphabet"]}
    issues = []
    font = hb.Font(face)
    for at in locations:
        font.set_variations(at)
        for char, text in pairs.items():
            nfc = _run(font, language, char)
            nfd = _run(font, language, text)
            if not nfc or not nfd or any(not 0 < g["gid"] < face.glyph_count for g in nfc + nfd):
                code = "NORMALIZATION_GLYPH_MISSING"
            elif nfc != nfd:
                code = "NORMALIZATION_MISMATCH"
            else:
                continue
            issues.append({"code": code, "character": char, "codepoint": f"U+{ord(char):04X}",
                           "decomposition": text, "at": at, "nfc": nfc, "nfd": nfd})

    # A shaper can recompose a whole letter even when the combining mark
    # cannot be used independently. Only claim success across all samples.
    failed = {issue["character"] for issue in issues}
    recomposed = []
    for char, text in pairs.items():
        missing = [f"U+{ord(c):04X}" for c in text
                   if unicodedata.combining(c) and not font.get_nominal_glyph(ord(c))]
        if missing and char not in failed:
            recomposed.append({"character": char, "missing": missing})
    return {"language": language, "ok": not issues, "checked": len(pairs) * len(locations),
            "locations": locations, "issues": issues, "composed_without_direct_marks": recomposed}


def normalization(font: TTFont, languages: list[str]) -> list[dict]:
    """Count one comparison per letter and location. Direct cmap coverage is separate."""
    if not languages:
        return []
    for language in languages:
        if language not in PROFILES:
            raise ValueError(f"Unknown repertoire {language!r}")
    face = _face(font)
    properties = _properties(font)
    locations = _locations(properties, properties)
    return [_review(face, language, locations) for language in languages]
