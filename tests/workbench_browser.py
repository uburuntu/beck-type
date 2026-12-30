"""Use the generated editor offline, then inspect the actual downloads."""
from io import BytesIO
import json
from pathlib import Path
import shutil
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

from browser_check import PRIVATE, SITE, TEST_URL, download


ROOT = Path(__file__).resolve().parents[1]
DONOR = ROOT / "vendor/plexmono"
NAME = "Garden Mono"


def inspect(data, project):
    def glyph(font, char):
        return font.getBestCmap()[ord(char)]

    def shape(font, char):
        return font["glyf"][glyph(font, char)].getCoordinates(font["glyf"])

    with TTFont(BytesIO(data), checkChecksums=2) as font, TTFont(DONOR / "IBMPlexMono-Regular.ttf") as source:
        assert font["name"].getBestFamilyName() == project["name"]
        assert font.getBestCmap().keys() == source.getBestCmap().keys()
        for char, edit in project["edits"].items():
            assert list(map(list, shape(font, char)[0])) == edit["points"]
            assert shape(font, char) != shape(source, char)
            assert font["hmtx"][glyph(font, char)][0] == 600
        for char in set("áäğbOH0") - project["edits"].keys():
            assert shape(font, char) == shape(source, char), char


def open_project(page, data):
    page.set_input_files("#file", {"name": "trial.beck", "mimeType": "application/octet-stream",
                                   "buffer": data})


def check(page):
    page.wait_for_selector("#export:enabled")
    assert page.locator("#grid .char").count() == 95
    for char in ("i", "]", "g"):
        page.click(f'#grid [data-char="{char}"]')
        assert page.evaluate("""() => {
          const box = document.querySelector('#canvas').getBoundingClientRect();
          return [...document.querySelectorAll('#handles [data-index]')].every(p => {
            const r = p.getBoundingClientRect();
            return r.top > box.top && r.bottom < box.bottom;
          });
        }""")
    page.click("[data-filter=alts]")
    assert set(page.locator("#grid .char").all_text_contents()) == set("ag0ß")
    page.click("#overlay")
    assert page.is_visible("#ghost")
    page.click("#more")
    assert page.inner_text("#fit") == "125%"
    page.click("#fit")
    x = int(page.input_value("#px"))
    box = page.locator("#handles .picked").bounding_box()
    a, b = box["x"]+box["width"]/2, box["y"]+box["height"]/2
    page.mouse.move(a, b)
    page.mouse.down()
    page.mouse.move(a-15, b, steps=4)
    page.mouse.up()
    moved = int(page.input_value("#px"))
    assert moved < x
    page.keyboard.press("Control+z")
    assert int(page.input_value("#px")) == x
    page.keyboard.press("Control+Shift+z")
    assert int(page.input_value("#px")) == moved
    page.press("#canvas", "Shift+ArrowRight")
    assert int(page.input_value("#px")) == moved+10
    assert page.evaluate("document.activeElement.id") == "canvas"
    page.keyboard.press("]")
    assert page.inner_text("#unicode") == "U+0067"
    assert page.locator("#handles .picked").get_attribute("data-index") == "1"
    page.fill("#py", "999")
    page.press("#py", "Enter")
    assert page.input_value("#py") != "999"
    page.fill("#draft", "gag " + PRIVATE)
    page.press('#grid [data-char="g"]', "ArrowLeft")
    assert page.inner_text("#unicode") == "U+0061"
    page.locator("#variants button").nth(1).click()
    width = int(page.input_value("#width"))
    page.press("#width", "ArrowLeft")
    assert int(page.input_value("#width")) == width-1
    page.click("[data-filter=changed]")
    assert page.locator("#grid .char").all_text_contents() == ["a", "g"]
    page.click("#project-name")
    page.fill("#name", "Plex")
    page.press("#name", "Enter")
    assert "reserved" in page.inner_text("#error")
    page.fill("#name", NAME)
    page.press("#name", "Enter")
    assert not page.is_visible("#popup")
    page.wait_for_selector("#export:enabled")
    assert page.input_value("#draft") == "gag " + PRIVATE
    image = page.locator("#draft").screenshot()
    page.click("[data-mode=original]")
    assert page.locator("#draft").screenshot() != image
    page.click("[data-mode=both]")
    assert page.inner_text("#reference") == page.input_value("#draft")
    page.click("[data-mode=design]")
    assert page.locator("#draft").screenshot() == image
    project_data = download(page, "#save")
    project = json.loads(project_data)
    assert project["name"] == NAME and set(project["edits"]) == {"a", "g"}
    assert PRIVATE.encode() not in project_data
    assert project["edits"]["g"]["points"][0][0] == moved+10
    page.click("#export")
    assert download(page, "#license-download") == (DONOR / "OFL.txt").read_bytes()
    ttf = download(page, "#ttf")
    page.click("#export")
    web = download(page, "#woff")
    assert web.startswith(b"wOF2")
    for font in (ttf, web):
        inspect(font, project)
    page.click("#export")
    kit = download(page, "#kit")
    with ZipFile(BytesIO(kit)) as z:
        assert z.testzip() is None
        assert z.read("GardenMono-Regular.ttf") == ttf
        assert z.read("GardenMono-Regular.woff2") == web
        assert z.read("GardenMono.beck") == project_data
        assert z.read("OFL.txt") == (DONOR / "OFL.txt").read_bytes()
        assert all(PRIVATE.encode() not in z.read(member) for member in z.namelist())
    assert page.evaluate("!localStorage.length && !sessionStorage.length")
    page.click("#new")
    assert page.inner_text("#total") == "0 edited"
    page.press("#canvas", "ArrowLeft")
    open_project(page, b"unreadable")
    page.get_by_text("Choose a valid .beck", exact=False).wait_for()
    open_project(page, json.dumps({**project, "source": "wrong"}).encode())
    page.get_by_text("different version or source", exact=False).wait_for()
    assert page.inner_text("#total") == "1 edited"
    open_project(page, project_data)
    page.click("#replace")
    assert PRIVATE not in page.input_value("#draft")
    page.click("#export")
    assert download(page, "#kit") == kit, "Reopened project did not reproduce the full ZIP"

    # Keep the independent post-fix design usable across editor revisions.
    sample = ROOT / "examples/field-notes/saltmarsh-ledger/SaltmarshLedger.beck"
    open_project(page, sample.read_bytes())
    page.locator("#project-name").get_by_text("Saltmarsh Ledger").wait_for()
    page.click("#export")
    with ZipFile(BytesIO(download(page, "#kit"))) as z:
        assert z.read(sample.name) == sample.read_bytes()
        for ext in ("ttf", "woff2"):
            inspect(z.read(f"SaltmarshLedger-Regular.{ext}"), json.loads(sample.read_bytes()))


