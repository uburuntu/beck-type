"""Exercise a trusted starter release and both downloadable choices in offline Chromium."""
from argparse import ArgumentParser
import json
from pathlib import Path
import shutil
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


def download(page, selector):
    with page.expect_download() as event:
        page.press(selector, "Enter")
    return event.value.suggested_filename, event.value.path().read_bytes()


def exercise(browser, path):
    with ZipFile(path) as archive:
        html = archive.read("comparison.html")
        profile = json.loads(archive.read("profile.json"))
        catalog = json.loads(archive.read(f'compiler/families/{profile["family"]}/catalog.json'))
        released, = [k for k in archive.namelist() if k.startswith("fonts/") and k.endswith(".ttf")]
        ttf = archive.read(released)
    page = browser.new_page(offline=True, service_workers="block", accept_downloads=True)
    errors = []
    page.on("request", lambda request: errors.append(request.url[:60]))
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_content(html.decode())
    page.wait_for_selector("#font:enabled")
    page.evaluate("document.fonts.ready")
    choice = int(profile["alternate"])
    assert page.locator("input:checked").input_value() == str(choice)
    assert page.input_value("#sample") == catalog["sample"]
    assert page.locator(".proof").all_text_contents() == [catalog["proof"]] * 2
    assert page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').length") == 2
    for width in (1200, 320):
        page.set_viewport_size({"width": width, "height": 840})
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#sample").evaluate("e => e.scrollHeight <= e.clientHeight + 1")
    page.press("#size", "Home")
    assert page.text_content("#value") == "14 px"
    draft = "A private entry <em>012</em>"
    page.fill("#sample", draft)
    selected = 'input[name="style"]:checked'
    for case, target in (("positive", 1 - choice), ("control", choice)):
        page.press(f'button[data-case="{case}"]', "Enter")
        assert page.input_value("#sample") == catalog[case]
        before = page.locator("#sample").screenshot()
        page.press(selected, "ArrowRight")
        assert page.locator(selected).input_value() == str(target)
        after = page.locator("#sample").screenshot()
        assert (before != after) == (case == "positive")
    page.press('button[data-case="custom"]', "Enter")
    fonts = {}
    for i in (choice, 1 - choice):
        assert page.input_value("#sample") == draft
        name, data = download(page, "#font")
        fonts[name] = data
        _, settings = download(page, "#settings")
        assert json.loads(settings) == dict(profile, alternate=bool(i))
        assert draft.encode() not in settings
        page.press(selected, "ArrowRight")
    assert len(set(fonts.values())) == 2 and fonts[Path(released).name] == ttf
    assert not page.locator("em").count()
    page.close()
    assert not errors, errors
    print(f"{path.name} passed both drawings, unchanged control, keyboard, private draft and downloads")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("bundles", nargs="+", type=Path)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for bundle in parser.parse_args().bundles:
            exercise(browser, bundle)
        browser.close()
