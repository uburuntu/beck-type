"""Check the Pennant Bay poster in offline Chromium on desktop and phone."""

import argparse
import shutil
from itertools import combinations
from pathlib import Path

from playwright.sync_api import sync_playwright

STYLES = {"r": "Regular", "b": "Bold", "i": "Italic", "bi": "BoldItalic"}

# SVG line boxes overlap where the title is tightly stacked. Measure ink at
# the actual screen size, including the italic overhang beyond the advance.
INK = """nodes => {
    const pen = document.createElement("canvas").getContext("2d")
    return nodes.map(node => {
        const css = getComputedStyle(node)
        const scale = node.getScreenCTM()
        const {x, y} = node.getStartPositionOfChar(0).matrixTransform(scale)
        const size = parseFloat(css.fontSize) * scale.d
        pen.font = css.fontStyle + " " + css.fontWeight + " " + size + "px " + css.fontFamily
        pen.letterSpacing = parseFloat(css.letterSpacing) * scale.a + "px"
        const m = pen.measureText(node.textContent)
        return [node.textContent, node.getAttribute("class"),
                x - m.actualBoundingBoxLeft, y - m.actualBoundingBoxAscent,
                x + m.actualBoundingBoxRight, y + m.actualBoundingBoxDescent]
    })
}"""


def check(browser, page, layout, width, height, save):
    tab = browser.new_page(
        viewport={"width": width, "height": height}, offline=True, is_mobile=layout == "phone"
    )
    errors = []
    tab.on("pageerror", lambda error: errors.append(str(error)))
    requests = []
    tab.on("request", lambda request: requests.append(request.url))
    # Give relative URLs an origin so even a missing local asset triggers a request.
    url = "https://poster.test/"
    tab.route(url, lambda route: route.fulfill(body=page, content_type="text/html"))
    tab.goto(url)
    tab.evaluate("document.fonts.ready")
    assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert tab.evaluate("document.documentElement.scrollHeight <= innerHeight")
    assert tab.locator("meta[name=rights]").get_attribute("content").strip()
    assert tab.locator("svg:visible text").count() == 19

    session = tab.context.new_cdp_session(tab)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]
    selector = f"svg.{layout} text"
    nodes = session.send("DOM.querySelectorAll", {"nodeId": root, "selector": selector})
    labels = tab.locator(selector).evaluate_all(INK)
    assert {label[1] for label in labels} == STYLES.keys()
    for node, (text, cut, x, y, right, bottom) in zip(nodes["nodeIds"], labels, strict=True):
        fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        actual = [(f["postScriptName"], f["isCustomFont"], f["glyphCount"]) for f in fonts]
        assert actual == [(f"PennantBay-{STYLES[cut]}", True, len(text))], (text, actual)
        assert 0 <= x < right <= width and 0 <= y < bottom <= height, text

    for (a, _, x, y, r, b), (other, _, x2, y2, r2, b2) in combinations(labels, 2):
        if a == other and a in ("KITE", "CUP"):  # Intentional offset shadows.
            continue
        assert r <= x2 or r2 <= x or b <= y2 or b2 <= y, (a, other)

    if save:
        tab.screenshot(path=save / ("phone.png" if layout == "phone" else "poster.png"))
    assert requests == [url], requests
    assert not errors, errors
    tab.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    parser.add_argument("--screenshots", type=Path, help="new directory for both views")
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir()
    page = args.html.read_text(encoding="utf8")
    assert page.count("data:font/ttf;base64,") == 4
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        check(browser, page, "desktop", 1440, 864, args.screenshots)
        check(browser, page, "phone", 390, 844, args.screenshots)
        print(f"Chromium {browser.version} checked all 19 text layers in both layouts offline.")
        browser.close()
