"""Play and photograph the HTML from its exact bytes in an offline browser.
Optional test dependencies: Playwright Python package and Chromium.
"""

import itertools
import json
import re
import shutil
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
from math import isqrt
from pathlib import Path
from unicodedata import normalize

from playwright.sync_api import sync_playwright


def load(page, html):
    page.set_content(html, wait_until="load")
    page.evaluate("document.fonts.ready")
    assert page.evaluate('document.fonts.check("18px Leaflet")')
    digest = page.locator('meta[name="font-sha256"]').get_attribute("content")
    encoded = re.search("font/ttf;base64,([A-Za-z0-9+/=]+)", html)[1]
    assert digest == sha256(b64decode(encoded)).hexdigest()
    return digest


def measure(page):
    return page.evaluate("""() => Object.fromEntries(
        [...document.querySelectorAll('main button, #score, #line1, #line2, .tile span, #place, h1')]
        .map((el,i) => [el.id || 'node' + i, ['x','y','width','height'].map(
            k => Math.round(el.getBoundingClientRect()[k]*100)/100)])
    )""")


def fonts(page, selectors):
    # The family name in computed styles alone cannot rule out mixed fallback.
    dev = page.context.new_cdp_session(page)
    dev.send("DOM.enable")
    dev.send("CSS.enable")
    root = dev.send("DOM.getDocument")["root"]["nodeId"]
    found = {}
    for selector in selectors:
        node = dev.send("DOM.querySelector", {"nodeId": root, "selector": selector})["nodeId"]
        assert node, selector
        rows = dev.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert rows and all(f["isCustomFont"] and "Leaflet" in f["familyName"] for f in rows), (
            selector,
            rows,
        )
        found[selector] = rows
    dev.detach()
    return found


def check_fit(page):
    issues = page.evaluate("""() => {
      const bad = [];
      for (const el of document.querySelectorAll('#place, #select, .note, #score, nav button, header button')) {
        if (el.scrollWidth > el.clientWidth+1 || el.scrollHeight > el.clientHeight+1) bad.push(el.id || el.className);
      }
      const bottom = document.querySelector('.note').getBoundingClientRect().bottom;
      if (bottom > document.querySelector('nav').getBoundingClientRect().top + 2) bad.push('notes overlap');
      if (document.documentElement.scrollWidth > innerWidth) bad.push('page width');
      if (document.documentElement.scrollHeight > innerHeight+1) bad.push('page height');
      return bad;
    }""")
    assert not issues, (page.viewport_size, issues)


def centre(page, i):
    rect = page.locator(f'[data-cell="{i}"]').bounding_box()
    return [rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2]


def tap(page, i):
    page.touchscreen.tap(*centre(page, i))


def score(page, n):
    current = page.locator("#score").text_content()
    assert f"{n:02} /" in current, (current, n)


def phone(page, html, shots, name):
    digest = load(page, html)
    page.locator("#language").tap()
    page.locator("#select").tap()
    page.locator('[data-level="11"]').tap()
    assert page.locator("#place").text_content() == "МЕДОВАЯ ЛУНА"
    tap(page, 1)  # number 4 is illegal before number 1
    score(page, 0)
    assert "1" in page.locator("#line1").text_content()
    for i in [6, 12, 18, 24, 30, 31, 32, 33]:
        tap(page, i)
    score(page, 8)
    check_fit(page)
    assert page.evaluate("!document.querySelector('#select:focus-visible')")
    page.screenshot(path=shots / f"{name}.png", full_page=True)
    return {"ttf": digest, "rectangles": measure(page)}


def night(page, shots, name):
    page.set_viewport_size({"width": 320, "height": 568})
    page.locator("#select").tap()
    page.locator('[data-level="14"]').tap()
    assert page.locator("#place").text_content() == "РОСА ЗВЁЗД"
    assert sorted(page.locator(".tile span").all_text_contents()) == list("123456789")
    check_fit(page)
    marks = measure(page)
    page.screenshot(path=shots / f"{name}.png")
    page.set_viewport_size({"width": 568, "height": 320})
    check_fit(page)
    return marks


