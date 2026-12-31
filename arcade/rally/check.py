"""Exercise an offline Berry Rally build in Chromium and check both delivered cuts."""

import argparse
import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FONTS = HERE / "fonts"
WIDTHS = {"ПИТ-СТОП": 60, "PIT-STOP": 57, "BOOST": 39, "ГАЗ": 23, "КРУГ": 31}


def check_fonts(tab):
    """Match actual canvas pixels at 16 px, including the right overhang."""
    family = json.loads((FONTS / "family.json").read_bytes())
    chars = json.loads((FONTS / "project.json").read_bytes())["required"]
    assert len(set(chars)) == 76
    assert tab.locator("meta[name=rights]").get_attribute("content") == (
        FONTS / "RIGHTS.txt"
    ).read_text(encoding="utf8")
    samples = dict(WIDTHS)
    for digit in "0123456789":
        samples[digit * 6] = 48
        samples[digit * 2 + "." + digit * 2] = 35
    regular = family["Regular"]["art"]
    for ch, tile in regular.items():
        if isinstance(tile, str):
            tile = regular[tile]
        samples[ch] = len(tile[0]) + 1
    for style, css in [("Regular", "normal"), ("Italic", "italic")]:
        report = tab.evaluate(
            """([chars, labels, style]) => {
              const sheet = document.createElement('canvas')
              sheet.width = sheet.height = 16
              const ctx = sheet.getContext('2d', {willReadFrequently: true})
              ctx.font = style + ' 16px "Berry Rally"'
              const tiles = {}
              for (const ch of chars) {
                ctx.clearRect(0, 0, 16, 16)
                ctx.fillText(ch, 0, 12)
                const rgba = ctx.getImageData(0, 0, 16, 16).data
                let pixels = ''
                for (let i = 3; i < rgba.length; i += 4) {
                  pixels += rgba[i] === 255 ? '#' : rgba[i] === 0 ? '.' : '?'
                }
                tiles[ch] = pixels.match(/.{16}/g)
              }
              const advances = {}
              for (const s of labels) advances[s] = ctx.measureText(s).width
              return {tiles, advances}
            }""",
            [chars, list(samples), css],
        )
        assert report["advances"] == samples, report["advances"]
        art = family[style]["art"]
        for ch in chars:
            tile = art[ch]
            if isinstance(tile, str):
                tile = art[tile]
            assert report["tiles"][ch] == [row.ljust(16, ".") for row in tile], (style, ch)


def layout(tab, tall):
    assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert tab.evaluate("document.documentElement.scrollHeight <= innerHeight")
    assert tab.evaluate("[canvas.width, canvas.height]") == ([200, 400] if tall else [368, 256])
    for button in tab.locator("button").all():
        box = button.bounding_box()
        assert min(box["width"], box["height"]) >= 44, box
        assert 0 <= box["x"] <= tab.viewport_size["width"] - box["width"], box
        assert 0 <= box["y"] <= tab.viewport_size["height"] - box["height"], box


def snapshot(tab, dest):
    # Hold the wheel and exhaust animation at the same phase for every proof.
    tab.emulate_media(reduced_motion="reduce")
    tab.evaluate("draw(performance.now())")
    tab.screenshot(path=dest)
    tab.emulate_media(reduced_motion="no-preference")


def play_game(browser, page, touch, save):
    width, height = (390, 844) if touch else (1104, 768)
    tab = browser.new_page(
        viewport={"width": width, "height": height}, offline=True, has_touch=touch, is_mobile=touch
    )
    errors = []
    tab.on("pageerror", lambda error: errors.append(str(error)))
    tab.on("request", lambda request: errors.append(request.url[:100]))
    start = datetime(2026, 1, 1, 12, tzinfo=UTC)
    tab.clock.install(time=start)
    tab.clock.pause_at(start + timedelta(seconds=1))
    tab.set_content(page)
    tab.evaluate("window.pitReady")
    layout(tab, touch)
    button = tab.locator("#play")
    switch = tab.locator("#lang")
    if touch:
        if save:
            # Chromium briefly paints a tap highlight above the game.
            # Capture the resting button without racing the compositor.
            tab.add_style_tag(content="#lang { -webkit-tap-highlight-color: transparent }")
        switch.tap()
        assert button.get_attribute("aria-label") == "GO"
        if save:
            snapshot(tab, save / "phone.png")
        press = button.tap
    else:
        check_fonts(tab)
        assert button.get_attribute("aria-label") == "ГАЗ"

        def press():
            tab.keyboard.press("Space")

    press()
    tab.clock.fast_forward(4110)
    assert tab.evaluate("running && elapsed === 4110")
    if touch:
        switch.tap()
    else:
        tab.keyboard.press("l")
    assert button.get_attribute("aria-label") == ("СТОП" if touch else "STOP")
    tab.clock.fast_forward(890)
    press()
    tab.clock.fast_forward(180)
    assert tab.evaluate("elapsed === 5000 && score === 5000 && 0 < bank && bank < score")
    tab.clock.fast_forward(1200)
    assert tab.evaluate("played === 1 && bank === 5000")
    if not touch:
        tab.keyboard.press("l")
    press()
    tab.clock.fast_forward(4810)
    assert tab.evaluate("running && elapsed === 4810")
    if not touch and save:
        snapshot(tab, save / "desktop.png")
    tab.clock.fast_forward(70)
    press()
    tab.clock.fast_forward(800)
    assert tab.evaluate("played === 2 && elapsed === 4880 && bank === 9200")
    assert "9200" in tab.locator("#result").text_content()
    if touch:
        button.tap()
    else:
        button.click()
    tab.clock.fast_forward(6100)
    assert tab.evaluate("!running && elapsed === 6000 && score === 9200 && played === 3")
    assert button.get_attribute("aria-label") == "СНОВА"
    press()
    assert tab.evaluate("played === 0 && score === 0 && elapsed === 0")
    assert not errors, errors
    tab.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="offline game page from build.py")
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    parser.add_argument("--screenshots", type=Path, help="Directory for desktop.png and phone.png")
    args = parser.parse_args()
    page = args.html.read_text(encoding="utf8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        for touch in (False, True):
            play_game(browser, page, touch, args.screenshots)
        print(f"Chromium {browser.version} passed the Berry Rally game and lettering checks.")
        browser.close()
