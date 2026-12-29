# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "opentype-feature-freezer==1.32.2",
#   "fonttools==4.61.1",
#   "uharfbuzz==0.55.0",
#   "brotli==1.2.0",
# ]
# ///
"""Differential check of Pairwise's one-to-one substitution step."""
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from opentype_feature_freezer import cli

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from families import pairwise
from toolkit.fonts import read_font


def compare(base, folder):
    prepared = pairwise.prepare(base)
    source = folder / f"{base}.ttf"
    source.write_bytes(prepared[0])
    count = 0
    for bits in product((False, True), repeat=len(pairwise.FORMS)):
        choices = dict(zip(pairwise.FORMS, bits, strict=True))
        expected = pairwise.compile_profile(base, choices, prepared)
        settings = pairwise.resolve(base, choices)
        tags = ",".join(tag for tag, on in settings.items() if on)
        out = folder / f"{base}-{pairwise.code(choices)}.ttf"
        status = cli.main(["-s", "latn", "-f", tags, str(source), str(out)])
        if status != 0:
            raise RuntimeError(f"{out.name} freezer exit status {status}")
        actual = out.read_bytes()
        with read_font(expected) as a, read_font(actual) as b:
            if a.getBestCmap() != b.getBestCmap():
                raise RuntimeError(f"{out.name} cmap mismatch with tags {tags!r}")
        pairwise.verify(actual, prepared[1], settings, base)
        count += 1
    return count


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        counts = {base: compare(base, Path(temp)) for base in pairwise.BASES}
    print(json.dumps({"profiles": counts, "cases_per_profile": len(pairwise.CASES),
                      "shape_comparisons": sum(counts.values()) * len(pairwise.CASES)}))