def saved_progress(browser, html):
    # Serve the same game at one in-memory origin. No network access is needed.
    page = browser.new_page(
        viewport={"width": 375, "height": 812}, reduced_motion="reduce", offline=True
    )
    content = re.search(r'<script type="application/json" id="content">(.+?)</script>', html)[1]
    levels = json.loads(content)["levels"]
    first, second = levels[:2]

    def open_book(chapter):
        book = json.loads(content)
        book["levels"] = chapter
        source = html.replace(content, json.dumps(book, ensure_ascii=False))
        page.route(
            "https://nectar.test/book",
            lambda route: route.fulfill(content_type="text/html; charset=utf-8", body=source),
            times=1,
        )
        page.goto("https://nectar.test/book")
        page.evaluate("document.fonts.ready")

    open_book(levels)
    page.locator("#language").click()
    keys = {1: "ArrowRight", -1: "ArrowLeft", 4: "ArrowDown", -4: "ArrowUp"}
    for a, b in itertools.pairwise(first["routes"][0]):
        page.keyboard.press(keys[b - a])
    page.locator("#advance").click()
    assert page.locator("#place").text_content() == second["name"][1]
    # No credit for an unseen puzzle, and no loss after visiting a shorter book.
    open_book([levels[-1]])
    page.locator("#select").click()
    assert page.locator("#map .tick").count() == 0
    open_book([levels[-1], second, first])
    assert page.locator("#place").text_content() == levels[-1]["name"][1]
    page.locator("#select").click()
    assert page.locator("#map .tick").count() == 1
    assert page.locator('[data-level="2"] .tick').count() == 1
    page.close()


def exercise(page, shots):
    # In the first meadow, 0 -> 1 -> 5 loses all complete continuations.
    page.locator('[data-cell="15"]').click()
    score(page, 0)
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowDown")
    score(page, 2)
    page.keyboard.press("h")
    assert page.locator(".hinted").get_attribute("data-cell") == "1"
    page.keyboard.press("Enter")
    score(page, 1)
    page.keyboard.press("z")
    score(page, 0)
    assert page.locator("[data-cell]:focus").get_attribute("data-cell") == "0"
    page.keyboard.press("h")
    assert page.locator(".hinted").get_attribute("data-cell") == "1"
    page.keyboard.press("Enter")
    score(page, 1)
    for key in ("ArrowRight", "ArrowRight", "ArrowDown"):
        page.keyboard.press(key)
    score(page, 4)
    page.keyboard.press("r")
    score(page, 0)
    assert page.locator("[data-cell]:focus").get_attribute("data-cell") == "0"
    page.keyboard.press("Enter")
    assert page.locator("#line1").text_content() == "VISIT EVERY FLOWER ONCE."
    page.mouse.move(*centre(page, 0))
    page.mouse.down()
    page.mouse.move(*centre(page, 3), steps=4)
    page.mouse.move(*centre(page, 11), steps=4)
    page.mouse.up()
    score(page, 5)
    page.locator('[data-cell="2"]').click()
    score(page, 2)
    page.locator("#undo").click()
    score(page, 1)
    page.locator("#reset").click()
    score(page, 0)
    page.locator("#help").click()
    assert page.locator("#rules").is_visible()
    page.keyboard.press("Escape")
    page.locator("#rules").wait_for(state="hidden")
    # Exercise every flight through ordinary keyboard controls.
    data = json.loads(page.locator("#content").text_content())
    flights = []
    for index, level in enumerate(data["levels"]):
        assert page.locator("#place").text_content() == level["name"][0]
        width = isqrt(len(level["grid"]))
        keys = {1: "ArrowRight", -1: "ArrowLeft", width: "ArrowDown", -width: "ArrowUp"}
        route = level["routes"][0]
        for prev, nxt in itertools.pairwise(route):
            page.keyboard.press(keys[nxt - prev])
        score(page, len(route) - 2)
        page.locator("#reward").wait_for(state="visible")
        assert page.locator("#badges .filled").count() == index + 1
        flights.append({"name": level["name"][0], "flowers": len(route) - 2})
        if index == len(data["levels"]) - 1:
            assert page.locator("#reward h2").text_content() == "A FULL HIVE!"
            page.screenshot(path=shots / "Hive.png", full_page=True)
        assert page.locator("#badges").get_attribute("aria-hidden") == "true"
        assert page.locator("#advance:focus").count() == 1
        page.keyboard.press("Enter")
        if index + 1 < len(data["levels"]):
            start = data["levels"][index + 1]["grid"].index("S")
            assert page.locator("[data-cell]:focus").get_attribute("data-cell") == str(start)
    assert page.locator("#map").is_visible()
    assert page.locator("#map .tick").count() == len(flights)
    page.locator('[data-level="0"]').click()
    score(page, 0)
    return flights


