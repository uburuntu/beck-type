"""Follow one narrow gap through a small revision of just the Bold master."""

import json
import shutil
import sys
from itertools import product
from pathlib import Path

from check import DIGITS, WORDS, opened, shape
from draw import HERE, run
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

SAMPLES = ["TO", "AA", "ST", "OT", "AT", "YO", "DO", "TT"]


def study(directory, samples, expected, tightest):
    font = directory / "Cuts/Variable.ttf"
    cases = [("Scan", "--all-pairs"), ("Focus", "--samples", samples)]
    for name, *args in cases:
        report = run(
            "clearance",
            font,
            *args,
            "--min-gap",
            "36",
            "--proof",
            directory / f"{name}.html",
        )
        (directory / f"{name}.json").write_text(json.dumps(report))
        assert len(report["concerns"]) == report["interior_only"]
        if name == "Scan":
            assert report["checked"] == 1600
            assert report["locations"] == [400, 475, 500, 550, 600, 625, 700]
            # Three more units look sufficient in the seven-cut proof.
            assert report["interior_only"] == (6 if expected == 104 else 5)
            assert ("TO" in {p["pair"] for p in report["concerns"]}) == (
                expected == 104
            )
    assert report["locations"] == list(range(400, 701))
    pairs = {p["pair"]: p for p in report["concerns"] + report["controls"]}
    assert set(pairs) == set(SAMPLES)
    moving = pairs.pop("TO")
    assert moving["tightest"] == tightest
    narrow = [r["coordinate"] for r in moving["readings"] if "concern" in r]
    assert len(narrow) == expected
    if expected == 2:
        assert narrow == [609, 622], narrow
    hb = opened(font, 400)
    for r in moving["readings"]:
        hb.set_variations({"wght": r["coordinate"]})
        first, second = shape(hb, "TO")
        assert r["origin_delta"] == first[1] + second[2] - first[2]
    print(
        directory.name,
        "TO",
        len(narrow),
        "below 36 at integer settings. Minimum",
        min(r["gap"] for r in moving["readings"]),
        "at",
        tightest,
    )
    return pairs


def protect(original, revision):
    with TTFont(original / "Variable.ttf") as face:
        letters = [chr(c) for c in face.getBestCmap() if chr(c) not in " ́"]
    assert len(letters) == 40
    for source in original.glob("*.ttf"):
        target = revision / source.name
        with TTFont(source) as a, TTFont(target) as b:
            assert set(a.reader.keys()) == set(b.reader.keys())
            for table in set(a.reader.keys()) - {"GDEF", "GPOS", "head"}:
                assert a.reader[table] == b.reader[table], table
        if source.name == "Regular.ttf":
            assert source.read_bytes() == target.read_bytes()
        for w in (
            [400, 475, 500, 550, 600, 625, 700]
            if source.name == "Variable.ttf"
            else [400]
        ):
            before, after = opened(source, w), opened(target, w)
            changed = {
                a + b
                for a, b in product(letters, repeat=2)
                if shape(before, a + b) != shape(after, a + b)
            }
            assert changed <= {"TO"}, changed
            for word in [*WORDS, DIGITS]:
                if "TO" not in word:
                    assert shape(before, word, tnum=True) == shape(
                        after, word, tnum=True
                    )


def visit(directory):
    with sync_playwright() as api:
        browser = api.chromium.launch()
        for width in (360, 1260):
            page = browser.new_page(viewport={"width": width, "height": 925})
            errors = []
            page.on("pageerror", lambda err, log=errors: log.append(str(err)))
            for name, at in [("Original", 610), ("PlusThree", 622), ("PlusFour", 599)]:
                page.goto((directory / name / "Focus.html").resolve().as_uri())
                page.locator("#query").fill("TO")
                assert page.locator("#pair").inner_text() == "TO"
                assert page.locator("#where").inner_text() == f"wght {at}"
                assert page.locator("#detail path").count() == 2
                assert page.evaluate("document.documentElement.scrollWidth") <= width
                assert ("Clear at every" in page.locator("#advice").inner_text()) == (
                    name == "PlusFour"
                )
                if width == 1260 or name == "Original":
                    page.screenshot(
                        path=directory / name / f"Gap-{width}.png", full_page=True
                    )
                page.locator("#location").press("Home")
                assert page.locator("#where").inner_text() == "wght 400"
                page.locator("#query").fill("")
                page.locator("#next").click()
                assert page.locator("#position").inner_text() == "2 of 8"
            assert not errors, errors
            page.close()
        browser.close()


def trial(source, dest):
    dest.mkdir()
    samples = dest / "Pairs.json"
    samples.write_text(json.dumps(SAMPLES))
    original = dest / "Original"
    original.mkdir()
    shutil.copytree(source / "Cuts", original / "Cuts")
    controls = study(original, samples, 104, 610)
    for name, delta, expected, tightest in [
        ("PlusThree", 3, 2, 622),
        ("PlusFour", 4, 0, 599),
    ]:
        project = dest / name
        project.mkdir()
        for style in ["Regular", "Bold"]:
            shutil.copytree(source / style, project / style)
        edit = project / "Pair.json"
        edit.write_text(json.dumps({"TO": -24 + delta}))
        patch = project / "Proposal.json"
        patch.write_text(json.dumps(run("propose", project / "Bold", "--kern", edit)))
        run("apply", project / "Bold", patch)
        run(
            "weights",
            project / "Regular",
            project / "Bold",
            project / "Cuts",
            "--samples",
            HERE / "poster.json",
            "--tnum",
        )
        assert study(project, samples, expected, tightest) == controls
        protect(original / "Cuts", project / "Cuts")
    visit(dest)


if __name__ == "__main__":
    trial(Path(sys.argv[1]), Path(sys.argv[2]))
