"""Run with python3 outlines/check_board.py proof.html [more.html ...]. Requires local Chromium and Playwright."""

import argparse
import json
import math
import shutil
from pathlib import Path
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright


def check(page, path):
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    page.set_content(path.read_text(encoding="utf-8"))
    data = json.loads(page.locator("#data").text_content())
    panels = data["panels"]
    tiles = page.locator("#grid .tile")
    tiles.first.wait_for()
    assert tiles.count() == len(panels)
    assert page.locator("#family").text_content() == data["family"]
    marked = [p for p in panels if p["outside"]]
    assert page.locator(".outside").count() == len(marked)
    assert page.locator("#overflow").is_enabled() == bool(marked)
    assert page.evaluate("""() => {
        const data = JSON.parse(document.getElementById('data').textContent);
        return data.panels.every((p, i) => {
            const tile = document.getElementById('grid').children[i];
            const paths = tile.querySelectorAll('path');
            const lines = [...tile.querySelectorAll('line')];
            const hasLine = y => lines.some(l => l.y1.baseVal.value === y && l.y2.baseVal.value === y);
            return [data.top, data.bottom, data.baseline, data.baseline - data.cap].every(hasLine) &&
                tile.querySelector('code').textContent === String(p.advance) &&
                paths.length === p.layers.length && p.layers.every((layer, j) =>
                paths[j].getAttribute('d') === layer.d &&
                paths[j].getAttribute('fill-rule') === (layer.evenOdd ? 'evenodd' : 'nonzero') &&
                paths[j].getAttribute('fill') === (layer.ink ? '#192b27' : '#fffefa'));
        });
    }""")

    # Preserved spaces, equivalent characters, missing codepoints and fixed pixel size.
    first = next((p for p in panels if len(p["group"]) > 1), panels[0])
    a, b = first["group"][0], first["group"][-1]
    absent = next(c for c in ["🧭", "🌝", "🫐"] if all(c not in p["group"] for p in panels))
    page.fill("#title", " " + a + "  " + b + absent)
    page.select_option("#size", "64")
    positions = page.locator("#sample use").evaluate_all("els => els.map(e => e.x.baseVal.value)")
    assert len(positions) == 2
    assert math.isclose(positions[0], data["space"])
    assert math.isclose(positions[1], 3 * data["space"] + first["advance"])
    assert page.locator("#sample defs g").count() == 1
    assert f"U+{ord(absent):04X}" in page.locator("#missing").text_content()
    assert math.isclose(
        page.locator("#sample svg").evaluate(
            "s => s.height.baseVal.value / s.viewBox.baseVal.height"
        ),
        0.064,
        rel_tol=0.001,
    )
    page.fill("#title", "")
    assert page.locator("#missing").is_hidden()
    assert not page.locator("#sample svg").count()
    page.fill("#title", a + b)

    page.fill("#search", absent)
    assert page.locator("#empty").is_visible()
    assert page.locator("#download").is_disabled()
    page.click("#clear")
    page.fill("#search", f"U+{ord(b):04X}")
    assert tiles.count() == 1
    assert tiles.first.locator("code").text_content() == str(first["advance"])
    page.fill("#search", "")
    if len(panels) > 1:
        tiles.first.focus()
        page.keyboard.press("ArrowRight")
        assert tiles.nth(1).evaluate("el => document.activeElement === el")
        page.keyboard.press("Enter")
        assert page.locator("#inspector").is_visible()
        page.keyboard.press("ArrowLeft")
        assert (
            page.locator("#codes").text_content().startswith(f"U+{ord(panels[0]['group'][0]):04X}")
        )
        page.uncheck("#lines")
        assert not page.locator("#detail line").count()
        page.keyboard.press("Escape")
        assert tiles.first.evaluate("el => document.activeElement === el")

    reusable = next((p for p in panels if p["parts"]), None)
    if reusable:
        part = reusable["parts"][0]
        page.select_option("#part", part)
        assert tiles.count() == sum(part in p["parts"] for p in panels)
        tiles.first.click()
        page.locator("#parts button").first.click()
        assert page.locator("#inspector").is_hidden()
        page.select_option("#part", "")
    page.uncheck("#guides")
    assert not page.locator("#grid line").count()
    page.check("#guides")
    if marked:
        page.click("#overflow")
        assert tiles.count() == len(marked)
        tiles.first.click()
        assert page.locator("#risk").is_visible()
        for side in marked[0]["outside"]:
            assert side + " by " in page.locator("#risk").text_content()
            assert marked[0]["excess"][side] > 0
            arrow = {"left": "←", "right": "→", "top": "↑", "bottom": "↓"}[side]
            assert arrow in tiles.first.locator("b").text_content()
        assert page.locator("#detail rect").count() == len(marked[0]["outside"])
        page.click("#close")
    selected = marked or panels
    before = tiles.first.locator("svg").bounding_box()["height"]
    page.locator("#scale").press("End")
    assert tiles.first.locator("svg").bounding_box()["height"] >= before
    page.locator("#scale").press("Home")
    assert tiles.first.locator("svg").bounding_box()["height"] <= before + 1

    # The downloaded file is a self-contained, static contact sheet of exactly this subset.
    with page.expect_download() as saved:
        page.click("#download")
    sheet = ET.parse(saved.value.path()).getroot()
    assert sheet.tag == "{http://www.w3.org/2000/svg}svg"
    assert len(sheet.findall("{*}g")) == len(selected)
    assert len(sheet.findall(".//{*}path")) == sum(len(p["layers"]) for p in selected)
    assert sheet.findall(".//{*}line")
    assert not sheet.findall(".//{*}script")
    assert sheet.findtext("{*}title") == data["family"]
    for width in (390, 320):
        page.set_viewport_size({"width": width, "height": 830})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        tiles.first.click()
        assert page.locator("#inspector").evaluate("d => d.scrollWidth <= d.clientWidth")
        page.keyboard.press("Escape")
    assert not errors, errors
    assert not [r for r in requests if not r.startswith("blob:")], requests
    print(f"{path.name} passed · {len(panels)} drawings, {len(marked)} outside")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", nargs="+", type=Path)
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for path in args.html:
            page = browser.new_page(offline=True, viewport={"width": 1400, "height": 900})
            check(page, path)
            page.close()
        browser.close()
