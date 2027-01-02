"""A mark-to-base and mark-to-mark trial without precomposed shortcuts."""

import json
import math
import shutil
import unicodedata
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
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
    extend_positions(root, run)


def extend_positions(root, run):
    src = root / "returned"
    dest = root / "accented"
    shutil.copytree(src, dest)
    positions = json.loads((dest / "outline.json").read_bytes())["attachments"]
    rejected = root / "mapped.json"
    rejected.write_text(
        json.dumps({"extend": [{"on": "aeiou", "marks": "̣", "gap": 60}]})
    )
    error = run("attach", dest, rejected, status=1)["error"]
    assert "U+1EA1" in error and "U+1EE5" in error
    proposal = run("attach", dest, HERE / "more.json")
    extra = root / "more.patch"
    extra.write_text(json.dumps(proposal))
    lines = HERE / "accents.json"
    check = run(
        "sketch",
        dest,
        "--review",
        extra,
        "--samples",
        lines,
        "--proof",
        root / "accents.png",
        "--sizes",
        "20,48",
    )
    assert check["samples"]["supported"] == 5
    assert run("apply", dest, extra)["sha256"] == check["sha256"]
    rules = json.loads((dest / "outline.json").read_bytes())["attachments"]
    assert len(rules) == 30 and rules[:6] == positions
    assert "already has" in run("attach", dest, HERE / "more.json", status=1)["error"]
    original = src / "Crema.ttf"
    after = dest / "Crema.ttf"
    assert run("compare", original, after)["unchanged"] == 284
    assert not run("compare-text", original, after, "--samples", HERE / "stacks.json")[
        "changes"
    ]
    hb_font = hb.Font(hb.Face(after.read_bytes()))
    with TTFont(after) as font:
        cmap = font.getBestCmap()
        glyphs = font.getGlyphSet()

        def ink(letter):
            pen = BoundsPen(glyphs)
            glyphs[cmap[ord(letter)]].draw(pen)
            return pen.bounds

        for rule in rules[6:]:
            host, mark = rule["on"], rule["mark"]
            text = host + mark
            seq = shape(hb_font, text, "ru" if mark == "́" else "en")
            assert len(seq) == 2
            _, advance, dx, dy = seq[1]
            l, b, r, t = ink(host)
            ml, mb, mr, mt = ink(mark)
            shift = seq[0][1] + dx
            assert advance == 0 and abs((l + r) - (ml + mr + 2 * shift)) <= 1.001
            if mark == "́":
                assert math.floor(mb) + dy - math.ceil(t) == 55
            else:
                assert math.floor(b) - math.ceil(mt) - dy == 60
    check_spellings(root, run)


def check_spellings(root, run):

    words = ["Капу́ста", "Kṛṣṇa", "x̂́", "ко́т"]
    extra = unicodedata.normalize("NFD", words[1])
    labels = root / "marked.json"
    labels.write_text(json.dumps([*words, extra, "ẓ"]))
    sheet = root / "marks.html"
    pack = root / "accented.html"
    report = run(
        "sheet",
        root / "returned",
        root / "more.patch",
        "--samples",
        labels,
        "--proof",
        sheet,
    )
    assert report["previous_samples"]["incomplete"] == [1, 2, 5, 6]
    assert report["samples"]["incomplete"] == [6]
    lines = report["samples"]["lines"]
    assert lines[1]["shaped"] and not lines[1]["direct"] and lines[4]["direct"]
    assert lines[5]["gaps"] == [{"bytes": [0, 3], "unverified_marks": ["U+0323"]}]
    run("pack", root / "accented", pack)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for file in [sheet, pack]:
            page = browser.new_page(offline=True)
            page.goto(file.resolve().as_uri())
            page.wait_for_function(
                'document.querySelector("#sample").textContent.length > 0'
            )
            cdp = page.context.new_cdp_session(page)
            cdp.send("DOM.enable")
            cdp.send("CSS.enable")
            node = cdp.send(
                "DOM.querySelector",
                {
                    "nodeId": cdp.send("DOM.getDocument")["root"]["nodeId"],
                    "selector": "#sample",
                },
            )["nodeId"]
            images = []
            for word in [*words, extra]:
                page.fill("#title", word)
                assert page.text_content("#sample") == word and not page.is_visible(
                    "#warning"
                )
                fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})[
                    "fonts"
                ]
                assert (
                    len(fonts) == 1
                    and fonts[0]["isCustomFont"]
                    and fonts[0]["familyName"] == "Crema"
                )
                if word in [words[1], extra]:
                    images.append(page.locator("#sample").screenshot())
            assert images[0] == images[1]
            if file == sheet:
                page.click("#before")
                assert page.is_visible("#warning")
                page.click("#after")
                assert not page.is_visible("#warning")
            page.fill("#title", "ẓ")
            assert "U+0323" in page.text_content("#warning")
            page.close()
        browser.close()
