"""Check hosted and portable preset selection and ZIP parity after ./beck site and ./beck workbench."""
from io import BytesIO
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from browser_check import PRIVATE, SITE, TEST_URL, download


OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else SITE.parent
URL = TEST_URL + "workbench/"
SURVEY = "survey-pike"
SALT = "saltmarsh-ledger"


def url(slug):
    return URL + "?font=" + slug


def select(page, slug):
    page.press("#try-fonts", "Enter")
    page.press(f'[data-font="{slug}"] .customize', "Enter")


def check(browser, errors):
    page = browser.new_page(offline=True, service_workers="block")
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.route("**/*", lambda route: route.fulfill(
        path=OUT / "site/workbench/index.html", content_type="text/html"))
    requests = []
    page.on("request", lambda request: requests.append(request.url))

    # The selected editor, the offline font picker and the static route must
    # all hand off the exact same bytes, even while another project is dirty.
    kits = {}
    for slug, name, focus in [(SURVEY, "Survey Pike", "1"), (SALT, "Saltmarsh Ledger", "0")]:
        page.goto(url(slug))
        page.wait_for_selector("#export:enabled")
        assert page.locator("#project-name span").inner_text() == name
        assert page.inner_text("#unicode") == f"U+{ord(focus):04X}"
        assert focus in page.input_value("#draft")
        assert page.locator("#draft").input_value() == page.locator(f'[data-font="{slug}"] .preview').text_content()
        assert page.evaluate("""slug => {
            const name = getComputedStyle(document.querySelector('[data-font="'+slug+'"] .preview')).fontFamily;
            return [...document.fonts].some(f => f.family === name && f.status === 'loaded');
        }""", slug)
        project = download(page, "#save")
        stem = name.replace(" ", "")
        base = OUT / "site" / slug
        assert project == (base / (stem + ".beck")).read_bytes()
        page.click("#export")
        kits[slug] = download(page, "#kit")
        assert kits[slug] == (base / (stem + ".zip")).read_bytes()
    page.fill("#draft", PRIVATE)
    page.press("#canvas", "Shift+ArrowRight")
    page.press("#try-fonts", "Enter")
    assert download(page, f'[data-font="{SURVEY}"] .get-kit') == kits[SURVEY]
    select(page, SURVEY)
    page.wait_for_selector("#replace")
    page.keyboard.press("Escape")
    assert page.url == url(SALT) and page.input_value("#draft") == PRIVATE
    select(page, SURVEY)
    revision = download(page, "#save-first")
    assert revision != project and PRIVATE.encode() not in revision
    page.click("#replace")
    assert page.url == url(SURVEY) and PRIVATE not in page.input_value("#draft")
    page.click("#export")
    assert download(page, "#kit") == kits[SURVEY]

    # An edit to a copy can never change the embedded source for later visits.
    page.press("#canvas", "Shift+ArrowRight")
    page.click("#export")
    changed = download(page, "#kit")
    with ZipFile(BytesIO(changed)) as z:
        assert z.read("SurveyPike.beck") != (OUT / "site/survey-pike/SurveyPike.beck").read_bytes()
    page.click("#try-fonts")
    assert download(page, f'[data-font="{SURVEY}"] .get-kit') == kits[SURVEY]
    page.click("#new")
    assert page.url == URL and page.inner_text("#total") == "0 edited"
    assert page.evaluate("!localStorage.length && !sessionStorage.length")
    bad = url("__proto__")
    page.goto(bad)
    page.get_by_text("Unknown font.", exact=False).wait_for()
    assert page.url == URL and page.locator("#project-name span").inner_text() == "Beck Grove"
    assert requests == [url(SURVEY), url(SALT), bad], requests
    page.close()

    page = browser.new_page(offline=True, service_workers="block", has_touch=True,
                            is_mobile=True, viewport={"width": 320, "height": 650})
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("request", lambda request: errors.append(request.url))
    page.set_content((OUT / "workbench.html").read_text())
    page.tap("#try-fonts")
    assert page.evaluate("""() => document.documentElement.scrollWidth === innerWidth &&
        document.querySelector('#popup').scrollWidth === document.querySelector('#popup').clientWidth""")
    page.tap(f'[data-font="{SALT}"] .customize')
    assert page.url == "about:blank"
    page.tap("#export")
    assert download(page, "#kit") == kits[SALT]
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        errors = []
        check(browser, errors)
        browser.close()
        assert not errors, errors
    print("Both projects passed offline deep links, switching, privacy, touch and ZIP parity checks.")
