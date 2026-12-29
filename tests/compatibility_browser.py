"""Run python3 tests/compatibility_browser.py after ./beck build --family wayline."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

from calibration_browser import check_width


ROOT = Path(__file__).resolve().parents[1]
PLEX = ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf"
INCONSOLATA = ROOT / "vendor/inconsolata/Inconsolata[wdth,wght].ttf"
WAYLINE = ROOT / "dist/BeckWayline-Regular.ttf"


def render(page, *files):
    with TemporaryDirectory() as temp:
        result = json.loads(subprocess.check_output(
            [ROOT / "beck", "compatibility", *files, "--out", temp], cwd=ROOT
        ))
        report = json.loads((Path(temp) / "compatibility.json").read_bytes())
        html = (Path(temp) / "compatibility.html").read_text(encoding="utf8")
    assert result["sources"] == report["sources"]
    assert "@font-face" not in html and "base64," not in html
    page.set_content(html)
    assert page.evaluate("document.fonts.size === 0")
    assert page.locator("#family option").count() == len(files)
    return report["sources"]


def check_selected(page, source, feature, token):
    record = source["features"][feature]
    expected = record["tokens"][token]
    assert page.input_value("#feature") == feature
    assert page.input_value("#token") == token
    assert page.locator("#result").get_attribute("data-status") == record["status"]
    assert page.locator("#digest").inner_text() == source["sha256"]
    assert page.locator("#matrix [aria-pressed=true]").count() == 1
    for field, name in (("shaped", "shaped"), ("nominal", "nominal"), ("dlig_on", "dlig"), ("calt_off", "calt")):
        assert page.locator(f"#{name} span").all_text_contents() == expected.get(field, []), (field, token)
    for character, metric in record["metrics"].items():
        row = page.get_by_role("cell", name=character, exact=True).locator("..")
        assert row.locator("td").all_text_contents() == [
            character, metric["glyph"], str(metric["advance"]), str(metric["lsb"])
        ]
    check_width(page)


def exercise(page):
    plex, inconsolata, wayline = render(page, PLEX, INCONSOLATA, WAYLINE)
    check_selected(page, plex, "wayline.arrows", "-->")
    assert "600 units" in page.inner_text("#summary")
    assert not page.is_visible("#advisory")
    page.select_option("#token", "<-->")
    page.select_option("#family", index=1)
    check_selected(page, inconsolata, "wayline.arrows", "<-->")
    assert "dlig" in page.inner_text("#advisory") and page.locator("#dlig .changed").count()
    assert "500 units" in page.inner_text("#summary")
    page.select_option("#feature", "signal.bars")
    assert page.locator("#token option").count() == 11
    check_selected(page, inconsolata, "signal.bars", "[#######---]")
    assert not page.is_visible("#advisory")
    page.select_option("#feature", "signal.sparks")
    page.select_option("#token", "[9876543210]")
    check_selected(page, inconsolata, "signal.sparks", "[9876543210]")
    for width in (320, 375, 560, 561, 768, 790, 791, 980, 981, 1280):
        page.set_viewport_size({"width": width, "height": 850})
        check_width(page)
    page.set_viewport_size({"width": 375, "height": 800})
    page.get_by_role("button", name="Beck Wayline · 400, Wayline arrows, Conflict").click()
    check_selected(page, wayline, "wayline.arrows", "-->")
    assert "GSUB" in page.inner_text("#summary") and "ss06" in page.inner_text("#summary")
    assert page.locator("#token").evaluate("el => el === document.activeElement")
    page.select_option("#feature", "signal.status")
    page.select_option("#token", "(!)")
    check_selected(page, wayline, "signal.status", "(!)")


def exercise_synthetic(page):
    # A free tag can still be incompatible when the source consumes two cells.
    hostile_name = "</script><img src=unexpected>"
    with TemporaryDirectory() as temp, TTFont(PLEX) as font:
        addOpenTypeFeaturesFromString(font, "feature calt { sub hyphen hyphen by equal; } calt;")
        for record in font["name"].names:
            if record.nameID in (1, 16):
                record.string = hostile_name.encode(record.getEncoding())
        path = Path(temp) / "fixture.ttf"
        font.save(path)
        source, = render(page, path)
    check_selected(page, source, "wayline.arrows", "-->")
    assert hostile_name in page.inner_text("#source") and not page.locator("img").count()
    assert "ss06 is free" in page.inner_text("#summary")
    assert "grouping changes" in page.inner_text("#summary")
    assert page.locator("#shaped .changed").count()
    assert "calt" in page.inner_text("#token-note") and "0, 2" in page.inner_text("#token-note")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path="/usr/bin/chromium")
        for test in (exercise, exercise_synthetic):
            errors = []
            page = browser.new_page(service_workers="block")
            page.set_default_timeout(4500)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.route("**/*", lambda route: (errors.append(route.request.url), route.abort()))
            test(page)
            page.close()
            assert not errors, errors
        browser.close()
    print("Compatibility reports passed offline checks for selection, conflicts, metrics, safety and layout")
