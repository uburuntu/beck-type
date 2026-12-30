"""Run python3 tests/diff_browser.py after building Wayline and Signal."""

import json
from pathlib import Path
import shutil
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


def comparison(browser, before, after, *options):
    with TemporaryDirectory() as temp:
        result = json.loads(subprocess.check_output(
            [ROOT / "beck", "diff", before, after, *options, "--out", temp]
        ))
        report = json.loads((Path(temp) / "diff.json").read_bytes())
        html = (Path(temp) / "diff.html").read_text(encoding="utf8")
    assert result["summary"] == report["summary"]

    errors = []
    page = browser.new_page(service_workers="block")
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", lambda route: (errors.append(route.request.url), route.abort()))
    page.set_content(html)
    page.evaluate("document.fonts.ready")
    assert page.evaluate("[...document.fonts].every(f => f.status === 'loaded')")
    return page, report, errors


def exercise(browser, before, after, tag, expected):
    page, report, errors = comparison(browser, before, after, "--feature", tag)
    assert report["summary"]["changed_clusters"] == expected
    assert report["summary"]["position_changes"] == report["summary"]["width_changes"] == 0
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


def long_lines(browser):
    sample = "A long  line with <tags> & spaces. " * 6 + "\n\n" + "aaaa0000" * 24
    page, report, errors = comparison(browser, PLEX, PLEX, "--feature", "zero", "--text", sample)
    assert report["summary"]["changed_clusters"] == sample.count("0")
    assert [line["before_width"] for line in report["lines"]] == [len(s) * 600 for s in sample.split("\n")]
    wrap = page.get_by_role("checkbox", name="Wrap long lines")
    assert not wrap.is_checked()
    first, second = page.locator(".plot").first.locator("pre").all()
    assert first.evaluate("el => el.scrollWidth > el.clientWidth")
    assert page.get_by_text("Scroll horizontally").first.is_visible()
    first.press("ArrowRight")
    page.wait_for_function("""() => {
        const [a,b] = document.querySelectorAll('.plot pre');
        return a.scrollLeft > 0 && a.scrollLeft === b.scrollLeft;
    }""")
    wrap.press("Space")
    assert page.locator("#wrap-note").is_visible()
    previous = 0
    for width in (1280, 320):
        page.set_viewport_size({"width": width, "height": 850})
        page.wait_for_function("n => document.querySelector('pre').querySelectorAll('br').length > n",
                               arg=previous)
        previous = first.locator("br").count()
        assert page.locator("pre").evaluate_all(
            "els => els.every(pre => pre.scrollWidth <= pre.clientWidth && pre.scrollLeft === 0)"
        )
        check_width(page)
        assert not page.locator(".hint:visible").count()
        assert page.locator("pre").all_text_contents() == [sample] * 10
        assert first.inner_html() == second.inner_html()
    for view in ("Before", "After", "Both"):
        page.get_by_role("button", name=view).click()
        assert page.locator("pre:visible").all_text_contents() == [sample] * (10 if view == "Both" else 5)
    wrap.uncheck()
    assert not page.locator("pre br").count() and page.locator(".hint:visible").count() == 10
    assert page.locator("pre").all_text_contents() == [sample] * 10
    check_width(page)
    page.close()
    assert not errors, errors

    # Proportional text must break at the same positions as its fixed-width counterpart.
    page, report, errors = comparison(browser, PLEX, ROOT / "vendor/inter/roman.ttf", "--text", sample)
    assert report["summary"]["width_changes"]
    page.set_viewport_size({"width": 320, "height": 850})
    page.get_by_role("checkbox", name="Wrap long lines").check()
    for pair in page.locator(".plot").all():
        before, after = pair.locator("pre").all()
        assert before.locator("br").count() and before.inner_html() == after.inner_html()
        assert before.bounding_box()["height"] == after.bounding_box()["height"]
    check_width(page)
    page.close()
    assert not errors, errors
    print("Long comparisons passed keyboard scrolling, paired wrapping, resizing and exact text recovery")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path=shutil.which("chromium"))
        long_lines(chromium)
        exercise(chromium, WAYLINE, WAYLINE, "ss06", 12)
        for feature, changes in (("ss07", 12), ("ss08", 12), ("ss09", 9)):
            exercise(chromium, PLEX, SIGNAL, feature, changes)
        chromium.close()
