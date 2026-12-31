"""Replay the private Leaflet edit against the actual game, from a fresh copy."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from unicodedata import normalize

from build import BOOK, CUTS, LEAFLET, ROOT, build, drawings, game_data, samples, validate
from tests.game import check


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(root):
    return {str(p.relative_to(root)): sha(p) for p in root.rglob("*") if p.is_file()}


def glyphry(*args, reject=False):
    job = subprocess.run(["glyphry", *args], capture_output=True, check=False)
    if reject:
        assert job.returncode != 0, "An invalid edit went through"
        return json.loads(job.stderr)
    if job.returncode != 0:
        raise RuntimeError((job.stderr or job.stdout).decode())
    return json.loads(job.stdout)


def game(font, page):
    subprocess.run([sys.executable, "-B", ROOT / "build.py", "--font", font, page], check=True)


def check_names(font, logs, data):
    book, page = logs / "Decomposed.json", logs / "Decomposed.html"
    book.write_text(normalize("NFD", BOOK.read_text()))
    build(font, page, book)
    assert "МАКОВЫИ\u0306 ХОЛМ" in page.read_text()
    for label in samples(data):
        spelling = normalize("NFD", label)
        if spelling != label:
            validate(font, [spelling])
    # An unsupported stress mark, an invisible control and a canonical alias
    # must not slip through alongside a supported decomposed letter.
    for extra in ["\u0301", "\u200d", "K"]:
        try:
            validate(font, ["И\u0306" + extra])
        except ValueError as error:
            assert f"U+{ord(extra):04X}" in str(error)
        else:
            raise AssertionError(f"Unexpected coverage of {extra!r}")


def replay(out, browser):
    out.mkdir()
    logs = out / "checks"
    logs.mkdir()
    working = out / "Leaflet"
    original = out / "Original"
    shutil.copytree(LEAFLET, original, ignore=shutil.ignore_patterns("*.ttf"))
    glyphry("build", original)
    shutil.copytree(original, working)
    initial = manifest(working)
    baseline = original / "Leaflet.ttf"
    accepted = working / "Leaflet.ttf"
    data = game_data()
    write(logs / "game.json", check())
    write(logs / "doctor.json", glyphry("doctor"))
    game(baseline, logs / "Before.html")

    # Width protection and fallback checks are independent negative cases.
    refusal = glyphry("propose", working, "4", ROOT / "cut/wide.svg", reject=True)
    assert "advance" in refusal["error"]
    write(logs / "rejected-page.json", refusal)
    try:
        validate(baseline, ["NÉCTAR"])
    except ValueError as error:
        assert "U+00C9" in str(error)
        write(logs / "unsupported.json", {"text": "NÉCTAR", "missing": "U+00C9", "rejected": True})
    else:
        raise AssertionError("Unexpected fallback")
    assert initial == manifest(working)

    # Include every counter value for every meadow size and the hand-set labels.
    counters = sorted({len(level["routes"][0]) - 2 for level in data["levels"]})
    runs = samples(data) + [
        f"✿  {n:02} / {total:02}" for total in counters for n in range(total + 1)
    ]
    sample_file = logs / "runs.json"
    write(sample_file, runs)

    day = revise(working, logs / "day", "4", "04 / 34 · НЕКТАР", sample_file)
    moon = revise(working, logs / "night", "689", "06 / 18 · СВЕТЛЯКИ 09", sample_file)
    assert sha(working / "art/0034.svg") == sha(CUTS["4"])
    assert initial == manifest(original)
    assert sha(accepted) == moon["accepted"]
    assert day["accepted"] == moon["initial"]
    game(accepted, out / "Nectar.html")
    assert moon["preview_html"] == sha(out / "Nectar.html")
    check_names(accepted, logs, data)

    # Check the one-command build from a fresh copy with all four cuts together.
    quick = logs / "Quick.html"
    subprocess.run([sys.executable, "-B", ROOT / "build.py", quick], check=True)
    assert sha(quick) == moon["preview_html"]
    if browser:
        subprocess.run(
            [
                browser,
                "-B",
                ROOT / "tests/browser.py",
                logs / "Before.html",
                logs / "night/Preview.html",
                out / "Play",
                "--decomposed",
                logs / "Decomposed.html",
            ],
            check=True,
        )
    write(
        out / "results.json",
        {
            "first": day,
            "return": moon,
            "preserved_positions": len(runs),
            "browser_tested": bool(browser),
        },
    )


def counters(font, digits):
    from fontTools.pens.areaPen import AreaPen
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.ttLib import TTFont

    result = {}
    with TTFont(font) as face:
        glyphs = face.getGlyphSet()
        for c in digits:
            glyph = glyphs[face.getBestCmap()[ord(c)]]
            outlines = RecordingPen()
            glyph.draw(outlines)
            areas, area, exterior = [], AreaPen(glyphs), []
            for action, args in outlines.value:
                getattr(area, action)(*args)
                if not areas:
                    exterior.append([action, args])
                if action == "closePath":
                    areas.append(round(abs(area.value)))
                    area = AreaPen(glyphs)
            result[c] = {
                "advance": glyph.width,
                "counters": areas[1:],
                "exterior": hashlib.sha256(json.dumps(exterior).encode()).hexdigest(),
            }
    return result


def revise(working, logs, digits, label, samples_file):
    logs.mkdir()
    accepted = working / "Leaflet.ttf"
    before = logs / "Before.ttf"
    shutil.copyfile(accepted, before)
    initial = manifest(working)
    patch = logs / "review.patch"
    write(patch, glyphry("propose", working, *drawings(digits)))
    review = glyphry("preview", working, patch, label, logs / "review.svg")
    write(logs / "proof.json", review)
    preview = logs / "candidate"
    candidate = glyphry("preview", working, patch, "--fonts", preview)
    write(logs / "preview.json", candidate)
    protected = 82 - len(digits)
    assert candidate["targets"] == list(digits) and candidate["protected"] == protected
    font = preview / candidate["file"]
    assert candidate["sha256"] == sha(font) == review["sha256"]
    assert sha(preview / candidate["notice"]) == sha(LEAFLET / "RIGHTS.txt")
    before_ink, preview_ink = counters(before, digits), counters(font, digits)
    for c in digits:
        assert before_ink[c]["advance"] == preview_ink[c]["advance"] == 580
        assert before_ink[c]["exterior"] == preview_ink[c]["exterior"]
        old = before_ink[c]["counters"]
        new = preview_ink[c]["counters"]
        assert old and all(x < y for x, y in zip(old, new, strict=True))
    write(logs / "areas.json", {"before": before_ink, "preview": preview_ink})
    game(font, logs / "Preview.html")
    assert initial == manifest(working)
    approval = glyphry("apply", working, patch)
    write(logs / "apply.json", approval)
    assert sha(accepted) == candidate["sha256"] == approval["sha256"]
    after = manifest(working)
    changed = sorted(k for k in set(after) | set(initial) if initial.get(k) != after.get(k))
    assert changed == ["Leaflet.ttf", *(f"art/{ord(c):04X}.svg" for c in digits)]
    for c in digits:
        assert sha(working / f"art/{ord(c):04X}.svg") == sha(CUTS[c])
    expectation = logs / "exact.json"
    write(expectation, {"redrawn": list(digits)})
    delta = glyphry("compare", before, accepted, expectation)
    assert delta["matches"] and delta["unchanged"] == protected
    write(logs / "drawing.json", delta)
    layout = glyphry("compare-text", before, accepted, "--samples", samples_file)
    assert layout["checked"] == len(json.loads(samples_file.read_text()))
    assert not layout["changes"] and layout["matches"]
    write(logs / "layout.json", layout)
    conflict = glyphry("apply", working, patch, reject=True)
    assert "conflict" in conflict["error"].lower() and after == manifest(working)
    write(logs / "stale.json", conflict)
    write(logs / "rebuild.json", glyphry("build", working))
    assert sha(accepted) == sha(font) and after == manifest(working)
    return {
        "initial": sha(before),
        "accepted": sha(accepted),
        "changed_files": changed,
        "protected": protected,
        "preview_html": sha(logs / "Preview.html"),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("new_directory", type=Path)
    p.add_argument(
        "--browser",
        metavar="PYTHON",
        nargs="?",
        const=sys.executable,
        help="Also test with a Python interpreter that has Playwright and Chromium.",
    )
    options = p.parse_args()
    replay(options.new_directory, options.browser)
