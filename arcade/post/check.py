"""Play Pine Post from its visible labels in Chromium using Playwright."""

import argparse
import json
import re
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


@contextmanager
def preview(source):
    """Serve only the requested document, including on managed browsers without file:."""
    data = source.read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


def actual_fonts(page, *, phone=False):
    """Inspect the faces Chromium used, including both scripts, to catch fallback and swapped cuts."""
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]
    selections = {}
    try:
        for selector in (
            "#name",
            "#shop",
            "#counter",
            "#address",
            ".range",
            ".road",
            "#lang",
            "#prompt",
        ):
            node = session.send("DOM.querySelector", {"nodeId": root, "selector": selector})
            query = session.send("CSS.getPlatformFontsForNode", node)
            fonts = query["fonts"]
            assert len(fonts) == 1 and fonts[0]["isCustomFont"], (selector, fonts)
            selections[selector] = fonts[0]["postScriptName"]
    finally:
        session.detach()
    # The narrow one-line buttons use bold numbers. Wide buttons have a separate Regular line.
    regular = {"#address"} if phone else {"#address", ".range"}
    for selector, name in selections.items():
        expected = "Sprigpost-Regular" if selector in regular else "Sprigpost-Bold"
        assert name == expected, (selector, name, expected)
    return selections


def verify_layout(page):
    issues = page.evaluate("""() => {
      const failures = []
      if (document.body.scrollWidth > innerWidth+1 || document.body.scrollHeight > innerHeight+1) {
        failures.push([innerWidth,innerHeight,document.body.scrollWidth,document.body.scrollHeight])
      }
      for (const item of document.querySelectorAll(
           '#shop,#counter,#score,#lang,#name,#address,#prompt,#piece,#serial,.route,.range,.road,#again')) {
        if (!item.clientWidth) continue
        if (item.scrollWidth > item.clientWidth+1 || item.scrollHeight > item.clientHeight+2) {
          failures.push([item.textContent,item.scrollWidth,item.clientWidth,item.scrollHeight,item.clientHeight])
        }
        if (item.matches('.route,#again,#lang') && Math.min(item.offsetHeight, item.offsetWidth) < 44) {
          failures.push([item.textContent, 'small control', item.offsetWidth, item.offsetHeight])
        }
      }
      return failures
    }""")
    assert not issues, (page.viewport_size, issues)


def resize(page, width, height):
    page.set_viewport_size({"width": width, "height": height})
    # Let the browser deliver resize and apply the new pixel scale.
    page.evaluate(
        "() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))"
    )
    verify_layout(page)


def answer(page):
    """The card's street and number must select exactly one of three visible ranges."""
    street, number = page.locator("#address").inner_text().rsplit(" ", 1)
    choices = page.locator(".route").evaluate_all("""buttons => buttons.map(b=>
      [b.querySelector('.road').innerText,b.querySelector('.range').innerText])""")
    by_match = {}
    for index, (road, span) in enumerate(choices):
        low, high = map(int, re.fullmatch(r"(\d+) - (\d+)", span).groups())
        matches = (road == street, low <= int(number) <= high)
        assert matches not in by_match, choices
        by_match[matches] = index
    return by_match[True, True], by_match[False, True], by_match[True, False]


def capture(page, folder, name):
    if folder:
        page.mouse.move(0, 0)
        page.screenshot(path=folder / (name + ".png"))


