"""Three sleep signs. Keep the expression at display size and open it for text."""

import json
import re
import shutil
import sys
from pathlib import Path

from detail import compare
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright
from replay import call

SIGNS = ["MOTH HOTEL", "ТИХИЙ ЧАС", "ROOM 08:45"]
CHEEKS = '<path d="M-106 -10 Q-106 -54 -63 -54 H63 Q106 -54 106 -10 V6 Q106 54 63 54 H-63 Q-106 54 -106 6Z"/>'


def eyelids(w, h, r, dy=0):
    # Explicit quadratics keep corresponding points on both eyes. Expanding
    # a round stroke generated a different number of curves at each width.
    d = ""
    for x in [-49, 49]:
        d += (
            f"M{x - w} -3 Q{x - w} {-h - 3} {x - w + r} {-h - 3} "
            f"Q{x} {-h + 6} {x + w - r} {-h - 3} Q{x + w} {-h - 3} {x + w} -3 "
            f"Q{x + w} {h - 3} {x + w - r} {h - 3} Q{x} {h + 6} {x - w + r} {h - 3} "
            f"Q{x - w} {h - 3} {x - w} -3Z "
        )
    return f'<path fill="white" transform="translate(0 {dy})" d="{d}"/>'


def master(src, root, name, dimensions):
    work = root / name
    shutil.copytree(src, work)
    old = work / "art/sheet.svg"
    svg, n = re.subn(
        '<path fill="none" stroke="white"[^>]+>',
        CHEEKS + eyelids(*dimensions),
        old.read_text(),
    )
    assert n == 1
    svg = svg.replace('x="310" y="65"', 'x="310" y="55"').replace(
        'x="345" y="62"', 'x="345" y="55"'
    )
    source = root / f"{name}.svg"
    source.write_text(svg)
    patch = root / f"{name}.json"
    patch.write_text(
        json.dumps(call("propose", work, "--sheet", source, "--from", old))
    )
    call("apply", work, patch)
    # Even when both eye counters are open, the M can swallow both ears.
    report = call(
        "sketch",
        work,
        "--guard-outlines",
        "--proof",
        root / f"{name}-joins.png",
        status=1,
    )
    review = report["outline_review"]
    assert report["complete"] and review["blocked"] and not review["truncated"]
    assert any(
        f["kind"] == "hidden_layer"
        and f["group"] == "MМ"
        and f["measurement"]["part"] == "nap"
        and f["measurement"]["exposed_fraction"] < 0.05
        for f in review["findings"]
    )
    return call(
        "detail",
        work,
        "--letters",
        "AHMOT",
        "--sizes",
        "16,24,32,48",
        "--proof",
        root / f"{name}.png",
    )


def browser(cuts, report):
    with sync_playwright() as p:
        chrome = p.chromium.launch()
        page = chrome.new_page(viewport={"width": 1240, "height": 1420})
        page.goto((cuts / "sizes.html").as_uri())
        page.evaluate("document.fonts.ready")
        page.screenshot(path=cuts.parent / "proof.png")
        assert page.locator("#stack section").count() == 4
        page.check("#zoom")
        focus = page.locator("#focus")
        frames = set()
        widths = []
        for n in report["checked_sizes"]:
            page.locator("#size").fill(str(n))
            assert page.locator("#value").inner_text() == str(n)
            frames.add(focus.screenshot())
            widths.append(
                focus.locator("div").evaluate_all("""els=>els.map(e=>{
                let r=document.createRange();r.selectNodeContents(e);return r.getBoundingClientRect().width
            })""")
            )
        assert len(frames) == 7 and widths.count(widths[0]) == 7, (len(frames), widths)
        page.check("#auto")
        assert not page.is_checked("#zoom")
        page.uncheck("#auto")
        page.locator("#size").fill("12")
        assert (
            focus.locator("div").first.evaluate("e=>getComputedStyle(e).fontSize")
            == "16px"
        )
        page.check("#auto")
        assert (
            focus.locator("div").first.evaluate(
                "e=>getComputedStyle(e).fontOpticalSizing"
            )
            == "auto"
        )
        page.uncheck("#auto")
        rows = page.locator("#stack section div")
        session = page.context.new_cdp_session(page)
        session.send("DOM.enable")
        session.send("CSS.enable")
        doc = session.send("DOM.getDocument")["root"]["nodeId"]
        nodes = session.send(
            "DOM.querySelectorAll", {"nodeId": doc, "selector": "#stack section div"}
        )["nodeIds"]
        assert len(nodes) == 12
        for static in [True, False]:
            page.locator("#static").set_checked(static)
            page.evaluate("document.fonts.ready")
            for i, node in enumerate(nodes):
                px, css = rows.nth(i).evaluate(
                    "e=>[parseFloat(getComputedStyle(e).fontSize),getComputedStyle(e).fontFamily]"
                )
                n = report["static"][i // len(SIGNS)][0]
                assert px == n * 4 / 3 and css == (
                    f"Static{n}" if static else "Study"
                ), (px, css)
                fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})[
                    "fonts"
                ]
                assert (
                    len(fonts) == 1
                    and fonts[0]["isCustomFont"]
                    and "Drowse" in fonts[0]["familyName"]
                ), fonts
        chrome.close()


def drawings(path):
    # FontTools static instances can set OVERLAP_SIMPLE on the first
    # point. Compare the actual commands independently of storage flags.
    with TTFont(path) as font:
        rows = {}
        glyf = font["glyf"]
        for c, name in font.getBestCmap().items():
            pen = RecordingPen()
            glyf[name].draw(pen, glyf)
            rows[chr(c)] = (font["hmtx"][name][0], pen.value)
        return rows


def run(src, root):
    root.mkdir()
    samples = root / "signs.json"
    samples.write_text(json.dumps(SIGNS))
    text = master(src, root, "Text", (42, 38, 18))
    display = master(src, root, "Display", (31, 11, 10, -1))
    cuts = root / "Cuts"
    report = call("sizes", root / "Text", root / "Display", cuts, "--samples", samples)
    assert report["axis"] == "opsz" and report["pairs"] == 28
    original = drawings(src / "Drowse.ttf")
    for _, name in report["static"]:
        after = drawings(cuts / f"{name}.ttf")
        assert original.keys() == after.keys()
        assert {c for c in original if original[c] != after[c]} == set("AHMOTАНМОТ")
        assert all(after[c][0] == original[c][0] for c in original)
    with TTFont(cuts / "Variable.ttf") as font:
        assert [a.axisTag for a in font["fvar"].axes] == ["opsz"]
        assert [i.coordinates["opsz"] for i in font["fvar"].instances] == [
            12,
            24,
            48,
            72,
        ]
    counts = {
        name: compare(cuts / f"{name}.ttf", drawing)
        for name, drawing in [("Text", text), ("Display", display)]
    }
    print(counts, flush=True)
    for engine in ["glyphry", "freetype"]:
        assert counts["Text"][16][engine] == 0
        assert counts["Display"][16][engine] == 40
        assert counts["Display"][48][engine] == 0
        assert counts["Display"][32][engine] == 0
    for name, drawing, coordinate in [("Text", text, 12), ("Display", display, 72)]:
        standalone = root / name / "Drowse.ttf"
        assert compare(standalone, drawing) == counts[name]
        axis = compare(
            standalone,
            drawing,
            variable=cuts / "Variable.ttf",
            coordinate=coordinate,
        )
        assert axis == counts[name], (name, axis, counts[name])
    (root / "counts.json").write_text(json.dumps(counts, indent=2))
    browser(cuts, report)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]).resolve())