def mobile(page):
    page.wait_for_selector("#export:enabled")
    page.tap("#browse")
    page.tap('#grid [data-char="a"]')
    assert not page.is_visible("#palette")
    page.locator("#variants button").nth(1).tap()
    page.tap("#project-name")
    page.fill("#name", "W"*32)
    page.tap("#rename")
    for width in (320, 375, 650, 651, 922, 923, 1140, 1141, 1440):
        page.set_viewport_size({"width": width, "height": 740})
        assert page.evaluate("""() => {
          const box = id => document.querySelector(id).getBoundingClientRect();
          const name = box('#project-name'), nav = box('nav'), title = box('h1');
          return document.documentElement.scrollWidth === innerWidth &&
            box('header').bottom >= nav.bottom && nav.left >= title.right &&
            (name.top >= nav.bottom || name.right <= nav.left && name.left >= title.right);
        }"""), width
    page.set_viewport_size({"width": 320, "height": 700})
    page.tap("#export")
    assert download(page, "#ttf").startswith(b"\x00\x01\x00\x00")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for test, path in [(check, SITE.parent / "workbench.html"), (mobile, SITE / "workbench/index.html")]:
            url = TEST_URL + "workbench/"
            page = browser.new_page(offline=True, service_workers="block", has_touch=test == mobile,
                                    viewport={"width": 375 if test == mobile else 1280, "height": 800})
            page.set_default_timeout(20000)
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("request", lambda req: errors.append(req.url) if req.url != url else None)
            page.route(url, lambda route: route.fulfill(content_type="text/html", path=path))
            page.goto(url)
            test(page)
            assert not errors, errors
            page.close()
        browser.close()
    print("Workbench passed offline pointer, keyboard, touch, comparison, privacy and ZIP replay checks.")
