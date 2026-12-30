"""Inspect trusted release ZIP proofs in offline Chromium. Pass one or more ZIP paths."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


URL = "https://release.test/"
PRIVATE = '<em>Private 0134</em>'


def check_width(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("document.querySelector('#window').scrollWidth <= document.querySelector('#window').clientWidth + 1")


def exercise(browser, path):
    with ZipFile(path) as archive:
        html = archive.read("specimen.html")
        fonts = {Path(k).name: archive.read(k) for k in archive.namelist()
                 if k.startswith("fonts/") and k.endswith(".ttf")}
        features = json.loads(archive.read("features.json"))
        adapter = json.loads(archive.read("adapter.json"))
    assert fonts and features
    failures = []
    digest = sha256(next(iter(fonts.values()))).hexdigest().encode()
    broken = html.replace(digest, b"0" * 64)
    assert broken != html

    def serve(route):
        address = route.request.url
        if address in (URL, URL + "broken"):
            return route.fulfill(content_type="text/html", body=html if address == URL else broken)
        failures.append("Unexpected request")
        route.abort()

    page = browser.new_page(offline=True, service_workers="block", accept_downloads=True)
    page.route("**/*", serve)
    page.on("pageerror", lambda error: failures.append(str(error)))
    page.goto(URL)
    page.locator("main").wait_for()
    check_width(page)
    assert page.text_content("#adapter") == adapter["id"]
    assert page.locator("#rows .row button").all_text_contents() == [f["title"] for f in features]
    assert page.locator("#rows .face").all_text_contents() == [f[k] for f in features for k in ("sample", "control")]

    page.set_viewport_size({"width": 320, "height": 850})
    # Wait for the resize handler without wait_for_function's CSP-blocked eval.
    page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
    assert page.evaluate("innerWidth === 320")
    check_width(page)
    for i, feature in enumerate(features):
        page.select_option("#feature", index=i)
        assert page.text_content("#text") == feature["sample"]
        assert page.text_content("#setting") == feature["detail"]
        check_width(page)
    switch = next((i for i, f in enumerate(features) if any(f["settings"].values())), None)
    if switch is not None:
        page.locator("#rows button").nth(switch).press("Enter")
        sample = page.locator("#stage")
        active = sample.screenshot()
        page.press("#effect", "Space")
        assert page.text_content("#text") == features[switch]["sample"]
        assert sample.screenshot() != active, features[switch]["id"]

    page.fill("#sample", PRIVATE)
    assert page.text_content("#text") == PRIVATE and not page.locator("#text em").count()
    page.press("#scale", "Home")
    assert page.text_content("#px") == "12 px"
    page.press("#fit", "Enter")
    assert page.text_content("#px") != "12 px"
    seen = set()
    for index in range(len(fonts)):
        if index:
            page.select_option("#style", index=index)
        file = page.text_content("#file")
        seen.add(file)
        assert page.text_content("#text") == PRIVATE
        assert page.text_content("#digest") == sha256(fonts[file]).hexdigest()
        assert page.locator("#text").evaluate("""(e, i) => {
            const face = getComputedStyle(e).fontFamily.split(',')[0];
            return face === 'Proof' + i && [...document.fonts].some(f => f.family === face && f.status === 'loaded');
        }""", index)
        with page.expect_download() as event:
            page.press("#save", "Enter")
        assert event.value.suggested_filename == file and event.value.path().read_bytes() == fonts[file]
    assert seen == fonts.keys()
    page.press("#reset", "Enter")
    assert page.text_content("#text") == features[int(page.input_value("#feature"))]["sample"]
    assert PRIVATE not in page.url and not page.evaluate("sessionStorage.length + localStorage.length")
    page.goto(URL + "broken")
    page.get_by_text("Unable to load", exact=False).wait_for()
    assert not page.is_visible("#save") and not page.is_visible("main")
    page.close()
    assert not failures, failures
    print(f"{path.name} passed offline preview, {len(features)} settings and {len(fonts)} font downloads")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundles", nargs="+", type=Path)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for bundle in parser.parse_args().bundles:
            exercise(browser, bundle)
        browser.close()
