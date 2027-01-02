"""Try canonical spellings between NFC and NFD without changing earlier typography."""

import json
import math
import sys
from itertools import permutations
from pathlib import Path
from unicodedata import normalize

import uharfbuzz as hb
from PIL import ImageFont
from playwright.sync_api import sync_playwright
from vowels import forms

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "editions/languages"))
from readers import browser_read, pixels, shape
from study import run

ART = """<g data-chars="&#x031B;" data-width="278"><use href="#horn" x="30" y="180"/></g>
<g data-chars="&#x0323;" data-width="200"><use href="#berry" x="100" y="835"/></g>
"""


def variants():
    result = set()
    for letter in forms:
        raw = normalize("NFD", letter)
        if len(raw) == 3:
            for a, b in permutations(raw[1:]):
                for stem in (raw[0] + a, normalize("NFC", raw[0] + a)):
                    text = stem + b
                    if text != raw and normalize("NFC", text) == letter:
                        result.add(text)
    assert len(result) == 116
    return sorted(result)


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")
    return path


def render(root, font, lines):
    """Keep the actual partly composed text as typed and compare each with NFC."""
    samples = save(root / "reading.json", lines)
    page = root / "Reading.html"
    report = run(
        "audition",
        font,
        "--samples",
        samples,
        "--language",
        "vi",
        "--sizes",
        "17,34",
        "--proof",
        page,
    )
    face = hb.Font(hb.Face(font.read_bytes()))
    freetype = ImageFont.truetype(font, 17, layout_engine=ImageFont.Layout.RAQM)
    box = (
        math.ceil(920 * 17 / 1000),
        math.ceil(920 * 17 / 1000) + math.ceil(250 * 17 / 1000),
    )
    expected = []
    for raw, letter in zip(lines[::2], lines[1::2], strict=True):
        run_a = shape(face, raw, "vi")
        assert len(run_a) == 1 and run_a[0][0] and run_a == shape(face, letter, "vi")
        assert pixels(freetype, raw, "vi", box) == pixels(freetype, letter, "vi", box)
        expected.extend([run_a[0][1]] * 2)
    assert report["fonts"][0]["advances"] == expected
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        browser_read(
            browser, page, box, [w * 17 / 1000 for w in expected], "Sorrel", 17, "AΩЖ@"
        )
        browser.close()


def replay(base, root):
    root.mkdir()
    project = root / "source"
    run("unpack", base / "Combined.html", project)
    samples = save(root / "forms.json", list(forms))
    args = ["attach", project, "--samples", samples]
    before = run(*args)
    assert not before["incomplete"]
    mixed = before["mixed"]
    assert mixed["checked"] == 116 and len(mixed["issues"]) == 28
    assert mixed["draw"] == ["U+031B", "U+0323"]
    assert all(case["missing_ink"] for case in mixed["issues"])
    recipe = save(root / "compositions.json", mixed["recipe"])
    words = variants()
    cases = save(root / "variants.json", words)
    old = base / "Returned/Sorrel.ttf"

    def inspect(font, name, *opts):
        return run(
            "inspect",
            font,
            "--samples",
            cases,
            "--language",
            "vi",
            "--proof",
            root / name,
            *opts,
        )

    initial = inspect(old, "Before.html")
    assert {words[i - 1] for i in initial["incomplete"]} == set(
        mixed["recipe"]["compose"]
    )
    source = base / "Revised.svg"
    sheet = root / "Next.svg"
    sheet.write_text(source.read_text().replace("</svg>", ART + "</svg>"))
    art = save(
        root / "art.json", run("propose", project, "--sheet", sheet, "--from", source)
    )
    patch = save(root / "patch.json", run("attach", project, recipe, "--review", art))
    check = run(*args, "--review", patch)
    assert check["mixed"] == {"checked": 116, "draw": [], "issues": []}
    assert run("apply", project, patch)["sha256"] == check["font_sha256"]
    kit = root / "Composed.html"
    run("pack", project, kit)
    dest = root / "Returned"
    assert run("unpack", kit, dest)["sha256"] == check["font_sha256"]
    new = dest / "Sorrel.ttf"
    final = inspect(new, "After.html")
    assert final["complete"] and not final["different_layout"]
    off = inspect(new, "Disabled.html", "--feature", "ccmp=0")
    assert off["complete"] and len(off["different_layout"]) == 24
    plan = save(
        root / "plan.json",
        {"version": 1, "added": ["\u031b", "\u0323"], "preserve_ink_bounds": True},
    )
    result = run("check", old, new, plan, "--samples", HERE / "protected.json")
    assert result["matches"] and result["actual"]["unchanged"] == 360
    assert run(
        "compare-text",
        old,
        new,
        "--samples",
        base / "readings/vi.json",
        "--language",
        "vi",
    )["matches"]
    render(root, new, [s for w in words for s in (w, normalize("NFC", w))])
    print("116 mixed spellings, 28 formerly missing, 24 moved when ccmp disabled")


if __name__ == "__main__":
    replay(Path(sys.argv[1]), Path(sys.argv[2]))
