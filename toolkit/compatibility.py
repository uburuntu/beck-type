"""Probe source behavior before allocating tags or drawing a new feature.

Clear means the sampled inputs survive default shaping in uniform cells. It does
not guarantee geometry, broader language support or every feature combination.
"""
from copy import deepcopy
import json
from pathlib import Path
from struct import error as StructError

from fontTools.ttLib import TTFont, TTLibError
from fontTools.varLib.instancer import instantiateVariableFont
import uharfbuzz as hb

from .fonts import Fault, as_bytes, read_font, sha256, shape


def _tags(font, key):
    if key not in font:
        return set()
    features = font[key].table.FeatureList
    return {r.FeatureTag for r in features.FeatureRecord} if features else set()


def _probe(font, shaper, tables, tag, samples, guards):
    cmap = font.getBestCmap()
    metrics = {}
    missing = []
    widths = set()
    for char in sorted(set("".join(samples) + guards)):
        name = cmap.get(ord(char))
        if name is None or not font.getGlyphID(name):
            missing.append(char)
            continue
        advance, lsb = font["hmtx"][name]
        metrics[char] = {"glyph": name, "advance": advance, "lsb": lsb}
        widths.add(advance)

    occupied = [key for key, tags in tables.items() if tag in tags]
    # The current cell installer appends to a static GSUB table.
    needs_gsub = "GSUB" not in font or any(
        getattr(font["GSUB"].table, key, None) is None
        for key in ("ScriptList", "FeatureList", "LookupList")
    )
    substitutions, clusters, positions, calt, dlig = [], [], [], [], []
    tokens = {}
    for text in samples:
        nominal = [metrics[c]["glyph"] if c in metrics else font.getGlyphName(0) for c in text]
        advances = [font["hmtx"][name][0] for name in nominal]
        run = shape(shaper, text)
        names = [font.getGlyphName(g[0]) for g in run]
        token = {"nominal": nominal, "shaped": names}
        if names != nominal:
            substitutions.append(text)
        if [g[1] for g in run] != list(range(len(text))):
            clusters.append(text)
            token["clusters"] = [g[1] for g in run]
        if [g[2:] for g in run] != [(w, 0, 0, 0) for w in advances]:
            positions.append(text)
            token["positions"] = [list(g[2:]) for g in run]
        for key, enabled, changed in (("calt", False, calt), ("dlig", True, dlig)):
            if not any(key in tags for tags in tables.values()):
                continue
            alternate = shape(shaper, text, {key: enabled})
            if alternate != run:
                changed.append(text)
                token[key + ("_on" if enabled else "_off")] = [font.getGlyphName(g[0]) for g in alternate]
        tokens[text] = token

    uniform = len(widths) == 1 and 0 not in widths
    conflict = occupied or missing or not uniform or needs_gsub or substitutions or clusters or positions
    return {
        "tag": tag, "status": "conflict" if conflict else "clear",
        "occupied": occupied, "needs_gsub": needs_gsub, "missing": missing,
        "nonuniform": not uniform, "cell": next(iter(widths)) if uniform and not missing else None,
        "metrics": metrics, "tokens": tokens,
        "substitutions": substitutions, "cluster_changes": clusters, "position_changes": positions,
        "calt_changes": calt, "dlig_changes": dlig,
    }


def _report(font, data, features, weight=None):
    if font.flavor or "glyf" not in font or not font.getBestCmap():
        raise Fault("COMPATIBILITY_FONT", expected="TrueType outlines and a Unicode cmap in a single TTF")
    axes = {a.axisTag: a for a in font["fvar"].axes} if "fvar" in font else {}
    coordinates = {key: axis.defaultValue for key, axis in axes.items()}
    source_weight = coordinates.get("wght", font["OS/2"].usWeightClass if "OS/2" in font else None)
    if weight is not None:
        axis = axes.get("wght")
        limits = [axis.minValue, axis.maxValue] if axis else [source_weight, source_weight]
        if (type(weight) not in (int, float) or limits[0] is None or not limits[0] <= weight <= limits[1]):
            raise Fault("WEIGHT_UNAVAILABLE", requested=weight, limits=limits)
        if axis:
            coordinates["wght"] = weight

    shaper_data = data
    if axes:
        # Use one static instance for both the cmap/metrics and the shaped runs.
        font = instantiateVariableFont(font, coordinates, static=True)
        shaper_data = as_bytes(font)
    shaper = hb.Font(hb.Face(shaper_data))
    tables = {table: _tags(font, table) for table in ("GSUB", "GPOS")}
    return {
        "family": font["name"].getBestFamilyName() if "name" in font else None,
        "version": font["name"].getDebugName(5) if "name" in font else None,
        "sha256": sha256(data), "units_per_em": font["head"].unitsPerEm,
        "weight": coordinates.get("wght", source_weight), "axes": coordinates,
        "features": {key: _probe(font, shaper, tables, *features[key]) for key in features},
    }


def inspect_font(path, probes, weight=None):
    """Describe one local TTF at its default axes, optionally pinning weight."""
    try:
        data = Path(path).read_bytes()
        with read_font(data) as font:
            return _report(font, data, probes, weight)
    except (TTLibError, OSError, StructError, ValueError, KeyError, IndexError, AssertionError,
            AttributeError, OverflowError, TypeError, ZeroDivisionError) as exc:
        raise Fault("COMPATIBILITY_FONT", path=str(path), detail=str(exc)) from exc


def preflight(font: TTFont, features):
    """Check the selected packages before changing an in-memory static source."""
    if "fvar" in font:
        raise Fault("COMPATIBILITY_FONT", expected="Pin all axes before installing features")
    # Saving a TTFont can rewrite metadata. Keep the caller's object untouched.
    copy = deepcopy(font)
    result = _report(copy, as_bytes(copy), features)
    conflicts = {key: item for key, item in result["features"].items() if item["status"] == "conflict"}
    if conflicts:
        raise Fault("FEATURE_CONFLICT", conflicts=conflicts)
    return result


def reports(out, report):
    """Create a portable local report, without redistributing the inspected fonts."""
    template = Path(__file__).with_name("compatibility.html").read_text(encoding="utf8")
    slot = "/*DATA*/null"
    if template.count(slot) != 1:
        raise Fault("TEMPLATE_SLOT", slot=slot)
    payload = json.dumps(report, separators=(",", ":")).replace("<", r"\u003c")
    return [out.add("compatibility.json", (json.dumps(report, indent=2) + "\n").encode()),
            out.add("compatibility.html", template.replace(slot, payload).encode())]
