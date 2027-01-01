#!/usr/bin/env python3
"""Exercise generated Glyphry handoffs in offline Chromium.

    python3 outlines/check_handoff.py [--screenshots DIR] Handoff.html [Other.html ...]

Requires Playwright and a local Chromium. Screenshots include private designs.
The optional JSON download is compared as bytes, without unpacking the project.
"""

import argparse
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright


def point(c):
    return f"U+{ord(c):04X}"


def check(browser, path, screenshots):
    page = browser.new_page(offline=True, has_touch=True)
    page.set_default_timeout(10000)
    errors = []
    page.on("request", lambda request: errors.append(request.url))
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.set_content(path.read_text(encoding="utf-8"))
    page.wait_for_selector("#board:visible, #error:visible")
    assert not errors, errors
    assert page.is_visible("#board"), page.text_content("#error")
    data = page.eval_on_selector("#data", "node => JSON.parse(node.textContent)")
    groups = data["groups"]
    origins = Counter(g["origin"] for g in groups)
    assert not page.locator("iframe, link, img, script[src]").count()
    assert page.text_content("#family") == data["family"]
    assert page.text_content("#notice") == data["notice"]
    assert page.text_content("#sha") == data["sha256"]
    assert page.text_content("#source") == data["source_sha256"]
    assert page.text_content("#unpack") == "glyphry unpack Handoff.html NewProject"
    assert page.is_visible("#decisions") == ("lint" in data)
    if "lint" in data:
        page.click("#policy-title")
        assert page.locator("#exceptions li").count() == data["lint"]["exceptions"]
        assert "lint.received.json" in page.inner_text("#decisions")
        assert not page.locator("#exceptions script, #exceptions img").count()
    assert page.is_visible("#filter") == (len(origins) > 1)
    assert page.locator(".tile").count() == len(groups)
    assert page.locator(".tile.hand").count() == origins["independent"]
    assert f"{data['pair_count']} kerning pair" in page.text_content("#summary")
    if origins["independent"]:
        assert "hand edit" in page.inner_text("#keep")
        assert "Differs from sheet" in page.inner_text("#parts")

    # Chromium reports the face that actually drew each run, including fallbacks.
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument")["root"]["nodeId"]
    node = cdp.send("DOM.querySelector", {"nodeId": root, "selector": "#sample"})["nodeId"]

    def supported(text):
        assert page.text_content("#sample") == text
        assert not page.is_visible("#warning"), text
        fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert fonts and all(f["isCustomFont"] for f in fonts), (text, fonts)

    def layout(width):
        page.set_viewport_size({"width": width, "height": 900})
        page.evaluate("() => new Promise(resolve => requestAnimationFrame(resolve))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert page.evaluate("""() => Array.from(document.querySelectorAll(
            'button, input, select, #detail, #sample, #rights'
        )).filter(el => el.offsetWidth).every(el => {
            const b = el.getBoundingClientRect();
            return b.left >= -1 && b.right <= innerWidth + 1;
        })"""), width

    initial = page.input_value("#title")
    supported(initial)
    for width in (1440, 1024, 821, 390, 320):
        layout(width)
        if screenshots and width in (1440, 390, 320):
            page.screenshot(path=screenshots / f"{path.stem}-{width}.png", full_page=True)

    def download(selector, content):
        with page.expect_download() as event:
            page.tap(selector)
        item = event.value
        assert item.path().read_bytes() == content, item.suggested_filename
        return item.suggested_filename

    font = b64decode(data["font"], validate=True)
    assert sha256(font).hexdigest() == data["sha256"]
    assert download("#json", data["archive"].encode()) == "Handoff.json"
    assert page.is_visible("#json-help")
    assert download("#notice-save", data["notice"].encode()) == (
        "RIGHTS.txt" if data["draft"] else "OFL.txt"
    )
    assert download("#ttf", font) == data["family"].replace(" ", "") + ".ttf"

    for origin, n in origins.items():
        if len(origins) > 1:
            page.select_option("#filter", origin)
        assert page.locator(".tile").count() == n
        group = next(g for g in groups if g["origin"] == origin)
        first = group["group"][0]
        page.fill("#search", point(first))
        assert page.locator(".tile").count() == 1
        assert page.text_content("#file") == "art/" + group["file"]
        assert page.text_content("#glyph") == first
        assert page.text_content("#redraw") == f"glyphry redraw NewProject {point(first)} edit.svg"
        assert page.locator("#append button").count() == len(group["group"])
        page.locator("#append button").last.tap()
        supported(initial + group["group"][-1])
        page.tap("#reset")
        if origin == "icon":
            page.fill("#search", "@" + group["name"])
            assert page.text_content("#name") == group["label"]
            assert page.text_content("#parts") == "@" + group["name"]
        page.fill("#search", "")
    if len(origins) > 1:
        page.select_option("#filter", "all")
    shared = next((g for g in groups if len(g["group"]) > 1), None)
    if shared:
        page.fill("#search", shared["group"][-1])
        assert page.locator(".tile").count() == 1
        assert page.locator("#append button").count() == len(shared["group"])
    page.fill("#search", "no match <strong>404</strong>")
    assert page.is_visible("#empty")
    page.tap("#clear")
    assert page.locator(".tile").count() == len(groups)
    page.locator(".tile").first.tap()
    if len(groups) > 1:
        selected = page.text_content("#file")
        page.tap("#next")
        assert page.text_content("#file") != selected
        page.tap("#prev")
        assert page.text_content("#file") == selected
        page.locator(".tile").first.focus()
        page.keyboard.press("End")
        assert page.locator(".tile").last.get_attribute("aria-pressed") == "true"
        page.keyboard.press("ArrowRight")
        assert page.text_content("#file") == selected

    raw = "".join(data["forms"])
    if raw:
        page.fill("#title", raw)
        supported(raw)
    present = groups[0]["group"][0]
    missing = next(c for c in map(chr, range(0x1F6F9, 0x110000)) if c not in data["coverage"])
    page.fill("#title", present + missing)
    assert page.text_content("#sample") == present
    assert page.locator("#sample .missing").count() == 1
    assert point(missing) in page.text_content("#warning")
    for mark in ("\ufe0f", "\u200d", "\u0341"):
        if mark not in data["coverage"] and present + mark not in data["forms"]:
            page.fill("#title", present + mark)
            assert point(mark) in page.text_content("#warning")
            assert mark not in page.text_content("#sample")
    page.fill("#title", present * 50 + "<i>Sample</i>")
    page.select_option("#size", "256")
    assert page.eval_on_selector("#sample", "n => getComputedStyle(n).fontSize") == "256px"
    assert not page.locator("#sample i").count()
    page.tap("#invert")
    assert page.get_attribute("#invert", "aria-pressed") == "true"
    page.tap("#editing summary")
    page.tap("#checks summary")
    layout(320)
    page.tap("#reset")
    supported(initial)
    assert not errors, errors
    page.close()
    print(f"{path}: {len(groups)} drawings, {len(data['forms'])} spellings and 3 downloads passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoffs", nargs="+", type=Path)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for path in args.handoffs:
            check(browser, path, args.screenshots)
        browser.close()


if __name__ == "__main__":
    main()
