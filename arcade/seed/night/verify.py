"""Play the six orders in offline Chromium and check the independent night font."""

import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

# The same two drawings built independently via prepare, --add and --tabular.
NIGHT_SHA256 = "b6e41e5c489275cb1cf53e7bf9f2a87c11f9eb2f552637569a56c4631ac8a327"
SIZES = [
    (320, 568), (320, 640), (360, 610), (360, 640), (375, 667), (390, 844),
    (414, 736), (430, 932), (768, 1024), (568, 320), (640, 360), (844, 390),
    (915, 412), (1280, 720), (1440, 900),
]


def layout(page, stage, out):
    shots = {(390, 844): "phone", (1440, 900): "night", (844, 390): "landscape"}
    for width, height in SIZES:
        page.set_viewport_size({"width": width, "height": height})
        bad = page.evaluate("""() => {
            const rect = s => document.querySelector(s).getBoundingClientRect();
            const bad = [...document.querySelectorAll('.slot,.wanted,#pack,#tip')].filter(el=>{
                const box = el.getBoundingClientRect();
                const label = el.querySelector('.label,#pack span')?.getBoundingClientRect();
                return box.x<0 || box.y<0 || box.right>innerWidth || box.bottom>innerHeight ||
                    (label && (label.top<box.top || label.left<box.left ||
                               label.right>box.right || label.bottom>box.bottom));
            }).map(el=>el.innerText);
            if (rect('.tools').top<rect('#slots').bottom+2) bad.push('overlap');
            const line = getComputedStyle(document.querySelector('#tip')).lineHeight;
            if (rect('#tip').height>parseFloat(line)+1) bad.push('wrapped tip');
            return bad;
        }""")
        assert not bad, (stage, width, height, bad)
        if stage == "night" and (width, height) in shots:
            page.screenshot(path=out / f"{shots[width, height]}.png")
    page.set_viewport_size({"width": 320, "height": 568})


def specimen(page, out, chars):
    page.set_viewport_size({"width": 1160, "height": 780})
    page.screenshot(path=out / "specimen.png", full_page=True)
    rows = page.locator("tr:has(td)")
    assert rows.count() == 5
    for row in rows.all():
        assert row.locator("td").all_text_contents() == chars
    assert page.locator(".old i").inner_text() == chars[0]
    assert page.locator("aside:not(.old) i").all_text_contents() == [chars[0], chars[-1]]
    page.set_viewport_size({"width": 390, "height": 844})
    # Scroll through the last icon. Each row's size must remain visible.
    assert page.evaluate("""() => {
        const s = document.querySelector('.scroll');
        s.scrollLeft = s.scrollWidth;
        return s.scrollLeft > 0 && [...s.querySelectorAll('th:first-child')].every(
            el=>Math.abs(el.getBoundingClientRect().left - s.getBoundingClientRect().left)<1);
    }""")
    page.screenshot(path=out / "proof-right.png")


def inventory(page, chars):
    assert page.locator(".slot .glyph").all_text_contents() == chars
    # Checking the CSS declaration alone would miss a fallback in just one slot.
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    doc = cdp.send("DOM.getDocument")["root"]["nodeId"]
    slots = cdp.send("DOM.querySelectorAll", {"nodeId": doc, "selector": ".slot .glyph"})
    assert len(slots["nodeIds"]) == 9
    for node in slots["nodeIds"]:
        fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert len(fonts) == 1 and fonts[0]["familyName"] == "Mallow Cache", fonts
        assert fonts[0]["isCustomFont"] and fonts[0]["glyphCount"] == 1
    cdp.detach()


def play(page, out):
    layout(page, "day", out)
    pack = page.locator("#pack")
    page.get_by_role("button", name="Brass key").click()
    wrong = page.locator(".slot.wrong")
    assert pack.is_disabled() and wrong.count() == 1
    wrong.tap()
    assert wrong.count() == 0
    for n in range(1, 7):
        labels = page.locator(".wanted .label").all_inner_texts()
        assert len(labels) == 3 and pack.is_disabled()
        if n == 6:
            assert labels == ["Brass key", "Lantern", "Star cap"]
            assert page.locator(".night-sky").is_visible()
            layout(page, "night", out)
            # Shortcut 9 must toggle the new mushroom and release it again.
            page.keyboard.press("9")
            assert page.locator(".wanted.found .label").inner_text() == "Star cap"
            page.keyboard.press("9")
        for label in labels:
            page.get_by_role("button", name=label, exact=True).tap()
        assert pack.is_enabled() and page.locator(".wanted.found").count() == 3
        if n == 1:
            assert "night order" in page.locator("#tip").inner_text()
            layout(page, "matched", out)
        pack.tap()
    assert page.locator("#round").text_content() == "Complete!"
    assert page.locator(".slot:disabled").count() == 9
    page.screenshot(path=out / "won.png")
    pack.tap()
    assert pack.is_disabled() and not page.locator(".night-sky").is_visible()
    for key in "345":
        page.keyboard.press(key)
    assert pack.is_enabled()


def verify(out):
    font = (out / "pocket/MallowCache.ttf").read_bytes()
    assert sha256(font).hexdigest() == NIGHT_SHA256
    report = json.loads((out / "icons.json").read_text())
    chars = [chr(i) for i in range(0xE120, 0xE129)]
    assert [report["map"][item["name"]] for item in report["icons"]] == chars
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=shutil.which("chromium"))
        page = browser.new_page(offline=True, reduced_motion="reduce", has_touch=True)
        page.set_default_timeout(60000)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "request", lambda req: errors.append(req.url) if req.url.startswith("http") else None
        )

        def load(name):
            doc = (out / name).read_text()
            assert base64.b64encode(font).decode("ascii") in doc
            page.set_content(doc)
            page.evaluate("document.fonts.ready")

        load("Mallow-Cache.html")
        specimen(page, out, chars)
        load("Seed-Library.html")
        inventory(page, chars)
        play(page, out)
        browser.close()
    assert not errors, errors
    print(f"Six orders, restart, {len(SIZES)} viewports, nine Mallow Cache icons. Offline.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    if not __debug__:
        parser.error("Use a Python interpreter with assertions enabled")
    verify(parser.parse_args().output)
