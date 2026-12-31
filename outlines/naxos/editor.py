"""Fit the new omicron in the editor and reproduce the combined proposal."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess

from playwright.sync_api import sync_playwright

LABELS = Path(__file__).with_name("labels.json")


def fit(root, binary):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    project = root / "before"
    drawing = root / "drawing.json"
    expected = json.loads((root / "patch.json").read_bytes())
    assert expected[0] == json.loads(drawing.read_bytes())
    html = root / "fit.html"
    run("spacing", project, drawing, "--samples", LABELS, html)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(offline=True, viewport={"width": 1192, "height": 890})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "request", lambda req: errors.append(req.url) if req.url.startswith("http") else None
        )
        page.set_default_timeout(5000)

        def open_editor(path):
            # Start a fresh document when reopening a proposed drawing.
            page.goto("about:blank")
            page.set_content(path.read_text(encoding="utf-8"))
            page.evaluate("document.fonts.ready")
            assert sorted(page.evaluate("Array.from(document.fonts, f=>[f.family,f.status])")) == [
                ["Baseline", "loaded"],
                ["Proof", "loaded"],
            ]
            assert page.is_visible("#pendingArt") and "Ο" in page.text_content("#artSummary")
            assert page.input_value("#sample") == "ΝΑΞΟΣ"

        def save(name):
            page.click("#review")
            assert "U+039F" in page.text_content("#artReview")
            with page.expect_download() as saved:
                page.click("#download")
            output = root / name
            saved.value.save_as(output)
            return output

        open_editor(html)
        assert page.input_value("#exact") == "-36"
        assert page.text_content("#fit") == "Gap below 36 units"
        assert "33.43" in page.text_content("#distance")
        page.screenshot(path=root / "drawing.png")
        page.click("#before")
        assert page.text_content("#fit") == "Ink gap ≈ 46.36 units"
        assert (
            page.evaluate("getComputedStyle(document.querySelector('#large i')).fontFamily")
            == "Baseline"
        )
        page.click("#before")
        assert page.text_content("#fit") == "Gap below 36 units"
        assert json.loads(save("art-only.json").read_bytes()) == expected[0]
        for key, n in [("ΟΣ", -20), ("ΞΟ", -16)]:
            page.click(f'[data-key="{key}"]')
            page.fill("#exact", str(n))
            page.press("#exact", "Enter")
            assert page.get_attribute("#reading", "data-check") == "clear"
        assert page.text_content("#changesCount") == "3"
        page.screenshot(path=root / "fitted.png")
        page.set_viewport_size({"width": 320, "height": 720})
        assert page.evaluate("document.documentElement.scrollWidth") == 320
        page.screenshot(path=root / "fitted-phone.png")
        patch = save("edited.json")
        assert json.loads(patch.read_bytes()) == expected
        reopened = root / "return.html"
        run("spacing", project, patch, "--samples", LABELS, reopened)
        open_editor(reopened)
        assert page.input_value("#exact") == "-16"
        page.click("#before")
        assert page.input_value("#exact") == "-29" and page.is_disabled("#exact")
        page.click("#before")
        assert page.input_value("#exact") == "-16" and not page.is_disabled("#exact")
        assert save("accepted.json").read_bytes() == patch.read_bytes()
        assert not errors, errors
        browser.close()
    trial = root / "editor-font"
    report = run("preview", project, patch, "--fonts", trial)
    font = report["file"]
    assert (trial / font).read_bytes() == (root / "after" / font).read_bytes()
    print("The saved drawing and both pair edits reproduced the accepted stamp.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="New output from replay.py")
    parser.add_argument("--binary", default="glyphry")
    args = parser.parse_args()
    fit(args.root, args.binary)
