"""Run python3 tests/signal_browser.py after building Signal, proof and site."""

import base64
from hashlib import sha256
import io
import json
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from browser_check import SITE, TEST_URL, download
from calibration_browser import check_width
from wayline_browser import CAPTURE


DIST, WEB, URL = SITE.parent, SITE / "signal", TEST_URL + "signal/"
TAGS = {"sparks": "ss08", "bars": "ss07", "status": "ss09"}


def check_copy(page, selector, expected):
    page.click(selector)
    page.wait_for_function("s => document.querySelector(s).textContent === 'Copied'", arg=selector)
    assert page.evaluate("navigator.clipboard.readText()") == expected


def check_graph(page, hosted):
    points = page.get_by_role("group", name="Draw a sparkline").get_by_role("slider")
    assert points.count() == 10
    graph = page.locator("#graph")
    rendered = graph.screenshot()
    graph.evaluate("""e => e.style.fontFeatureSettings = '"ss08" 0'""")
    assert graph.screenshot() != rendered, "Sparkline missing in Regular"
    graph.evaluate("e => e.style.removeProperty('font-feature-settings')")
    # Sweep along the top of the chart, then adjust just the first digit.
    box = graph.bounding_box()
    x, y = box["x"] + box["width"] / 8, box["y"] + box["height"] / 6
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + box["width"] * .75, y, steps=19)
    page.mouse.up()
    assert page.input_value("#sparks") == "[9999999999]"
    points.first.press("ArrowLeft")
    assert page.input_value("#sparks") == page.text_content("#output-sparks") == "[8999999999]"
    series = "[1235786421]"
    page.fill("#sparks", series)
    assert points.evaluate_all("els => els.map(e => e.value).join('')") == series[1:-1]
    page.fill("#sparks", "[12<b>34]")
    assert page.text_content("#output-sparks") == "[12<b>34]"
    assert page.text_content("#graph") == series, "Invalid input changed the last valid chart"
    if hosted:
        check_copy(page, "#copy", series)
    page.fill("#sparks", series)


def check_examples(page, hosted):
    page.fill("#bars", "[###-------]")
    page.fill("#status", "(!)  (+)")
    samples = ["[1235786421]", "[###-------]", "(!)  (+)"]
    assert page.locator(".sample").evaluate_all("els => els.map(e => e.value)") == samples
    assert page.locator(".sample").evaluate_all(
        "els => els.every(e => getComputedStyle(e).fontFeatureSettings === 'normal')"
    ), "The source should stay plain text"
    assert page.locator(".rendered").all_text_contents() == samples
    for key, tag in TAGS.items():
        preview = page.locator("#output-" + key)
        enabled = preview.screenshot()
        page.uncheck("#show-" + key)
        assert preview.screenshot() != enabled, (key, "No change in rendered pixels")
        assert page.locator(".rendered").all_text_contents() == samples
        for snippet in ("css", "vscode"):
            code = page.text_content("#" + snippet)
            assert all((value in code) == (value != tag) for value in TAGS.values()), code
            if hosted and key == "bars":
                check_copy(page, f'[data-copy="{snippet}"]', code)
        page.check("#show-" + key)
    for key in TAGS:
        page.uncheck("#show-" + key)
    assert "font-feature-settings: normal" in page.text_content("#css")
    assert json.loads("{" + page.text_content("#vscode") + "}")["editor.fontLigatures"] is False


def check_downloads(page):
    package = download(page, "#download")
    assert package == (DIST / "BeckSignal.zip").read_bytes()
    with ZipFile(io.BytesIO(package)) as archive:
        assert archive.testzip() is None
        for style in ("Regular", "Bold"):
            name = f"BeckSignal-{style}.ttf"
            preview = base64.b64decode(page.evaluate("face => previewFonts[face]", "sig" + style))
            saved = download(page, "#" + style.lower())
            assert preview == saved == archive.read(name) == (DIST / name).read_bytes(), name
            web = name.replace(".ttf", ".woff2")
            assert archive.read(web) == (DIST / web).read_bytes(), web
        assert archive.read("OFL.txt") == (DIST / "BeckSignal-OFL.txt").read_bytes()


def exercise(page, hosted):
    if hosted:
        page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=URL)
        page.add_init_script(CAPTURE)
        page.goto(URL)
    else:
        page.evaluate(CAPTURE)
        page.set_content((DIST / "signal.html").read_text(encoding="utf8"))
    page.locator("body.loaded").wait_for()
    check_width(page)
    initial = page.locator(".rendered").all_text_contents()
    check_graph(page, hosted)
    page.select_option("#weight", "Bold")
    assert page.locator("#graph, .rendered, .sample").evaluate_all(
        "els => els.every(e => getComputedStyle(e).fontFamily.startsWith('sigBold'))"
    )
    check_examples(page, hosted)
    page.press("#size", "End")
    assert page.locator("#bars").evaluate("e => getComputedStyle(e).fontSize") == "46px"
    page.click("#reset")
    assert page.input_value("#weight") == "Regular"
    assert page.locator(".rendered").all_text_contents() == initial
    assert page.locator("#rows input:checked").count() == 3
    check_downloads(page)
    for summary in page.locator("details summary").all():
        summary.click()
    for width in (320, 375, 490, 491, 760, 761, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        check_width(page)
        page.click("#reset")
        assert page.locator(".rendered").evaluate_all(
            "els=>els.every(e=>e.scrollWidth<=e.clientWidth+1)"
        ), width


def main():
    files = {URL: WEB / "index.html"}
    for name in ("BeckSignal.zip", "BeckSignal-Regular.ttf", "BeckSignal-Bold.ttf"):
        file = DIST / name
        digest = sha256(file.read_bytes()).hexdigest()[:12]
        directory = "fonts/" if file.suffix == ".ttf" else ""
        key = f"{directory}{file.stem}-{digest}{file.suffix}"
        files[URL + key] = WEB / key
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path="/usr/bin/chromium")
        for width, hosted in [(1280, True), (375, False)]:
            errors = []
            page = browser.new_page(viewport={"width": width, "height": 850},
                                    accept_downloads=True, service_workers="block")
            page.set_default_timeout(12000)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

            def serve(route):
                if hosted and route.request.method == "GET" and route.request.url in files:
                    return route.fulfill(path=files[route.request.url])
                errors.append("Unexpected request to " + route.request.url)
                route.abort()

            page.route("**/*", serve)
            exercise(page, hosted)
            page.close()
            assert not errors, errors
            print(f"{width}px Signal passed for graph input, styling, settings and downloads")
        browser.close()


if __name__ == "__main__":
    main()
