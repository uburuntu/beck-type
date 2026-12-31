"""Review a curved join, remove an unwanted overlap and fit the sign in Chromium."""

import argparse
from base64 import b64encode
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
LABELS = HERE / "labels.json"


def fit(browser, page_path, patch, proofs):
    errors = []
    page = browser.new_page(offline=True, viewport={"width": 1210, "height": 860})
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda req: errors.append(req.url) if req.url.startswith("http") else None)
    page.set_content(page_path.read_text(encoding="utf-8"))
    page.evaluate("document.fonts.ready")

    def check(state, title, name):
        assert page.get_attribute("#reading", "data-check") == state
        assert page.text_content("#fit") == title
        assert page.locator("#lens path").count() == 2
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if proofs:
            page.screenshot(path=proofs / f"{name}.png")

    def adjust(value):
        page.fill("#exact", str(value))
        page.press("#exact", "Enter")

    assert page.evaluate("document.fonts.check('24px Proof')")
    check("review", "Ink overlaps", "before")
    assert page.locator('#pairs [data-check="review"]').count() == 1
    assert page.get_attribute('[data-key="OO"]', "data-check") == "joined"
    adjust(-142)
    check("review", "Gap below 40 units", "hairline")
    assert "0.07 px" in page.text_content("#distance")
    adjust(-89)
    check("clear", "Ink gap ≈ 46.09 units", "fitted")
    assert page.locator("#lens line").count() == 1
    page.click("#before")
    assert page.get_attribute('[data-key="TO"]', "data-check") == "review"
    page.click("#before")
    page.set_viewport_size({"width": 320, "height": 720})
    check("clear", "Ink gap ≈ 46.09 units", "phone")
    page.click('[data-key="OO"]')
    check("joined", "Intentional join", "join")
    adjust(12)
    check("review", "Join opened", "broken")
    page.click("#undo")
    assert page.input_value("#exact") == "-88"
    page.click("#next")
    assert page.input_value("#exact") == "-89"
    page.click('[data-key="ОО"]')
    assert page.text_content("#fit") == "Intentional join"
    page.click("#review")
    with page.expect_download() as info:
        page.click("#download")
    info.value.save_as(patch)
    page.close()
    assert not errors, errors
    submitted = json.loads(patch.read_bytes())
    assert set(submitted) == {"source_sha256", "edits"}
    assert submitted["edits"] == {"TO": {"before": -164, "after": -89}}


def replay(browser, binary, root, proofs):
    def call(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    project = shutil.copytree(HERE / "project", root / "Toovo")
    font = project / call("build", project)["file"]
    before = root / "before.ttf"
    shutil.copyfile(font, before)
    studio = root / "spacing.html"
    call("spacing", project, "--samples", LABELS, studio)
    patch = root / "edit.json"
    fit(browser, studio, patch, proofs)
    sheet = (proofs or root) / "gap.svg"
    report = call("clearance", project, patch, "--samples", LABELS, "--proof", sheet)
    assert not report["concerns"] and not report["protected_scores_moved"]
    assert ET.parse(sheet).getroot().tag == "{http://www.w3.org/2000/svg}svg"
    for line in report["lines"]:
        first, oo = line["pairs"][:2]
        assert abs(first["candidate"]["gap"] - 46.085) < 0.001
        assert oo["join"] and oo["candidate"]["relation"] == "overlap"
    assert font.read_bytes() == before.read_bytes()
    assert report["candidate_sha256"] == call("apply", project, patch)["sha256"]
    assert not call("clearance", project, "--samples", LABELS)["concerns"]
    assert call("compare", before, font)["unchanged"] == 7
    assert call("compare-text", before, font, "ТООВО")["matches"]
    html = (HERE / "sign.html.in").read_text(encoding="utf-8")
    html = html.replace("%FONT%", b64encode(font.read_bytes()).decode("ascii"))
    page = browser.new_page(offline=True, viewport={"width": 1200, "height": 800})
    page.set_content(html)
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.fonts.check('224px Toovo')")
    width = page.locator(".brand").evaluate("el => el.getComputedTextLength()")
    assert abs(width - 3507 * 224 / 1000) < 0.05, width
    if proofs:
        page.screenshot(path=proofs / "sign.png")
    page.close()
    print("Checked curved overlap, 2.85-unit hairline and repaired sign. Both joins held.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default="glyphry")
    parser.add_argument("--proofs", type=Path, help="New folder for browser captures")
    args = parser.parse_args()
    if args.proofs:
        args.proofs.mkdir()
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        replay(browser, args.binary, Path(tmp), args.proofs)
        browser.close()
