"""Exercise the generated drawing page in Chromium and apply real patches."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
BIN = ROOT.parent / "target/debug/glyphry"


def run(*args, conflict=False):
    result = subprocess.run([BIN, *args], capture_output=True)
    if conflict:
        assert result.returncode == 1 and "conflict" in json.loads(result.stderr)["error"]
        return
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
    work = Path(tmp)
    project = work / "pip"
    shutil.copytree(ROOT / "pip", project)
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 1120, "height": 930})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: errors.append(req.url) if req.url.startswith("http") else None)

    def open_studio(name):
        file = work / name
        run("studio", project, file)
        page.goto("about:blank")
        page.set_content(file.read_text())
        page.wait_for_selector("#tiles button")
        assert not errors, errors

    def save():
        with page.expect_download() as event:
            page.click("#save")
        patch = work / event.value.suggested_filename
        event.value.save_as(patch)
        return patch

    open_studio("first.html")
    grid = page.locator("#grid")
    grid.focus()
    page.keyboard.press("Space")
    assert page.is_enabled("#save")
    page.click("#undo")
    assert page.is_disabled("#save")
    box = grid.bounding_box()
    cell = box["height"] / 16
    for y in [7.5, 8.5]:
        page.mouse.move(box["x"] + 3.5 * cell, box["y"] + y * cell)
        page.mouse.down()
        page.mouse.move(box["x"] + 4.5 * cell, box["y"] + y * cell)
        page.mouse.up()
    if len(sys.argv) > 1:
        page.screenshot(path=sys.argv[1], full_page=True)
    patch = save()
    source = project / "art.json"
    original = json.loads(source.read_text())
    assert json.loads(patch.read_text())["after"] == json.loads((project / "alt.json").read_text())
    original["!"][10:12] = [".##", ".##"]
    source.write_text(json.dumps(original))
    run("apply", project, patch)
    assert (project / "PipOrchard.ttf").read_bytes() == (project / "revised.ttf").read_bytes()
    run("apply", project, patch, conflict=True)
    open_studio("second.html")
    assert page.evaluate('rows[7]') == "##.##.##"
    page.click('[title="U+004F"]')
    assert "Shared" in page.inner_text("#status")
    grid.press("Space")
    assert page.is_disabled("#save")
    page.click('[title="U+041E"]')
    grid.press("Space")
    run("apply", project, save())
    new = json.loads(source.read_text())
    assert new["O"] == original["O"] and new["О"][0].startswith("#")
    page.set_viewport_size({"width": 360, "height": 780})
    page.fill("#new", "◆")
    page.click("#add")
    grid.press("Space")
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
    run("apply", project, save())
    assert json.loads(source.read_text())["◆"][0] == "#......."
    assert not errors, errors
    print(browser.version, "isolated studio, redrawing, alias, addition and conflict passed")
