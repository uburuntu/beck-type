"""A mark-to-base and mark-to-mark trial without precomposed shortcuts."""

import json
import shutil
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

from readers import shape

HERE = Path(__file__).resolve().parent
# Mark panels have a drawing canvas. The attachment proposal makes their
# exported advance zero. The positive canvas width stays editable.
INK = """<g data-chars="̂" data-width="300" transform="translate(4950 27355)"><path d="M53 420L150 340L247 420" stroke="black" stroke-width="62" stroke-linecap="round" stroke-linejoin="round" fill="none"/></g>
<g data-chars="́" data-width="240" transform="translate(5940 27355)"><path d="M85 420L155 344" stroke="black" stroke-width="64" stroke-linecap="round" fill="none"/></g>
<g data-chars="̣" data-width="200" transform="translate(6930 27355)"><circle cx="100" cy="420" r="48"/></g>"""


def test(root, run):
    src = root / "attached"
    shutil.copytree(root / "final", src)
    before = root / "expanded.svg"
    master = root / "with-marks.svg"
    master.write_text(before.read_text().replace("</svg>", INK + "</svg>"))
    drawings = root / "marks.patch"
    drawings.write_text(
        json.dumps(run("propose", src, "--sheet", master, "--from", before))
    )
    edit = root / "placement.patch"
    edit.write_text(
        json.dumps(run("attach", src, HERE / "positions.json", "--review", drawings))
    )
    proof = run(
        "sketch",
        src,
        "--review",
        edit,
        "--samples",
        HERE / "stacks.json",
        "--sizes",
        "22,64,118",
        "--proof",
        root / "stacks.png",
    )
    assert proof["samples"]["supported"] == 2
    assert run("apply", src, edit)["sha256"] == proof["sha256"]
    output = src / "Crema.ttf"
    diff = run("compare", root / "final/Crema.ttf", output)
    assert diff["unchanged"] == 281 and set(diff["changes"]["added"]) == set(
        "\u0302\u0301\u0323"
    )
    hb_font = hb.Font(hb.Face(output.read_bytes()))
    with TTFont(output) as face:
        for c in "\u0302\u0301\u0323":
            assert face["hmtx"][face.getBestCmap()[ord(c)]][0] == 0
    for word, language in [
        ("x̂́", "en"),
        ("q̂́", "en"),
        ("x̣", "en"),
        ("ки́т", "ru"),
        ("ко́т", "ru"),
    ]:
        sequences = []
        for feature in [None, "mark", "mkmk"]:
            flags = ["--feature", f"{feature}=0"] if feature else []
            line = run("inspect", output, word, "--language", language, *flags)
            assert {"mark", "mkmk"} <= set(line["available_features"])
            seq = [
                (g["id"], g["advance"], g["x_offset"], g["y_offset"])
                for g in line["glyphs"]
            ]
            assert seq == shape(
                hb_font, word, language, {feature: 0} if feature else {}
            )
            assert len(seq) == len(word)
            sequences.append(seq)
        normal, off_base, off_stack = sequences
        assert normal != off_base
        assert (normal != off_stack) == word.startswith(("x̂", "q̂"))
        assert len({sum(g[1] for g in variant) for variant in sequences}) == 1
    # Browser key and controls must show the two real dependencies.
    html = root / "stack.html"
    run(
        "audition",
        output,
        "--samples",
        HERE / "stacks.json",
        "--proof",
        html,
        "--sizes",
        "96",
    )
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.goto(html.resolve().as_uri())
        line = page.locator(".specimen").first
        line.wait_for()
        pictures = []
        for features in ["normal", '"mark" 0', '"mkmk" 0']:
            line.evaluate("(el,v)=>el.style.fontFeatureSettings=v", features)
            pictures.append(line.screenshot())
        assert len(set(pictures)) == 3
        browser.close()
    run("pack", src, "--source", root / "attached.json")
    copy = root / "returned"
    run("unpack", root / "attached.json", copy)
    run("build", copy)
    assert (copy / output.name).read_bytes() == output.read_bytes()
