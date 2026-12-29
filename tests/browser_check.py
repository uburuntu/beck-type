"""Run with system Python after building dist/pairwise.html. No HTTP server needed."""

import io
import json
from pathlib import Path

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright


DEMO = Path(__file__).resolve().parents[1] / "dist" / "pairwise.html"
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
        assert font["name"].getBestFamilyName()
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
    page.evaluate("""async () => {
      await new Promise(requestAnimationFrame);
      await document.fonts.ready;
      await new Promise(requestAnimationFrame);
    }""")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Horizontal overflow"
    assert page.evaluate("![...document.fonts].some(f => f.status === 'error')"), "Font load error"


def exercise(page, width):
    page.set_viewport_size({"width": width, "height": 890})
    page.set_content(DEMO.read_text(encoding="utf8"))
    settle(page)
    assert page.locator("#font-name option").count() == 8
    page.select_option("#font-name", index=2)
    page.fill("#sample", SAMPLE)
    choices = page.locator('input[type="checkbox"][data-choice]')
    assert choices.count() == 4
    previous = None
    for base in ("inter", "ss3"):
        page.select_option("#base", base)
        settle(page)
        before, original_font = inspect_export(page, base)
        if previous is not None:
            assert previous != original_font, "Base switch did not affect the font"
        for index in range(choices.count()):
            choices.nth(index).evaluate("(input) => input.click()")
        settle(page)
        page.locator("#original").hover()
        page.mouse.down()
        settle(page)
        assert page.locator("#original").get_attribute("aria-pressed") == "true"
        page.mouse.up()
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

        def reject_external(route):
            errors.append("Unexpected request to " + route.request.url)
            route.abort()

        context.route("**://**", lambda r: r.continue_() if r.request.url == DEMO.as_uri() else reject_external(r))
        for width in (375, 1280):
            page = context.new_page()
            page.set_default_timeout(7000)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            exercise(page, width)
            page.close()
            assert not errors, errors
            print(f"{width}px passed for both bases, profiles and static TTF files")
        context.close()
        browser.close()


if __name__ == "__main__":
    main()