def exercise(page, out):
    stats = {}
    page.evaluate("document.fonts.ready")
    stats["en"] = actual_fonts(page)
    verify_layout(page)
    capture(page, out, "desktop")
    first = answer(page)
    page.keyboard.press("l")
    assert page.locator("html").get_attribute("lang") == "ru"
    assert answer(page) == first
    stats["ru"] = actual_fonts(page)
    capture(page, out, "desktop-ru")
    for width, height in [
        (320, 420),
        (320, 480),
        (320, 568),
        (568, 280),
        (568, 320),
        (844, 390),
        (768, 610),
        (1280, 720),
        (649, 720),
        (768, 1024),
        (390, 844),
    ]:
        resize(page, width, height)
    stats["phone-ru"] = actual_fonts(page, phone=True)
    capture(page, out, "phone")
    page.locator("#lang").tap()
    assert page.locator("html").get_attribute("lang") == "en"
    stats["phone-en"] = actual_fonts(page, phone=True)
    capture(page, out, "phone-en")

    # Choose a wrong street, change language, then choose a wrong number range.
    # That item should earn nothing, even though its final destination is correct.
    right, wrong_road, wrong_band = answer(page)
    routes = page.locator(".route")
    routes.nth(wrong_road).tap()
    assert page.locator("#prompt").inner_text() == "Check the road name"
    page.keyboard.press("l")
    assert page.locator("#prompt").inner_text() == "Проверь название улицы"
    assert routes.nth(wrong_road).get_attribute("aria-disabled") == "true"
    assert answer(page) == first
    page.keyboard.press(str(1 + wrong_band))
    assert page.locator("#prompt").inner_text() == "Проверь номер дома"
    page.keyboard.press(str(1 + wrong_road))
    assert page.locator("#prompt").inner_text() == "Проверь номер дома"
    assert page.locator(".miss").count() == 2
    verify_layout(page)
    capture(page, out, "retry")
    routes.nth(right).tap()
    assert page.locator("#score").inner_text() == "00"
    page.wait_for_function("document.getElementById('counter').textContent==='02/12'")

    # Finish one imperfect round in Russian, then a perfect replay in English.
    for replay in (False, True):
        if replay:
            page.keyboard.press("r")
            assert page.locator("#counter").inner_text() == "01/12"
            page.keyboard.press("l")
            resize(page, 1248, 945)
        widths = set()
        for turn in range(1 if replay else 2, 13):
            verify_layout(page)
            assert page.locator("#counter").inner_text() == f"{turn:02}/12"
            widths.add(
                tuple(page.locator(s).bounding_box()["width"] for s in ("#counter", "#score"))
            )
            right, _, _ = answer(page)
            if replay and turn == 1:
                routes.nth((right - 1) % 3).focus()
                page.keyboard.press("ArrowRight")
                assert routes.nth(right).evaluate("e=>e===document.activeElement")
                page.keyboard.down("Enter")
            elif replay:
                page.keyboard.press(str(1 + right))
            else:
                routes.nth(right).tap()
            assert int(page.locator("#score").inner_text()) == turn - (0 if replay else 1)
            if turn == 12:
                page.locator("#again").wait_for()
            else:
                page.wait_for_function(
                    "expected=>document.getElementById('counter').innerText===expected",
                    arg=f"{turn + 1:02}/12",
                )
                if replay and turn == 1:
                    # A held key generates another keydown event after the new card appears.
                    page.keyboard.down("Enter")
                    page.keyboard.up("Enter")
                    assert page.locator(".route[aria-disabled=true]").count() == 0
        assert len(widths) == 1, widths
        verify_layout(page)
        assert not page.locator("#routes").is_visible()
        assert page.locator("#name").inner_text() == ("All delivered!" if replay else "Всё дошло!")
        assert page.locator("#score").inner_text() == ("12" if replay else "11")
        assert page.locator("#address").inner_text() == (
            "12 deliveries / Stars 12" if replay else "12 доставок / Звёзды 11"
        )
        capture(page, out, "perfect" if replay else "complete-ru")
        if not replay:
            resize(page, 320, 480)
            page.keyboard.press("l")
            verify_layout(page)
            page.keyboard.press("l")
    page.locator("#again").click()
    assert page.locator("#counter").inner_text() == "01/12"
    assert page.locator("#score").inner_text() == "00"
    assert routes.first.evaluate("e=>e===document.activeElement")

    # Dispatch both clicks within one event loop turn, even on a busy test machine.
    page.emulate_media(reduced_motion="no-preference")
    right, _, _ = answer(page)
    assert routes.nth(right).evaluate("""button => {
      button.click()
      button.click()
      const active = id => document.getElementById(id).getAnimations().length === 1
      return active('flight') && active('star')
        && document.querySelectorAll('.route[aria-disabled=true]').length === 3
    }""")
    page.keyboard.press("l")
    page.wait_for_function("document.getElementById('counter').textContent==='02/12'")
    assert page.locator("#score").inner_text() == "01"
    assert page.locator("#flight").is_visible()
    assert page.locator(".route[aria-disabled=true]").count() == 0
    verify_layout(page)
    return stats


def check(source, out, executable):
    if out:
        out.mkdir(exist_ok=True, parents=True)
    errors, requests = [], []
    with preview(source) as url, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=executable)
        try:
            page = browser.new_page(
                viewport={"width": 1248, "height": 945},
                reduced_motion="reduce",
                has_touch=True,
            )
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda request: requests.append(request.url))
            page.set_default_timeout(12000)
            page.goto(url)
            page.context.set_offline(True)
            stats = exercise(page, out)
            assert not errors, errors
            assert requests == [url], requests
            print(json.dumps({"chromium": browser.version, "scores": [11, 12], "fonts": stats}))
        finally:
            browser.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html", type=Path, help="HTML built using build.py")
    cli.add_argument("--screenshots", type=Path, help="Optional destination directory")
    cli.add_argument("--chromium", help="Optional path to system Chromium")
    args = cli.parse_args()
    check(args.html, args.screenshots, args.chromium)