def check_names(page, html):
    load(page, html)
    page.locator("#language").click()
    place = page.locator("#place")
    for i, name in enumerate(["МАКОВЫЙ ХОЛМ", "ТЁПЛЫЙ ВЕТЕР"]):
        if i:
            page.locator("#select").click()
            page.locator(f'[data-level="{i}"]').click()
        assert place.text_content() == normalize("NFD", name)
        # Capture each paint before querying the fonts used to render it.
        # Changing textContent can leave Chromium between layout and paint.
        original = place.screenshot()
        fonts(page, ["#place"])
        place.evaluate("(el, text) => el.textContent = text", name)
        composed = place.screenshot()
        fonts(page, ["#place"])
        assert composed == original, name


def test(before, after, output, chromium, decomposed=None):
    output.mkdir()
    old, new = before.read_text(), after.read_text()
    network, errors = [], []
    results = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium, args=["--disable-dev-shm-usage"])
        results["chromium"] = browser.version

        def page(width, height, touch=False):
            p = browser.new_page(
                viewport={"width": width, "height": height},
                has_touch=touch,
                is_mobile=touch,
                offline=True,
                reduced_motion="reduce",
            )
            p.on("request", lambda req: network.append(req.url))
            p.on("pageerror", lambda err: errors.append(str(err)))
            p.set_default_timeout(10000)
            return p

        a = page(375, 812, True)
        original = phone(a, old, output, "Before")
        old_night = night(a, output, "Night-before")
        a.close()
        b = page(375, 812, True)
        candidate = phone(b, new, output, "Russian")
        assert original["ttf"] != candidate["ttf"]
        assert original["rectangles"] == candidate["rectangles"]
        results["before"] = original["ttf"]
        results["preview"] = candidate["ttf"]
        results["same_rectangles"] = len(candidate["rectangles"])
        selectors = ["#place", "#line1", "#line2", "#score", "#reset span", "#language"]
        results["ru_fonts"] = fonts(b, selectors + ['[data-cell="1"] span'])
        for w, h in [
            (320, 568),
            (568, 320),
            (360, 640),
            (390, 844),
            (430, 932),
            (768, 1024),
            (667, 375),
            (844, 390),
            (700, 570),
        ]:
            b.set_viewport_size({"width": w, "height": h})
            check_fit(b)
        b.set_viewport_size({"width": 375, "height": 812})
        tap(b, 18)
        score(b, 3)
        b.locator("#reset").tap()
        score(b, 0)
        night_marks = night(b, output, "Night")
        assert old_night == night_marks
        results["same_night_rectangles"] = len(night_marks)
        b.close()
        saved_progress(browser, new)
        if decomposed:
            names = page(375, 812)
            check_names(names, decomposed.read_text())
            names.close()
        print("Touch, font and layout checks passed", flush=True)

        c = page(1380, 875)
        assert load(c, new) == candidate["ttf"]
        results["en_fonts"] = fonts(c, selectors)
        c.screenshot(path=output / "Poppy-Hill.png", full_page=True)
        for w, h in [
            (700, 570),
            (830, 600),
            (900, 730),
            (1024, 720),
            (1280, 720),
            (1440, 960),
            (1380, 875),
        ]:
            c.set_viewport_size({"width": w, "height": h})
            check_fit(c)
        results["flights"] = exercise(c, output)
        c.close()
        browser.close()
    assert errors == [] and network == [], (errors, network)
    results.update({"requests": network, "browser_errors": errors})
    (output / "browser.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    print("All meadows complete. Snapshots in", output)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("before", type=Path)
    p.add_argument("preview", type=Path)
    p.add_argument("new_directory", type=Path)
    p.add_argument("--chromium", default=shutil.which("chromium"))
    p.add_argument("--decomposed", type=Path)
    opts = p.parse_args()
    test(opts.before, opts.preview, opts.new_directory, opts.chromium, opts.decomposed)
