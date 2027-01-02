"""Exercise one multi-location plan with a wrong expectation in the middle."""

import json
import os
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from replay import HERE, write

ACTION = HERE.parents[1] / ".github/actions/glyphry-review/report.py"


def check(root):
    original = root / "Original.ttf"
    changed = root / "Short.ttf"
    samples = write(root / "Review-lines.json", ["FLEECE", "Ёлочка", "PrivateSelvedge"])
    for good in (True, False):
        plan = {
            "version": 2,
            "axis": "wght",
            "cases": [
                {"at": [400] if good else [400, 475], "expect": {"version": 1}},
                {
                    "at": ([475] if good else []) + [500, 550, 600, 625, 700],
                    "expect": json.loads((HERE / "revision.json").read_bytes()),
                },
            ],
        }
        tag = "Approved" if good else "Review"
        file = write(root / f"{tag}.json", plan)
        md = root / f"{tag}.md"
        env = dict(
            os.environ,
            REVIEW_BEFORE=str(original),
            REVIEW_AFTER=str(changed),
            REVIEW_PLAN=str(file),
            REVIEW_SAMPLES=str(samples),
            GITHUB_STEP_SUMMARY=str(md),
        )
        proc = subprocess.run(
            [sys.executable, "-I", ACTION], env=env, check=False, capture_output=True
        )
        assert proc.returncode == int(not good) and not proc.stdout and not proc.stderr
        summary = md.read_text()
        assert not any(
            x in summary for x in ("PrivateSelvedge", "FLEECE", "Ёлочка", str(root))
        )
        assert ("7 of 7 matched" if good else "6 of 7 matched") in summary
        assert ("Unexpected redraws (4)" in summary) == (not good)
    page = root / "Check.html"
    proc = subprocess.run(
        [
            "glyphry",
            "check",
            original,
            changed,
            file,
            "--samples",
            samples,
            "--proof",
            page,
        ],
        check=False,
        capture_output=True,
    )
    assert (
        proc.returncode == 1
        and not proc.stderr
        and b"PrivateSelvedge" not in proc.stdout
    )
    reports = json.loads(proc.stdout)["locations"]
    assert [i for i, r in enumerate(reports) if not r["matches"]] == [1]
    with sync_playwright() as api:
        browser = api.chromium.launch()
        for width in (360, 1280):
            tab = browser.new_page(
                offline=True, viewport={"width": width, "height": 900}
            )
            tab.goto(page.as_uri())
            assert "wght 475" in tab.inner_text("#instance")
            assert tab.locator("#stops button.bad").count() == 1
            tab.locator("#list button").filter(has_text="F").first.click()
            for i in (0, 5, 6):
                tab.locator("#stops button").nth(i).click()
                assert tab.inner_text("#item") == "F"
                assert tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
                old, new = tab.locator("#draw path").evaluate_all(
                    "(items)=>items.map(item=>item.getAttribute('d'))"
                )
                assert (old == new) == (i == 0)
            tab.select_option("#scope", "samples")
            tab.locator("#list button").nth(1).click()
            tab.locator("#stops button").first.click()
            assert tab.inner_text("#item") == "Ёлочка"
            tab.close()
        browser.close()


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
