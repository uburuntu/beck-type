"""Measure a ten-axis GSUB FeatureVariations experiment against static Inter."""
from itertools import product
import json
from pathlib import Path
import sys
from time import perf_counter

from fontTools.fontBuilder import FontBuilder
from fontTools.varLib.featureVars import addFeatureVariations
import uharfbuzz as hb

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from families import pairwise
from families.pairwise import extended
from toolkit.fonts import as_bytes, read_font, shape


def compare():
    raw, reference, maps = pairwise.prepare("inter", extended.EXTRA["features"])
    if len(maps) != 10:
        raise ValueError("Expected ten Inter switches")
    font = read_font(raw)
    axes = [(f"BX{i:02d}", 0.0, 0.0, 1.0, key) for i, key in enumerate(maps)]
    fb = FontBuilder(font=font)
    fb.setupFvar(axes, [])
    fb.setupGvar({})
    start = perf_counter()
    addFeatureVariations(font, [([{axis[0]: (0.5, 1.0)}], lookup)
                                for axis, lookup in zip(axes, maps.values(), strict=True)])
    data = as_bytes(font)
    seconds = perf_counter() - start
    proto = hb.Font(hb.Face(data))
    matched = 0
    sample = "Ila013469G modern"
    for flags in product((False, True), repeat=len(axes)):
        proto.set_variations(dict(zip((a[0] for a in axes), flags)))
        expected = shape(reference, sample, dict(zip(maps, flags)))
        if any(not glyph[0] for glyph in expected) or shape(proto, sample) != expected:
            bits = "".join(str(int(flag)) for flag in flags)
            raise ValueError(f"Variable prototype mismatch for {bits}, sample {sample!r}")
        matched += 1
    return {"axes": len(axes), "records": font["GSUB"].table.FeatureVariations.FeatureVariationCount,
            "bytes": len(data), "build_seconds": round(seconds, 3), "matches": matched,
            "profiles": 2 ** len(axes), "sample": sample}


if __name__ == "__main__":
    print(json.dumps(compare()))
