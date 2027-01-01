"""Exercise a protected revision and deliberately broken copies in isolation."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
PLAN = HERE / "revision.json"
LABELS = HERE / "revision-samples.json"


def check(before, after, *, ok=False, samples=None):
    if samples is None:
        samples = LABELS.read_bytes()
    proc = subprocess.run(
        ["glyphry", "check", before, after, PLAN, "--samples", "-"],
        input=samples,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == (0 if ok else 1) and not proc.stderr, proc.stderr
    for label in json.loads(samples):
        assert label.encode() not in proc.stdout
    report = json.loads(proc.stdout)
    assert report["matches"] == ok
    assert report["checked"] == len(json.loads(samples))
    return report


def damage(source, dest, *, lost=False, digit=None, line=False, kern=False):
    with TTFont(source, recalcTimestamp=False) as font:
        table = font.getBestCmap()
        if digit:
            key = table[ord(digit)]
            advance, left = font["hmtx"][key]
            font["hmtx"][key] = advance + 1, left
        if lost:
            for cmap in font["cmap"].tables:
                cmap.cmap.pop(ord("Ж"), None)
        if line:
            font["OS/2"].usWinAscent += 1
        if kern:
            pair = " ".join(table[ord(c)] for c in "17")
            addOpenTypeFeaturesFromString(font, f"feature kern {{pos {pair} -30;}} kern;")
        font.save(dest)


def shifts(report):
    return {s["sample"]["index"]: s["advances"][1] - s["advances"][0] for s in report["shifted"]}


def trial(folder, work):
    before = folder / "optical/Lintel.ttf"
    after = folder / "reopened/Lintel.ttf"
    check(before, after, ok=True)
    assert check(before, before)["missing"]["redrawn"] == ["1"]
    bad = work / "damaged.ttf"
    damage(after, bad, lost=True)
    report = check(before, bad)
    assert report["unexpected"]["removed"] == ["Ж"]
    assert report["incomplete_after"] == [0] and not report["incomplete_before"]
    assert not report["shifted"]

    damage(after, bad, digit="7")
    report = check(before, bad)
    assert report["unexpected"]["metrics"] == ["7"]
    assert shifts(report) == {1: 1, 2: 1}

    damage(after, bad, digit="1")
    report = check(before, bad)
    assert not report["unexpected"]["metrics"] and report["wrong_metrics"] == ["1"]
    assert shifts(report) == {1: 2, 4: 1}
    # The directly measured advance must be protected even when the sample
    # doesn't contain the approved character or is itself incomplete.
    report = check(before, bad, samples=b'["Page 7"]')
    assert report["wrong_metrics"] == ["1"] and not report["shifted"]

    damage(after, bad, line=True)
    report = check(before, bad)
    assert report["actual"]["line_metrics"] and not report["shifted"]

    damage(after, bad, kern=True)
    report = check(before, bad)
    assert not report["wrong_metrics"] and shifts(report)[1] == -30

    damage(after, bad, lost=True, digit="1")
    report = check(before, bad)
    assert report["unexpected"]["removed"] == ["Ж"]
    assert report["wrong_metrics"] == ["1"]
    assert report["incomplete_after"] == [0] and shifts(report) == {1: 2, 4: 1}
    print("Revision matched. Caught missing drawings, metric drift, line clipping bounds and pair movement.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        trial(Path(sys.argv[1]), Path(tmp))
