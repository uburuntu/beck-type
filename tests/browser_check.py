"""Run after building both proof and site. Serve the latter from an isolated test URL."""

import io
import re
import json
from pathlib import Path

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright


DEMO = Path(__file__).resolve().parents[1] / "dist" / "pairwise.html"
SITE = DEMO.parent / "site"
TEST_URL = "https://specimen.test/beck-type/"
PAIRWISE = SITE / "pairwise"
PAIRWISE_URL = TEST_URL + "pairwise/"
PRIVATE = "PrivateSampleX7Z"
SAMPLE = f"Ill01   modern modem   a g I l 0 1   {PRIVATE}"


def download(page, selector):
    with page.expect_download() as event:
        page.locator(selector).click()
    item = event.value
    assert not item.failure(), item.failure()
    return item.path().read_bytes()


def inspect_export(page, base):
    raw = download(page, "#save-profile")
    assert PRIVATE.encode() not in raw, "Pasted text leaked into a profile"
    profile = json.loads(raw)
    assert profile["version"] == 1 and profile["base"] == base, profile
    assert isinstance(profile["choices"], dict) and len(profile["choices"]) == 4
    settings = page.locator("[data-choice]").evaluate_all(
        "all => Object.fromEntries(all.map(e => [e.dataset.choice,e.checked]))"
    )
    assert profile["choices"] == settings
    payload = download(page, "#save-ttf")
    assert payload.startswith(b"\x00\x01\x00\x00"), "Expected a TrueType sfnt"
    assert PRIVATE.encode() not in payload and PRIVATE.encode("utf-16-be") not in payload
    with TTFont(io.BytesIO(payload), checkChecksums=2) as font:
        assert "fvar" not in font and "glyf" in font
        assert font["name"].getBestFamilyName() == page.locator("#family").inner_text()
        assert "r.pairwise" in font.getGlyphOrder()
        assert payload == bytes(page.evaluate("async () => [...await bytes($('base').value,bits(false))]"))
        assert "SIL OPEN FONT LICENSE" in font["name"].getDebugName(13)
        cmap = font.getBestCmap()
        for char in "01Ilagmnor":
            glyph = cmap[ord(char)]
            assert glyph != ".notdef" and font["hmtx"][glyph][0] > 0
            assert font["glyf"][glyph].numberOfContours != 0, char
        # Ignore timestamps and family metadata when checking that choices affected rendering.
        tables = tuple(font.getTableData(k) for k in ("glyf", "cmap", "GSUB", "GPOS") if k in font)
    return profile["choices"], tables


def settle(page):
    page.wait_for_function("document.querySelector('#family').textContent && !document.querySelector('#save-ttf').disabled")
    page.evaluate("""async () => {
      await new Promise(requestAnimationFrame);
      await document.fonts.ready;
      await new Promise(requestAnimationFrame);
    }""")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Horizontal overflow"
    assert page.evaluate("![...document.fonts].some(f => f.status === 'error')"), "Font load error"


def exercise(page, width, online):
    page.set_viewport_size({"width": width, "height": 890})
    if online:
        page.goto(PAIRWISE_URL)
    else:
        page.set_content(DEMO.read_text(encoding="utf8"))
    page.locator("#manual-link").click()
    settle(page)
    assert page.locator("main").count() == 1
    assert page.get_by_role("heading", level=1).inner_text() == "Beck Pairwise"
    assert page.locator(".optics").bounding_box()["width"] > width * 0.48
    assert page.locator(".words").evaluate("e=>e.scrollWidth <= e.clientWidth+1")
    assert page.locator(".strip").evaluate("e=>e.scrollWidth <= e.clientWidth+1")
    page.fill("#sample", SAMPLE)
    page.click("#another")
    assert page.input_value("#sample") != SAMPLE
    page.click("#my-text")
    assert page.input_value("#sample") == SAMPLE
    groups = page.get_by_role("radiogroup")
    assert groups.count() == 4
    previous = None
    for base in ("inter", "ss3"):
        page.select_option("#base", base)
        settle(page)
        before, original_font = inspect_export(page, base)
        if previous is not None:
            assert previous != original_font, "Base switch did not affect the font"
        for i in range(groups.count()):
            groups.nth(i).locator("input:not(:checked)").click()
        settle(page)
        # Compare actual pixels of the two words with and without the new shoulder.
        modern = page.locator(".words span").first
        modem = page.locator(".words span").last
        before_rn, before_m = modern.screenshot(), modem.screenshot()
        page.locator("#original").click()
        settle(page)
        assert page.locator("#original").get_attribute("aria-pressed") == "true"
        assert modern.screenshot() != before_rn, "Contextual r did not render"
        assert modem.screenshot() == before_m, "Control word moved or changed"
        page.locator("#original").press("Space")
        settle(page)
        assert page.locator("#original").get_attribute("aria-pressed") == "false"
        assert page.input_value("#sample") == SAMPLE
        after, previous = inspect_export(page, base)
        assert before.keys() == after.keys() and all(before[k] != after[k] for k in before)
        assert original_font != previous, "Letterform settings only changed metadata"
        saved = json.dumps({"version": 1, "base": base, "choices": before}).encode()
        page.locator("#profile-file").set_input_files(
            {"name": "saved.json", "mimeType": "application/json", "buffer": saved}
        )
        settle(page)
        assert inspect_export(page, base) == (before, original_font)
        assert page.input_value("#sample") == SAMPLE
    page.locator("#profile-file").set_input_files(
        {"name": "bad.json", "mimeType": "application/json", "buffer": b"{}"}
    )
    page.locator("#alert").wait_for(state="visible")
    assert page.evaluate("[...document.fonts].some(f => f.status === 'loaded')")


def main():
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        context = browser.new_context(accept_downloads=True, service_workers="block")

        def serve(route):
            url = route.request.url
            if url == PAIRWISE_URL:
                return route.fulfill(path=PAIRWISE / "index.html")
            if url.startswith(PAIRWISE_URL) and re.fullmatch(
                r"fonts/(inter|ss3)-[01]{4}-[0-9a-f]{12}\.ttf", url[len(PAIRWISE_URL):]
            ):
                return route.fulfill(path=PAIRWISE / url[len(PAIRWISE_URL):], content_type="font/ttf")
            errors.append("Unexpected request to " + url)
            route.abort()

        for width, online in [(375, False), (1280, True)]:
            page = context.new_page()
            page.set_default_timeout(12000)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            if online:
                page.route("**://**", serve)
            else:
                page.route("**://**", lambda r: (errors.append("Offline request"), r.abort()))
            exercise(page, width, online)
            for extra in [320, 768, 800, 1024, 1440]:
                page.set_viewport_size({"width": extra, "height": 900})
                settle(page)
                assert page.locator(".optics").bounding_box()["width"] > extra * 0.48
                assert page.locator(".words").evaluate("e=>e.scrollWidth <= e.clientWidth+1")
            page.close()
            assert not errors, errors
            print(f"{width}px passed for both bases, glyph comparisons, profiles and static TTF files")
        context.close()
        browser.close()


if __name__ == "__main__":
    main()
