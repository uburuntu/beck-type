"""Compare mapped drawings and selected public font properties across builds."""
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb

from .shaping import _face


_METRICS = {
    "head": ("unitsPerEm",),
    "hhea": ("ascent", "descent", "lineGap"),
    "OS/2": ("usWeightClass", "usWidthClass", "fsSelection", "sTypoAscender", "sTypoDescender",
             "sTypoLineGap", "usWinAscent", "usWinDescent", "sxHeight", "sCapHeight"),
    "post": ("isFixedPitch", "italicAngle", "underlinePosition", "underlineThickness"),
}


def _instances(font):
    # Compare the names users see, independent of name IDs and fvar ordering.
    groups = {}
    if "fvar" in font:
        for item in font["fvar"].instances:
            name = font["name"].getDebugName(item.subfamilyNameID) or ""
            ps = font["name"].getDebugName(item.postscriptNameID) if item.postscriptNameID != 65535 else None
            groups.setdefault(name, []).append({"postscript": ps, "at": dict(sorted(item.coordinates.items()))})
    for items in groups.values():
        items.sort(key=lambda item: (item["postscript"] or "", tuple(item["at"].items())))
    return groups


def _properties(font):
    return {
        "names": {str(i): font["name"].getDebugName(i) for i in (1, 2, 4, 6, 16, 17)},
        "metrics": {f"{table}.{key}": getattr(font[table], key, None)
                    for table, keys in _METRICS.items() if table in font for key in keys},
        "axes": {a.axisTag: [a.minValue, a.defaultValue, a.maxValue, a.flags]
                 for a in font["fvar"].axes} if "fvar" in font else {},
        "instances": _instances(font),
        "features": {f"{table}.{r.FeatureTag}": True
                     for table in ("GSUB", "GPOS") if table in font and font[table].table.FeatureList
                     for r in font[table].table.FeatureList.FeatureRecord},
    }


def _locations(before, after):
    result = [{}]
    axes = before["axes"]
    for tag, axis in sorted(axes.items()):
        if axis == after["axes"].get(tag):
            low, default, high, _ = axis
            for value in (low, high):
                if value != default:
                    result.append({tag: value})
    if axes == after["axes"]:
        for font in (before, after):
            for name, instances in sorted(font["instances"].items()):
                for item in instances:
                    at = {tag: value for tag, value in item["at"].items() if value != axes[tag][1]}
                    if at not in result:
                        result.append(at)
    return result


def _mapped(font):
    order = font.getReverseGlyphMap()
    return {cp: order[name] for cp, name in (font.getBestCmap() or {}).items() if order.get(name)}


def _path(font, gid):
    # HarfBuzz resolves variation deltas, components and offsets before drawing.
    pen = RecordingPen()
    font.draw_glyph_with_pen(gid, pen)
    return pen.value


def compare(before: TTFont, after: TTFont, allow_additions=False) -> dict:
    """Count each changed codepoint once per category, with its first failing location.

    Compare unhinted path commands and horizontal advances in native font units.
    Unencoded glyphs, layout behavior and unsampled axis values need separate probes.
    """
    faces = [_face(font) for font in (before, after)]
    left, right = _properties(before), _properties(after)
    old, new = _mapped(before), _mapped(after)
    if not old or not new:
        raise ValueError("Comparison requires Unicode mappings in both fonts")
    counts = dict.fromkeys((*left, "removed", "added", "outlines", "advances"), 0)
    examples = {key: [] for key in counts}

    def record(key, **detail):
        counts[key] += 1
        if counts[key] <= 5:
            examples[key].append(detail)

    for key, fields in left.items():
        for field in sorted(fields.keys() | right[key].keys()):
            a, b = fields.get(field), right[key].get(field)
            if a != b:
                record(key, field=field, before=a, after=b)
    for key, codes in (("removed", old.keys() - new.keys()), ("added", new.keys() - old.keys())):
        for cp in sorted(codes):
            record(key, codepoint=f"U+{cp:04X}")

    locations = _locations(left, right)
    shared = sorted(old.keys() & new.keys())
    drawings, widths = set(), set()
    for at in locations:
        a, b = map(hb.Font, faces)
        a.set_variations(at)
        b.set_variations(at)
        for cp in shared:
            if cp not in drawings and _path(a, old[cp]) != _path(b, new[cp]):
                drawings.add(cp)
                record("outlines", codepoint=f"U+{cp:04X}", at=at)
            if cp not in widths:
                x, y = a.get_glyph_h_advance(old[cp]), b.get_glyph_h_advance(new[cp])
                if x != y:
                    widths.add(cp)
                    record("advances", codepoint=f"U+{cp:04X}", at=at, before=x, after=y)
    ok = not any(n for key, n in counts.items() if key != "added" or not allow_additions)
    return {"ok": ok, "code": None if ok else "FONT_CHANGED", "allow_additions": allow_additions,
            "before": len(old), "after": len(new), "locations": locations,
            "counts": counts, "examples": examples}


def compare_artifacts(before, after, before_sha, after_sha, *, match="mapped", allow_additions=False, expect_additions=None):
    """Compare freshly read files, retaining container and sfnt differences as evidence."""
    def table(font, tag):
        if tag not in font.reader:
            return None
        raw = font.reader[tag]
        # The checksum adjustment depends on table order, sfnt padding and container.
        return raw[:8] + raw[12:] if tag == "head" else raw

    changed = [str(tag) for tag in sorted(set(before.reader.keys()) | set(after.reader.keys()))
               if table(before, tag) != table(after, tag)]
    report = compare(before, after, allow_additions or expect_additions is not None)
    if expect_additions is not None:
        expected = set(map(ord, expect_additions))
        actual = _mapped(after).keys() - _mapped(before).keys()
        report["additions"] = {"expected": [f"U+{cp:04X}" for cp in sorted(expected)],
                               "missing": [f"U+{cp:04X}" for cp in sorted(expected - actual)],
                               "unexpected": [f"U+{cp:04X}" for cp in sorted(actual - expected)]}
        if expected != actual:
            report.update(ok=False, code="ADDITIONS_MISMATCH")
    report.update(match=match, byte_equal=before_sha == after_sha, changed_tables=changed,
                  before_sha256=before_sha, after_sha256=after_sha)
    if match == "bytes" and before_sha != after_sha:
        report.update(ok=False, code="BYTES_CHANGED")
    elif match == "tables" and changed:
        report.update(ok=False, code="TABLES_CHANGED")
    return report
