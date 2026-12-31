"""Pure end-to-end checks on the generated file, with no web server or internet."""

import argparse
import shutil
import math
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

# Degrees from vertical, measured by the same solver used for the paper design.
ROUTES = [
    [-21, 25],
    [50],
    [-50.5, 32.5],
    [7],
    [-66, 65.5],
    [-66, -47],
    [-40.5, 1, 41],
    [59, -29.5],
    [-28.5],
    [-20.5, 23.5],
    [-44.5, 46.5],
    [-55.5, -42, 26],
]


def run(html, destination, full=True, motion=False):
    warnings = []

    def poll(expr):
        until = time.monotonic() + 25
        while not page.evaluate(expr):
            if time.monotonic() > until:
                raise AssertionError((expr, page.locator("#playfield").inner_text(), warnings))
            page.wait_for_timeout(38)

    def shot(angle, drag=False):
        poll(
            "document.body.dataset.scene==='playfield' && !document.getElementById('aim').classList.contains('busy')"
        )
        rect = page.locator("#board").bounding_box()
        sx = rect["x"] + rect["width"] / 2
        sy = rect["y"] + 605 * rect["width"] / 668
        rad = math.radians(angle)
        arm = min(300 / max(0.0001, abs(math.sin(rad))), 510) * rect["width"] / 668
        x = sx + arm * math.sin(rad)
        y = sy - arm * math.cos(rad)
        if drag:
            drag_touch(sx, sy, x, y)
        elif touch:
            page.touchscreen.tap(x, y)
        else:
            page.mouse.click(x, y)

    def drag_touch(sx, sy, x, y):
        def dispatch(kind, pts):
            client.send("Input.dispatchTouchEvent", dict(type=kind, touchPoints=pts))

        point = lambda a, b: [dict(x=a, y=b, id=0)]
        dispatch("touchStart", point(sx, sy))
        dispatch("touchMove", point((x + sx) / 2, (y + sy) / 2))
        dispatch("touchMove", point(x, y))
        dispatch("touchEnd", [])

    def click(selector):
        if touch:
            page.locator(selector).tap()
        else:
            page.locator(selector).click()

    def snap(name):
        if destination:
            destination.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=destination / (name + ".png"))

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))

        def new(touch):
            page = browser.new_page(
                viewport=dict(width=390, height=844) if touch else dict(width=1440, height=900),
                has_touch=touch,
                is_mobile=touch,
                offline=True,
                reduced_motion="no-preference" if motion else "reduce",
            )
            page.on("pageerror", lambda err: warnings.append("script " + str(err)))
            page.on(
                "console",
                lambda msg: (
                    warnings.append(msg.type + " " + msg.text) if msg.type == "error" else None
                ),
            )
            page.on("request", lambda r: warnings.append("request " + r.url[:100]))
            page.set_content(html)
            page.evaluate("document.fonts.ready")
            assert page.evaluate(
                '[...document.fonts].some(f=>f.family==="Splash" && f.status==="loaded")'
            )
            return page

        touch = True
        page = new(touch)
        client = page.context.new_cdp_session(page)
        snap("home-phone")
        click('[data-language="ru"]')
        snap("home-phone-ru")
        click('#home [data-action="map"]')
        assert page.locator(".bubbleBtn:disabled").count() == 11
        snap("levels-phone-ru")
        click('#map [data-action="home"]')
        click('#home [data-action="help"]')
        snap("help-phone-ru")
        click("#notice summary")
        assert page.locator("#notice div").is_visible()
        click("#help .major")
        snap("opening-phone-ru")
        rect = page.locator("#board").bounding_box()
        x = rect["x"] + rect["width"] / 2
        drag_touch(x, rect["y"] + 100, x, rect["y"] + rect["height"] - 6)
        assert page.locator("#shots").inner_text().strip().endswith("4")
        shot(-21, drag=True)
        poll("document.getElementById('duckCount').textContent==='2 / 3'")
        shot(25)
        page.locator("#result").wait_for()
        assert page.locator("#rating .medal:not(.empty)").count() == 3
        snap("won-phone-ru")
        click("#continue")
        assert page.locator("#stageNum").inner_text().endswith("2")
        click('#hud [data-action="pause"]')
        click('[data-language="en"]')
        click("#how")
        click("#help .major")
        assert page.locator("#stageNum").inner_text() == "Level 2"
        for _ in range(3):
            shot(-24, drag=True)
        page.locator("#result").wait_for()
        assert page.locator("#resultTitle").inner_text() == "Out of shots!"
        snap("retry-phone")
        click("#continue")
        shot(50, drag=True)
        page.locator("#result").wait_for()
        print(
            "Verified real touch drags, cancellation, both languages, replay and pause.", flush=True
        )
        page.close()

        touch = False
        page = new(touch)
        snap("home-desktop")
        click('[data-language="ru"]')
        snap("home-desktop-ru")
        click('[data-language="en"]')
        click("#play")
        snap("opening-desktop")
        page.keyboard.press("ArrowRight")
        page.keyboard.press("Shift+ArrowLeft")
        page.keyboard.press("Space")
        page.keyboard.press("Escape")
        assert page.locator("#resultTitle").inner_text() == "Paused"
        page.keyboard.press("Escape")
        poll("document.getElementById('duckCount').textContent==='2 / 3'")
        page.keyboard.press("r")
        assert page.locator("#duckCount").inner_text() == "0 / 3"
        print("Verified keyboard aim, launch, pause, resume and reset.", flush=True)
        for i, route in enumerate(ROUTES):
            if not full and i >= 2:
                break
            if i in (3, 5, 8, 10, 11):
                snap("level-" + str(i + 1))
            for direction in route:
                shot(direction)
            page.locator("#result").wait_for(timeout=20000)
            assert page.locator("#rating .medal:not(.empty)").count() == 3, (i + 1, route)
            print("Level", i + 1, "won at par", len(route), flush=True)
            if i == 0:
                snap("won-desktop")
            if i == 11:
                assert page.locator("#summary").inner_text() == "Stars 36 / 36"
                snap("all-rescued")
            click("#continue")
        if full:
            assert page.locator(".bubbleBtn:disabled").count() == 0
            snap("levels-desktop")
            click("#board0")
            shot(-21)
            shot(25)
            page.locator("#result").wait_for()
            click('#result [data-action="map"]')
            assert page.locator("#collection span").inner_text() == "36 / 36"
        browser.close()
    assert not warnings, warnings
    print("No browser errors or network requests.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html", type=Path)
    ap.add_argument("--screenshots", type=Path)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--motion", action="store_true")
    if not __debug__:
        ap.error("Use a Python interpreter with assertions enabled")
    args = ap.parse_args()
    run(args.html.read_text(encoding="utf8"), args.screenshots, not args.quick, args.motion)
