"""Exercise a protected revision and deliberately broken copies in isolation."""

import json
import os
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


def action(work, before, after, *, ok=False, malformed=False):
    summary = work / "summary.md"
    summary.write_text("")
    samples = work / "private samples.json"
    if malformed:
        samples.write_text("[PrivateUnpublished")
    else:
        examples = json.loads(LABELS.read_bytes()) + ["PrivateUnpublished"]
        samples.write_text(json.dumps(examples))
    script = HERE.parents[1] / ".github/actions/glyphry-review/report.py"
    env = dict(
        os.environ,
        REVIEW_BEFORE=str(before),
        REVIEW_AFTER=str(after),
        REVIEW_PLAN=str(PLAN),
        REVIEW_SAMPLES=str(samples),
        GITHUB_STEP_SUMMARY=str(summary),
    )
    proc = subprocess.run([sys.executable, "-I", script], env=env, capture_output=True, check=False)
    assert proc.returncode == (0 if ok else 1) and not proc.stdout and not proc.stderr
    text = summary.read_text(encoding="utf-8")
    for sensitive in [
        *json.loads(LABELS.read_bytes()),
        "PrivateUnpublished",
        str(work),
        str(before),
        "sha256",
    ]:
        assert sensitive not in text
    return text


def trial(folder, work):
    before = folder / "optical/Lintel.ttf"
    after = folder / "reopened/Lintel.ttf"
    check(before, after, ok=True)
    approved = action(work, before, after, ok=True)
    assert "revision matched" in approved and "U+0031" in approved and "87 → 78" in approved
    assert "could not be checked" in action(work, before, after, malformed=True)
    assert check(before, before)["missing"]["redrawn"] == ["1"]
    bad = work / "damaged.ttf"
    damage(after, bad, lost=True)
    report = check(before, bad)
    assert report["unexpected"]["removed"] == ["Ж"]
    assert report["incomplete_after"] == [0] and not report["incomplete_before"]
    assert not report["shifted"]
    lost = action(work, before, bad)
    assert "Unexpected removals (1) · U+0416" in lost and "Incomplete after" in lost

    damage(after, bad, digit="7")
    report = check(before, bad)
    assert report["unexpected"]["metrics"] == ["7"]
    assert shifts(report) == {1: 1, 2: 1}
    assert "Unexpected metric changes (1) · U+0037" in action(work, before, bad)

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
    assert "windows_ascent" in action(work, before, bad)

    damage(after, bad, kern=True)
    report = check(before, bad)
    assert not report["wrong_metrics"] and shifts(report)[1] == -30

    damage(after, bad, lost=True, digit="1")
    report = check(before, bad)
    assert report["unexpected"]["removed"] == ["Ж"]
    assert report["wrong_metrics"] == ["1"]
    assert report["incomplete_after"] == [0] and shifts(report) == {1: 2, 4: 1}
    combined = action(work, before, bad)
    for fragment in ["U+0416", "Wrong metric values · U+0031", "545 → 546", "Sample 1", "Sample 4"]:
        assert fragment in combined, combined
    print("Revision matched. Caught missing drawings, metric drift, line clipping bounds and pair movement.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        trial(Path(sys.argv[1]), Path(tmp))
