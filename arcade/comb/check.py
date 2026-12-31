"""Check the desktop Comb Club sign and both wing samples offline in Chromium."""

import argparse
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
TITLE = "РОЙ / SWARM"
BEE = "\ue071"


def check(browser, html, screenshot):
    tab = browser.new_page(viewport={"width": 1280, "height": 930}, offline=True)
    errors = []
    tab.on("pageerror", lambda error: errors.append(str(error)))
    tab.on("request", lambda request: errors.append(request.url))
    tab.set_content(html)
    tab.evaluate("document.fonts.ready")
    assert tab.locator("meta[name=rights]").get_attribute("content") == (
        HERE / "fonts/RIGHTS.txt"
    ).read_text(encoding="utf8")
    assert tab.evaluate("document.documentElement.scrollHeight <= innerHeight")
    assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert tab.locator(".row .face").count() == 12

    session = tab.context.new_cdp_session(tab)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]

    def label(selector, style, size, text, family="Comb Club"):
        element = tab.locator(selector)
        assert element.text_content() == text
        assert element.evaluate("e => getComputedStyle(e).fontSize") == f"{size}px"
        assert element.evaluate("e => getComputedStyle(e).fontFamily.replaceAll('\"', '')") == family
        node = session.send("DOM.querySelector", {"nodeId": root, "selector": selector})["nodeId"]
        fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        actual = [(f["postScriptName"], f["isCustomFont"], f["glyphCount"]) for f in fonts]
        assert actual == [(f"CombClub-{style}", True, len(text))], (selector, actual)

    label("#hero", "Italic", 128, TITLE)
    label("#coin", "Italic", 128, BEE)
    for style in ("Regular", "Bold", "Italic"):
        cut = style.lower()
        label(f".proof .{cut}:nth-child(2)", style, 48, TITLE + " " + BEE)
        label(f".proof .{cut}:last-child", style, 16, TITLE + " " + BEE)
        label(f".wings .{cut}:first-child", style, 80, BEE, "First")
        label(f".wings .{cut}:last-child", style, 80, BEE)
    if screenshot:
        with screenshot.open("xb") as out:
            out.write(tab.screenshot())
    assert not errors, errors
    tab.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    parser.add_argument("--screenshot", type=Path, help="new desktop PNG")
    args = parser.parse_args()
    page = args.html.read_text(encoding="utf8")
    assert page.count("data:font/ttf;base64,") == 6
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        check(browser, page, args.screenshot)
        print(f"Chromium {browser.version} confirmed all 14 samples offline.")
        browser.close()
