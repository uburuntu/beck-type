"""Run python3 tests/diff_browser.py after building Wayline and Signal."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from browser_check import SITE
from calibration_browser import check_width


DIST = SITE.parent
ROOT = DIST.parent
PLEX = ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf"
WAYLINE = DIST / "BeckWayline-Regular.ttf"
SIGNAL = DIST / "BeckSignal-Regular.ttf"


def exercise(browser, before, after, tag, expected):
    with TemporaryDirectory() as temp:
        result = json.loads(subprocess.check_output(
            [ROOT / "beck", "diff", before, after, "--feature", tag, "--out", temp]
        ))
        report = json.loads((Path(temp) / "diff.json").read_bytes())
        html = (Path(temp) / "diff.html").read_text(encoding="utf8")
    assert result["summary"] == report["summary"]
    assert result["summary"]["changed_clusters"] == expected
    assert result["summary"]["position_changes"] == result["summary"]["width_changes"] == 0

    errors = []
    page = browser.new_page(service_workers="block")
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", lambda route: (errors.append(route.request.url), route.abort()))
    page.set_content(html)
    page.evaluate("document.fonts.ready")
    assert page.evaluate("[...document.fonts].every(f => f.status === 'loaded')")
    assert page.locator("tbody tr").count() == expected
    sample = "\n".join(row["text"] for row in report["lines"])
    assert page.locator("pre:visible").all_text_contents() == [sample] * 10
    # Both sides occupy the same pixels when shown one at a time.
    views = []
    for mode in ("Before", "After"):
        page.get_by_role("button", name=mode).click()
        visible = page.locator("pre:visible")
        assert visible.count() == 5
        views.append(visible.first.screenshot())
    assert views[0] != views[1], tag
    page.get_by_role("button", name="Both").click()
    assert page.locator("pre:visible").count() == 10
    for width in (320, 375, 700, 768, 1024, 1280):
        page.set_viewport_size({"width": width, "height": 850})
        check_width(page)
        if width >= 768:
            assert page.locator("pre").evaluate_all(
                "els => els.every(el => el.scrollWidth <= el.clientWidth)"
            ), f"Clipped {tag} comparison at {width}px"
    page.close()
    assert not errors, errors
    print(f"{tag} passed offline comparison, text, pixels and layout")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path="/usr/bin/chromium")
        exercise(chromium, WAYLINE, WAYLINE, "ss06", 12)
        for feature, changes in (("ss07", 12), ("ss08", 12), ("ss09", 9)):
            exercise(chromium, PLEX, SIGNAL, feature, changes)
        chromium.close()
