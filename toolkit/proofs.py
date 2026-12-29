"""Validate blind fitting trials against a binary matrix with shared glyph IDs."""
from collections.abc import Mapping

import uharfbuzz as hb


class FittingError(ValueError):
    def __init__(self, code, **context):
        self.detail = {"code": code, **context}
        super().__init__(f"{code}: {context}")


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def validate_fitting(catalog):
    """Check coverage of the feature keys independently of presentation order."""
    if not isinstance(catalog, Mapping):
        raise FittingError("FITTING_CATALOG", expected="object")
    features = catalog.get("features")
    if not isinstance(features, Mapping) or not features or not all(map(_text, features)):
        raise FittingError("FITTING_FEATURES", expected="nonempty feature map")
    fitting = catalog.get("fitting")
    if not isinstance(fitting, Mapping) or not isinstance(fitting.get("rounds"), list):
        raise FittingError("FITTING_ROUNDS", expected="list")
    if not _text(fitting.get("family")):
        raise FittingError("FITTING_FAMILY", expected="nonempty family name")
    if not _text(fitting.get("sample")):
        raise FittingError("FITTING_SAMPLE", expected="nonempty passage")
    for key, feature in features.items():
        if not isinstance(feature, Mapping) or not _text(feature.get("title")):
            raise FittingError("FITTING_TITLE", key=key, expected="nonempty title")
        glyph = feature.get("glyph")
        if not _text(glyph) or len(glyph) != 1:
            raise FittingError("FITTING_GLYPH", key=key, expected="one character")
        options = feature.get("options")
        if (not isinstance(options, list) or len(options) != 2 or not all(map(_text, options))
                or options[0].strip() == options[1].strip()):
            raise FittingError("FITTING_OPTIONS", key=key, expected="distinct labels for false and true")
    remaining = dict.fromkeys(features)
    for index, item in enumerate(fitting["rounds"]):
        key = item.get("key") if isinstance(item, Mapping) else None
        if not _text(key) or key not in remaining:
            raise FittingError("FITTING_KEY", index=index, key=key, remaining=list(remaining))
        del remaining[key]
        lines = item.get("lines")
        if not isinstance(lines, list) or len(lines) != 4 or not all(map(_text, lines)):
            raise FittingError("FITTING_LINES", key=key, expected="four nonempty lines")
    if remaining:
        raise FittingError("FITTING_INCOMPLETE", missing=list(remaining))


def _glyphs(font, text, **context):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    ids = tuple(g.codepoint for g in buffer.glyph_infos)
    if not ids or 0 in ids:
        raise FittingError("FITTING_COVERAGE", **context, text=text)
    return ids


def verify_pairs(catalog, base, profiles):
    """Count one-bit pairs distinguished by every trial line and the final passage.

    All profiles for this base must use the same source and glyph ordering.
    A change to advances or offsets alone does not distinguish two letterforms.
    """
    validate_fitting(catalog)
    keys = list(catalog["features"])
    expected = 1 << len(keys)
    if not isinstance(profiles, Mapping) or len(profiles) != expected:
        raise FittingError("FITTING_MATRIX", base=base, expected=expected)
    fitting = catalog["fitting"]
    lines = {trial["key"]: trial["lines"] for trial in fitting["rounds"]}
    fonts = {}
    samples = {}
    for bits, data in profiles.items():
        if not isinstance(bits, str) or len(bits) != len(keys) or set(bits) - {"0", "1"}:
            raise FittingError("FITTING_BITS", base=base, profile=bits, width=len(keys))
        if not isinstance(data, bytes) or not (face := hb.Face(data)).glyph_count:
            raise FittingError("FITTING_FONT", base=base, profile=bits)
        fonts[bits] = hb.Font(face)
        samples[bits] = _glyphs(fonts[bits], fitting["sample"], base=base, profile=bits, field="sample")

    count = 0
    for bits, left in fonts.items():
        for index, key in enumerate(keys):
            if bits[index] == "1":  # Visit each undirected edge exactly once.
                continue
            other = bits[:index] + "1" + bits[index + 1:]
            for line, text in enumerate(lines[key]):
                context = {"base": base, "key": key, "line": line}
                a = _glyphs(left, text, profile=bits, **context)
                b = _glyphs(fonts[other], text, profile=other, **context)
                if a == b:
                    raise FittingError("FITTING_UNCHANGED", **context, pair=[bits, other], text=text)
            if samples[bits] == samples[other]:
                raise FittingError("FITTING_SAMPLE_UNCHANGED", base=base, key=key, pair=[bits, other])
            count += 1
    return count
