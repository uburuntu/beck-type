"""Compare two HarfBuzz runs with a single OpenType feature switched off and on."""
from copy import deepcopy
from io import BytesIO
import math
import re
import unicodedata
from struct import error as StructError

from fontTools.ttLib import TTFont, TTLibError
import uharfbuzz as hb


def _tag(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9]{4}", value)


def validate_case(case):
    """Validate one project case without quoting the sample in diagnostics."""
    required = {"id", "text", "feature", "expect"}
    optional = {"language", "at", "preserve_positions", "on_glyphs"}
    if not isinstance(case, dict) or not required <= case.keys():
        raise ValueError("Each case needs id, text, feature and expect")
    if case.keys() - required - optional:
        raise ValueError("Optional case fields are language, at, preserve_positions and on_glyphs")
    if not isinstance(case["id"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", case["id"]):
        raise ValueError("Use a case id starting with a letter or digit and containing only A-Z, a-z, 0-9, ._-")
    text = case["text"]
    if not isinstance(text, str) or not text or re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]", text):
        raise ValueError("Case text must be one nonempty Unicode run without control characters")
    if not _tag(case["feature"]):
        raise ValueError("Use a four-letter or alphanumeric OpenType feature tag")
    if case["expect"] not in ("change", "same"):
        raise ValueError("Case expect must be change or same")
    language = case.get("language", "und")
    if not isinstance(language, str) or not re.fullmatch(r"[A-Za-z]{2,8}(-[A-Za-z0-9]{1,8})*", language):
        raise ValueError("Use a language tag such as en, bg or sr-Cyrl")
    if not isinstance(case.get("preserve_positions", False), bool):
        raise ValueError("Case preserve_positions must be a boolean")
    if "on_glyphs" in case:
        names = case["on_glyphs"]
        if not isinstance(names, list) or not names or not all(
            isinstance(s, str) and s.isprintable() and s and " " not in s for s in names
        ):
            raise ValueError("Case on_glyphs must be a nonempty list of glyph names")
    at = case.get("at", {})
    if not isinstance(at, dict) or any(
        not _tag(tag) or type(value) not in (int, float) or isinstance(value, float) and not math.isfinite(value)
        for tag, value in at.items()
    ):
        raise ValueError("Case at must map four-character axis tags to finite numbers")


def _features(face):
    # Require an actual language-system reference, including the default
    # language (0xffff). An orphan FeatureRecord cannot activate a lookup.
    tags = set()
    for table in ("GSUB", "GPOS"):
        for script in range(len(face.get_table_script_tags(table))):
            tags.update(face.get_language_feature_tags(table, script))
            for lang in range(len(face.get_script_language_tags(table, script))):
                tags.update(face.get_language_feature_tags(table, script, lang))
    return tags


def _face(font):
    # TTFont.save can update metadata and table contents. Keep the input intact.
    snapshot = deepcopy(font)
    snapshot.flavor = None
    snapshot.recalcTimestamp = False
    stream = BytesIO()
    snapshot.save(stream)
    return hb.Face(stream.getvalue())


def _shape(font, text, language, tag, enabled):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.language = language
    buf.guess_segment_properties()
    hb.shape(font, buf, {tag: enabled})
    return [
        {"gid": g.codepoint, "cluster": g.cluster, "advance": [p.x_advance, p.y_advance],
         "offset": [p.x_offset, p.y_offset]}
        for g, p in zip(buf.glyph_infos or (), buf.glyph_positions or (), strict=True)
    ]


def _probe(face, features, axes, glyphs, case):
    result = {"id": case["id"], "feature": case["feature"], "expect": case["expect"],
              "at": case.get("at", {}), "language": case.get("language", "und"),
              "preserve_positions": case.get("preserve_positions", False)}

    def finish(code=None, **details):
        return {**result, "ok": code is None, "code": code, **details}

    if face is None or not face.glyph_count:
        return finish("SHAPE_INVALID")
    if case["feature"] not in features:
        return finish("FEATURE_MISSING")
    for tag, value in sorted(result["at"].items()):
        if tag not in axes:
            return finish("AXIS_MISSING", axis=tag, available=sorted(axes))
        axis = axes[tag]
        if not axis.min_value <= value <= axis.max_value:
            return finish("AXIS_RANGE", axis=tag, limits=[axis.min_value, axis.max_value])

    # One font per case keeps variation coordinates from leaking into controls.
    font = hb.Font(face)
    font.set_variations(result["at"])
    text = case["text"]
    missing = [i for i, ch in enumerate(text) if not font.get_nominal_glyph(ord(ch))]
    if missing:
        unmapped = [f"U+{ord(text[i]):04X}" for i in missing]
        # A missing mark can still shape correctly through canonical composition.
        # Feed the original run to HarfBuzz and still reject .notdef below.
        if any(not font.get_nominal_glyph(ord(ch)) for ch in unicodedata.normalize("NFC", text)):
            return finish("GLYPH_MISSING", indices=missing, codepoints=unmapped)
        result["unmapped_input"] = unmapped
    try:
        for key, enabled in (("off", False), ("on", True)):
            run = _shape(font, text, result["language"], case["feature"], enabled)
            result[key] = run
            if not run or any(g["gid"] >= face.glyph_count or g["cluster"] >= len(text) for g in run):
                return finish("SHAPE_INVALID", run=key)
            if any(g["gid"] == 0 for g in run):
                return finish("GLYPH_MISSING", run=key)
    except (hb.HarfBuzzError, ValueError):
        return finish("SHAPE_INVALID")

    off, on = result["off"], result["on"]
    changes = [field for field in ("gid", "cluster", "advance", "offset")
               if [g[field] for g in off] != [g[field] for g in on]]
    result["changes"] = changes
    if "on_glyphs" in case:
        actual = [glyphs[g["gid"]] for g in on] if glyphs else None
        result["on_glyphs"] = {"expected": case["on_glyphs"], "actual": actual}
        if actual != case["on_glyphs"]:
            return finish("GLYPH_SEQUENCE")
    if result["preserve_positions"] and any(field != "gid" for field in changes):
        return finish("POSITIONS_CHANGED")
    if case["expect"] == "change" and not changes:
        return finish("EXPECTED_CHANGE")
    if case["expect"] == "same" and changes:
        return finish("EXPECTED_SAME")
    return finish()


def probe_all(font: TTFont, cases) -> list[dict]:
    """Run validated cases against one snapshot, including unsaved changes and WOFF2."""
    cases = list(cases)
    if not cases:
        return []
    glyphs = None
    try:
        face = _face(font)
        features = _features(face)
        axes = {a.tag: a for a in face.axis_infos}
        # FontTools synthesizes names from cmap when the source omits them.
        if any("on_glyphs" in c for c in cases) and (
            "CFF " in font or "post" in font and font["post"].formatType in (1.0, 2.0, 2.5)
        ):
            glyphs = font.getGlyphOrder()
            if len(glyphs) != face.glyph_count:
                glyphs = None
    except (TTLibError, hb.HarfBuzzError, OSError, StructError, AssertionError, KeyError, ValueError,
            IndexError, AttributeError, TypeError, OverflowError, ZeroDivisionError):
        face, features, axes = None, set(), {}
    return [_probe(face, features, axes, glyphs, case) for case in cases]


def probe(font: TTFont, case: dict) -> dict:
    """Run one validated case. A change is any glyph, cluster, advance or offset difference."""
    return probe_all(font, [case])[0]
