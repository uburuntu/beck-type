"""Verify the private spelling page in a real browser, including a fallback."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def verify_fonts(cdp, expected):
    doc = cdp.send("DOM.getDocument")["root"]["nodeId"]
    query = {"nodeId": doc, "selector": "#read .sample"}
    nodes = cdp.send("DOM.querySelectorAll", query)["nodeIds"]
    assert len(nodes) == (2 if expected else 1)
    for node in nodes:
        fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert len(fonts) == 1 and fonts[0]["isCustomFont"] == expected, fonts
        if expected:
            assert fonts[0]["familyName"] == "Crema"


def trial(root, run):
    dest = root / "Spelling.html"
    labels = root / "examples.json"
    labels.write_text(
        json.dumps(
            [
                "ἄνθρωπος",
                "ἅγιος",
                "ὧρα",
                "ΐ",
                "ἷνα",
                "ἶρις",
                "ἆρα",
                "ἔργον",
                "ἄνθρωπος ἅγιος ὧρα ἦθος",
                "ΜΟΚ",
                "x̂́",
                "Ệ",
                "@",
                "</script>",
            ],
            ensure_ascii=False,
        )
    )
    args = ("inspect", root / "final/Crema.ttf", "--samples", labels, "--language", "el")
    report = run(*args, "--proof", dest)
    assert report == run(*args)
    assert report["review_marks"] == [1, 2, 4, 8, 9]
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
        page.goto(dest.resolve().as_uri())
        page.evaluate("document.fonts.ready")
        cdp = page.context.new_cdp_session(page)
        cdp.send("DOM.enable")
        cdp.send("CSS.enable")
        for width in (1260, 360):
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth") == width
            assert page.locator("#word").inner_text() == "ἄνθρωπος"
            assert "U+0313" in page.locator("#codes").inner_text()
            assert page.locator("#art path").count() == 10
            assert page.locator("#metrics .warn").count() == 2
            verify_fonts(cdp, True)
            page.screenshot(path=root / f"Spelling-{width}.png", full_page=True)
        page.select_option("#filter", "review")
        assert page.locator("#list button").count() == 5
        page.click("#forms button:last-child")
        assert "bytes 0–6" in page.locator("#codes").inner_text()
        page.click("#focus button:first-child")
        assert page.locator("#metrics b").count() == 0
        page.keyboard.press("ArrowRight")
        assert page.locator("#counter").inner_text() == "#002"
        page.select_option("#filter", "all")
        page.fill("#query", "#12")
        page.click("#focus button:last-child")
        assert "single glyph" in page.locator("#note").inner_text()
        page.fill("#query", "@")
        verify_fonts(cdp, False)
        assert "Missing ink" in page.locator("#status").inner_text()
        page.fill("#query", "</script>")
        assert page.locator("#word").inner_text() == "</script>"
        page.fill("#query", "no such label")
        assert page.is_visible("#empty")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent))
    from replay import run

    trial(Path(sys.argv[1]), run)
