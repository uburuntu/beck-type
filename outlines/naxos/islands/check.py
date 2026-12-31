"""Test the standalone islands map offline and capture the map next to it."""

import argparse
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

DRAWINGS = Path(__file__).with_name("drawings")
STOPS = ["Portara", "Above Chora", "The boat houses of Klima", "The windmills of Parikia"]
# Advances in the first four-island font, in route order at 1,000 units per em.
ADVANCES = {
    "NAXOS": 3244, "ΝΑΞΟΣ": 3244,
    "IOS": 1593, "ΙΟΣ": 1631,
    "MILOS": 2988, "ΜΗΛΟΣ": 3546,
    "PAROS": 3207, "ΠΑΡΟΣ": 3367,
}


def check_fit(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    overflow = page.locator("button, h1, .pair, #proof, #drawings").evaluate_all(
        "els => els.filter(e => e.clientWidth && e.scrollWidth > e.clientWidth + 1)"
        ".map(e => e.textContent)"
    )
    assert not overflow, overflow


def check_postcards(page):
    ids = page.locator("[id]").evaluate_all("els => els.map(e => e.id)")
    assert len(ids) == len(set(ids))
    for i, title in enumerate(STOPS):
        page.locator(".spot").nth(i).click()
        assert page.is_visible("dialog") and page.inner_text("#landmark") == title
        assert page.get_attribute("#selected-port", "href") == f"#port{i}"
        assert page.locator("#selected-port").evaluate(
            """e => {
                const box = e.getBBox(), view = e.ownerSVGElement.viewBox.baseVal
                return box.width > 400 && box.x >= view.x && box.y >= view.y &&
                    box.x + box.width <= view.x + view.width &&
                    box.y + box.height <= view.y + view.height
            }"""
        )
        check_fit(page)
        page.click("#next")
        assert page.inner_text("#landmark") == STOPS[(i + 1) % len(STOPS)]
        page.click("#prev")
        assert page.inner_text("#landmark") == title
        page.keyboard.press("Escape")
        assert not page.is_visible("dialog")
    if page.is_visible("#island-list"):
        page.locator("#island-list button").last.click()
        assert page.get_attribute("#selected-port", "href") == "#port3"
        page.click(".close")


def check_labels(page):
    page.click("#proofView")
    page.evaluate("document.fonts.ready")
    labels = page.locator(".pair .live")
    assert labels.all_text_contents() == list(ADVANCES)
    # Ask Chromium which face actually drew the letters, including any fallback glyphs.
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]
    nodes = session.send("DOM.querySelectorAll", {"nodeId": root, "selector": ".pair .live"})
    for node, name in zip(nodes["nodeIds"], ADVANCES, strict=True):
        fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert len(fonts) == 1 and fonts[0]["familyName"] == "Aegean Float", (name, fonts)
        assert fonts[0]["isCustomFont"] and fonts[0]["glyphCount"] == len(name)
    session.detach()
    for size in (16, 20, 32, 48, 64):
        page.locator(".sizes button", has_text=str(size)).click()
        widths = labels.evaluate_all(
            """els => els.map(e => {
                const range = new Range()
                range.selectNodeContents(e)
                return range.getBoundingClientRect().width
            })"""
        )
        for (name, advance), width in zip(ADVANCES.items(), widths, strict=True):
            assert abs(width - advance * size / 1000) < 0.1, (name, size, width)
        check_fit(page)


def check_downloads(page):
    files = {p.name: p.read_bytes() for p in DRAWINGS.glob("*.svg")}
    assert len(files) == 8
    for link in page.locator(".files a").all():
        with page.expect_download() as download:
            link.click()
        saved = download.value
        assert files.pop(saved.suggested_filename) == saved.path().read_bytes()
    assert not files


def check_browser(html):
    source = html.read_text(encoding="utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for width, height in [(1040, 900), (390, 844), (320, 690)]:
            page = browser.new_page(offline=True, viewport={"width": width, "height": height})
            page.set_default_timeout(5000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
            page.set_content(source)
            page.evaluate("document.fonts.ready")
            check_fit(page)
            if width == 1040:
                page.screenshot(path=html.with_suffix(".png"), full_page=True)
            check_postcards(page)
            check_labels(page)
            if width == 1040:
                check_downloads(page)
            page.click("#mapView")
            assert page.is_visible("#atlas") and not errors, errors
            page.close()
            print(f"{width} × {height} · four postcards, eight names at five sizes")
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", type=Path, help="The map.html made by replay.py")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires assertions. Run without -O.")
    check_browser(args.map)
