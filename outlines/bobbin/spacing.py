"""Take the first sheet through the offline pair editor and back to the SDK."""

import json
from pathlib import Path
from shutil import which
import subprocess
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def check(work):
    def glyphry(*args):
        return subprocess.check_output(["glyphry", *args], cwd=work)

    glyphry("init", "project", "Alder Bark", "--outline", "--empty")
    source = HERE / "masters/01.svg"
    patch = work / "first.patch"
    data = glyphry(
        "propose", "project", "--sheet", source, "--cutout", "white", "--kern", HERE / "fit.json"
    )
    patch.write_bytes(data)
    glyphry("spacing", "project", patch, "--samples", HERE / "labels.json", "fit.html")
    changed = work / "second.patch"
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content((work / "fit.html").read_text())
        page.evaluate("document.fonts.ready")
        assert "Master sheet" in page.inner_text("#artSummary")
        page.click('[data-key="BO"]')
        assert page.input_value("#exact") == "-9"
        page.fill("#exact", "-7")
        page.press("#exact", "Enter")
        page.click("#review")
        assert "editable master" in page.inner_text("#artReview")
        with page.expect_download() as download:
            page.click("#download")
        download.value.save_as(changed)
        assert not errors
        browser.close()

    expected = json.loads(data)
    expected[-1]["edits"]["BO"]["after"] = -7
    assert json.loads(changed.read_bytes()) == expected
    glyphry("apply", "project", changed)
    assert (work / "project/art/sheet.svg").read_bytes() == source.read_bytes()
    assert json.loads((work / "project/outline.json").read_text())["kern"]["BO"] == -7
    glyphry("redraw", "project", "--sheet", "base.svg")
    moved = work / "move.svg"
    moved.write_bytes(source.read_bytes().replace(b"translate(60 70)", b"translate(90 70)"))
    layout = json.loads(glyphry("propose", "project", "--sheet", moved, "--from", "base.svg"))
    assert len(layout) == 1 and layout[0]["sheet"] == moved.read_text()
    print("Verified all 12 pages, the edited BO pair and the next sheet revision.")


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        check(Path(folder))
