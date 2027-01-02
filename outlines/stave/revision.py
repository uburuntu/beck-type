"""Keep the opened R and adjust TO from a private Stave family handoff."""

import argparse
import json
from pathlib import Path
import plistlib
import shutil

from check import DIGITS, WORDS, compare, ink, opened, shape, verify
from clearance import protect
from corner import WEIGHTS, rebuild_ufo
from draw import run
from leg import MODERATE_OPENING, revise


def pack(project, kit):
    return run("pack", project / "Regular", "--weights", project / "Bold", "--tnum", kit)


def adjust_spacing(project, directory):
    adjustment = directory / "adjustment.json"
    adjustment.write_text(json.dumps({"TO": -20}))
    patch = directory / "spacing.json"
    patch.write_text(json.dumps(run("kern", project / "Bold", adjustment)))
    report = run("apply", project / "Bold", patch)
    assert report["targets"] == [] and report["pairs"] == {"TO": {"before": -24, "after": -20}}


def verify_kerning(before, after, directory):
    samples = directory / "pairs.json"
    samples.write_text(json.dumps(["TO"]))
    before_test, after_test = [
        run("clearance", project / "Cuts/Variable.ttf", "--samples", samples, "--min-gap", "36")
        for project in (before, after)
    ]
    assert before_test["locations"] == after_test["locations"] == list(range(400, 701))
    assert [p["pair"] for p in before_test["concerns"]] == ["TO"]
    assert not after_test["concerns"]
    reading, = after_test["controls"]
    assert reading["pair"] == "TO"
    low = min(reading["readings"], key=lambda row: row["gap"])
    assert low["gap"] >= 36, low
    return low


def conventional(before, after, directory, python):
    sources = directory / "Independent"
    shutil.copytree(before / "Cuts/Sources", sources)
    kerning = sources / "Bold.ufo/kerning.plist"
    pairs = plistlib.loads(kerning.read_bytes())
    assert pairs["u00054"]["u0004F"] == -24
    pairs["u00054"]["u0004F"] = -20
    kerning.write_bytes(plistlib.dumps(pairs))
    rebuilt = directory / "Independent.ttf"
    rebuild_ufo(python, sources, rebuilt)
    native = after / "Cuts/Variable.ttf"
    words = [*WORDS, *json.loads((after / "Bold/outline.json").read_text())["kern"], DIGITS]
    for weight in WEIGHTS:
        a, b = [opened(font, weight) for font in (native, rebuilt)]
        glyphs = a.face.unicodes
        assert glyphs == b.face.unicodes
        for codepoint in glyphs:
            left, right = (font.get_nominal_glyph(codepoint) for font in (a, b))
            assert a.get_glyph_h_advance(left) == b.get_glyph_h_advance(right)
            compare(ink(a, left), ink(b, right))
        for word in words:
            rows = [shape(font, word, tnum=word == DIGITS) for font in (a, b)]
            assert [row[1:] for row in rows[0]] == [row[1:] for row in rows[1]], (weight, word, rows)


def trial(base, directory, python, kit=None):
    directory.mkdir()
    if kit is None:
        moderate = directory / "Moderate"
        revise(base, moderate, MODERATE_OPENING)
        kit = directory / "Moderate.html"
        pack(moderate, kit)
    before, work = directory / "Before", directory / "Work"
    expected = run("unpack", kit, before)["sha256"]
    assert run("unpack", kit, work)["sha256"] == expected

    adjust_spacing(work, directory)

    next_kit = directory / "Stave-Review.html"
    after = directory / "Revision"
    packed = pack(work, next_kit)
    assert run("unpack", next_kit, after)["sha256"] == packed["sha256"]
    for style in ("Regular", "Bold"):
        old, new = before / style, after / style
        assert {p.name: p.read_bytes() for p in (old / "art").glob("*.svg")} == {
            p.name: p.read_bytes() for p in (new / "art").glob("*.svg")
        }
    assert packed["sha256"]["Regular.ttf"] == expected["Regular.ttf"]
    protect(before / "Cuts", after / "Cuts")
    assert run("masters", after / "Regular", after / "Bold")["matches"]
    verify(after)
    tightest = verify_kerning(before, after, directory)
    conventional(before, after, directory, python)
    print("TO tightest gap:", tightest["gap"], "at", tightest["coordinate"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="baseline Stave exports from draw.py")
    parser.add_argument("directory", type=Path, help="new directory for the private revision")
    parser.add_argument("fontmake_python", type=Path)
    parser.add_argument("--kit", type=Path, help="use the existing moderate R handoff")
    args = parser.parse_args()
    trial(args.base.resolve(), args.directory.resolve(), args.fontmake_python.absolute(), args.kit)
