"""Check deterministic Wire Geist inputs against Wayline’s own public grammar."""
import json
from pathlib import Path
import random
import re
import sys

import uharfbuzz as hb

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from qa.probes.wire_geist import random_line
from toolkit.fonts import ROOT, Fault, check_substitution, read_font

SEED = 606
STYLES = ("Regular", "Bold")
DIST = ROOT / "dist"

# Freeze expectations independently of the compiler. A new token or feature
# tag must be reviewed with the near-misses before changing this contract.
def spell(token):
    """A pure-text recognizer independent of the compiler's rule expansion."""
    match = re.fullmatch(r"(<)?([.=\-])\2{1,7}(>)?", token)
    if not match:
        return None
    left, character, right = match.groups()
    if not (left or right):
        return None
    start = "left" if left else "start"
    shaft = "dash" if character == "." else "middle"
    end = "right" if right else "end"
    names = [start, *[shaft] * (len(token) - 2), end]
    if character == "=":
        return ["double" + glyph.title() for glyph in names]
    return names


def builds(folder=DIST):
    for stem, width in (("BeckWayline", 600), ("BeckWaylineNarrow", 500)):
        files = [folder / f"{stem}-{style}.ttf" for style in STYLES]
        if stem == "BeckWaylineNarrow" and not any(path.exists() for path in files):
            continue
        for path in files:
            if not path.is_file():
                raise FileNotFoundError(f"Build both weights. Missing {path}")
            yield path, width


def corpus():
    rng = random.Random(SEED)
    return [random_line(rng) for _ in range(5_000)]


def verify(raw, name, width, lines):
    font = hb.Font(hb.Face(raw))
    with read_font(raw) as ttf:
        outputs = {name.removeprefix("wayline."): i for i, name in enumerate(ttf.getGlyphOrder())
                   if name.startswith("wayline.")}
    matching = 0
    for row, text in enumerate(lines):
        expected = {}
        for run in re.finditer(r"[<>=!.-]+", text):
            sequence = spell(run.group())
            if sequence:
                expected.update(enumerate((outputs[name] for name in sequence), run.start()))
        matching += bool(expected)
        try:
            check_substitution(font, text, "ss06", expected, case=name, cell=width)
        except Fault as error:
            # Include the smallest input needed to reproduce the failure.
            raise RuntimeError(dict(error.detail, row=row, seed=SEED)) from error
    return {"cell": width, "matching": matching, "controls": len(lines) - matching}


def main():
    lines = corpus()
    result = {}
    for path, width in builds():
        summary = verify(path.read_bytes(), path.stem, width, lines)
        if summary["matching"] != 427 or summary["controls"] != 4_573:
            raise RuntimeError(f"Unexpected corpus coverage for {path.stem}: {summary}")
        result[path.stem] = summary
    print(json.dumps({"seed": SEED, "distinct": len(set(lines)), "weights": result}))


if __name__ == "__main__":
    main()
