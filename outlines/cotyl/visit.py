"""A phone and desktop visitor can try names and take either editable cut offline."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from replay import ORIGINAL, REVISED, run


def visit(browser, root, width):
    page = browser.new_page(viewport={"width": width, "height": 884}, offline=True)
    errors = []
    requests = []
    page.on("pageerror", lambda e: errors.append(e))
    page.on("request", lambda r: requests.append(r.url))
    page.goto((root / "Try.html").as_uri())
    page.evaluate("document.fonts.ready")
    assert page.evaluate(
        "document.fonts.check('22px Soft') && document.fonts.check('22px Cut')"
    )
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.locator("#themes button").last.click()
    assert (
        page.inner_text("#primary") == "Ember"
        and page.inner_text("#secondary") == "Уголёк"
    )
    page.fill("#first", "Local poppy")
    page.fill("#second", "Семена")
    page.locator("#themes button").first.click()
    assert page.inner_text("#primary") == "Local poppy"
    page.fill("#first", "Case @")
    assert page.inner_text("#primary") == "" and "U+0040" in page.inner_text("#message")
    assert page.inner_text("#secondary") == "Семена"
    page.fill("#first", "A" * 40)
    assert "shorter" in page.inner_text("#message")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.fill("#first", "Local poppy")
    page.locator("summary").click()
    drawings = []
    for cut, kit, expected in [(0, "Handoff", ORIGINAL), (1, "Revised", REVISED)]:
        page.locator("#cuts button").nth(cut).click()
        assert expected[:8] in page.text_content("#caption")
        assert (
            "wedge" in page.input_value("#brief")
        ) and "independent seed" in page.input_value("#brief")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        drawings.append(page.locator("#primary").screenshot())
        if not cut:
            page.fill("#brief", "Keep my local brief.")
        with page.expect_download() as info:
            page.locator("#save").click()
        downloaded = root / (str(width) + "-" + info.value.suggested_filename)
        info.value.save_as(downloaded)
        assert downloaded.read_bytes() == (root / (kit + ".html")).read_bytes()
        assert b"Local poppy" not in downloaded.read_bytes()
        if width == 390:
            unpacked = run("unpack", downloaded, root / ("Downloaded-" + kit))
            assert unpacked["sha256"] == expected and unpacked["independent"] == ["0"]
    assert drawings[0] != drawings[1]
    page.locator("#cuts button").first.click()
    assert page.input_value("#brief") == "Keep my local brief."
    assert requests == [(root / "Try.html").as_uri()], requests
    assert not errors, errors
    print(width, "both downloads identical to source, no network requests")
    page.close()


def main(root):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in (320, 390, 760, 1340):
            visit(browser, root, width)
        browser.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
