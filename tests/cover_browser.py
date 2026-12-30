"""Run python3 tests/cover_browser.py after building the full collection site."""
from pathlib import Path
import os
import re

from playwright.sync_api import sync_playwright

from browser_check import PRIVATE, SITE, TEST_URL
from calibration_browser import check_width


SITE = Path(os.environ.get("BECK_SITE", SITE))
NAMES = ["Pairwise", "Wayline", "Signal"]
TESTER = ["Survey Pike", "Saltmarsh Ledger", *NAMES]
ART = ["eyes", "turn", "waves"]
SAMPLE = f"{PRIVATE} <em>Ill01</em> --> [0941873526]"


def asset(request, url):
    """Only the collection, Pairwise and approved font files can be requested."""
    if request.method == "GET" and request.url.startswith(url):
        path = request.url[len(url):]
        if path in ("", "pairwise/"):
            return path + "index.html"
        if path in ("survey-pike/SurveyPike-Regular.woff2", "saltmarsh-ledger/SaltmarshLedger-Regular.woff2"):
            return path
        if re.fullmatch(r"(pairwise|wayline|signal)/fonts/[\w-]+-[0-9a-f]{12}\.ttf", path):
            return path


def serve(route):
    path = asset(route.request, TEST_URL)
    if not path or not (SITE / path).is_file():
        return route.abort()
    mime = "text/html" if path.endswith(".html") else "font/ttf"
    route.fulfill(path=SITE / path, content_type="font/woff2" if path.endswith(".woff2") else mime)


def poster(page, url, index):
    # Require one visible title, illustration and working link to agree.
    active = page.locator(".posters article:visible")
    assert active.locator("h1").all_text_contents() == [NAMES[index]]
    link = active.locator("a:visible")
    assert link.evaluate("a => a.href") == url + NAMES[index].lower() + "/"
    link.click(trial=True)  # Check the artwork doesn't cover the link, without navigating.
    art = page.locator("#paper > svg:visible")
    assert art.get_attribute("id") == ART[index]
    assert art.evaluate("svg => svg.getBBox().width > 0 && svg.getBBox().height > 0")
    assert page.inner_text("#page") == f"{index + 1:02}"
    check_width(page)


def motion(page, url):
    paper = page.locator("#paper")
    paper.scroll_into_view_if_needed()
    box = paper.bounding_box()
    y = box["y"] + box["height"] / 2
    left, right = (box["x"] + box["width"] * fraction for fraction in (.25, .75))

    # Compare the rendered eyes after the pointer handler's animation frame.
    def view(x):
        page.mouse.move(x, y)
        page.evaluate("new Promise(requestAnimationFrame)")
        return paper.screenshot(animations="disabled")

    page.emulate_media(reduced_motion="no-preference")
    assert view(left) != view(right), "The eyes should follow the pointer"
    page.emulate_media(reduced_motion="reduce")
    assert view(left) == view(right), "Reduced motion should keep the artwork still"
    for start, end, index in [(right, left, 1), (left, right, 0)]:
        page.mouse.move(start, y)
        page.mouse.down()
        page.mouse.move(end, y, steps=4)
        page.mouse.up()
        poster(page, url, index)
    page.emulate_media(reduced_motion="no-preference")


def bookmarks(page, url):
    for fragment, control in [
        ("#manual", "#letter-editor #save-ttf:enabled"),
        ("#mixer", "#mono-editor #mono-save:enabled"),
        ("#extended", '#exam[data-rounds="10"][data-ready="true"] #vote-a:enabled'),
    ]:
        # Start outside the site so every bookmark exercises a fresh document.
        page.goto("about:blank")
        page.goto(url + fragment, wait_until="commit")
        page.wait_for_url(url + "pairwise/" + fragment)
        page.locator(control).wait_for()
        check_width(page)


def exercise(page, url, width):
    """Use a collection URL ending in /, either on a host or via serve()."""
    page.set_viewport_size({"width": width, "height": 900})
    requests = []
    page.on("request", lambda request: requests.append(request))
    page.goto(url)
    workbench = page.locator('#toolkit a[href="workbench/"]')
    assert workbench.evaluate("a => a.href") == url + "workbench/"
    assert (SITE / "workbench/index.html").is_file()
    links = page.locator("header .wordmark span:visible, header nav a:visible")
    assert links.evaluate_all("""async links => {
        await document.fonts.ready;
        return links.every(link => {
            const range = document.createRange();
            range.selectNodeContents(link);
            return range.getClientRects().length === 1;
        });
    }"""), "Wrapped header link"
    previews = page.locator(".preview:visible")
    assert previews.all_text_contents() == TESTER
    assert previews.evaluate_all("""async rows => {
        await document.fonts.ready;
        const loaded = [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family);
        return rows.map(row => getComputedStyle(row).fontFamily.split(',')[0]).filter(f => loaded.includes(f));
    }""") == ["Survey", "Ledger", "Reader", "Arrow", "Chart"]

    previous = page.get_by_role("button", name="Previous typeface")
    following = page.get_by_role("button", name="Next typeface")
    poster(page, url, 0)
    motion(page, url)
    following.click()
    poster(page, url, 1)
    following.press("ArrowRight")
    poster(page, url, 2)
    following.press("Enter")
    poster(page, url, 0)
    previous.click()
    poster(page, url, 2)
    previous.press("ArrowLeft")
    poster(page, url, 1)

    before = len(requests)
    sample = page.locator("#sample")
    sample.fill(SAMPLE)
    assert previews.all_text_contents() == [SAMPLE] * len(TESTER)
    sample.press("ArrowLeft")
    size = page.locator("#size")
    initial = size.input_value()
    for key, px in [("Home", 18), ("End", 120), ("ArrowLeft", 119)]:
        size.press(key)
        assert size.input_value() == str(px)
        assert previews.all_text_contents() == [SAMPLE] * len(TESTER)
        rendered = previews.evaluate_all("rows => rows.map(row => getComputedStyle(row).fontSize)")
        assert rendered == [f"{px}px"] * len(TESTER), rendered
        check_width(page)
    poster(page, url, 1)  # Editing text and size must not change the carousel.
    assert PRIVATE not in page.evaluate("""JSON.stringify([
        location.href, localStorage, sessionStorage, document.cookie, [...document.links].map(a => a.href)
    ])""")
    page.locator("#reset").click()
    assert sample.input_value() == "" and size.input_value() == initial
    assert previews.all_text_contents() == TESTER
    assert len(requests) == before, "Editing the sample triggered a network request"
    if width in (375, 1280):
        for key, original in [("context", "modern"), ("join", "<-------->"), ("slope", "[1254376589]")]:
            note = page.locator("#" + key)
            note.locator("summary").click()
            image = note.locator("samp")
            image.scroll_into_view_if_needed()
            assert image.inner_text() == original
            shaped = image.screenshot()
            button = note.locator("button")
            button.press("Space")
            assert image.inner_text() == original and image.screenshot() != shaped, key
            button.press("Space")
            assert image.screenshot() == shaped
            note.locator("summary").click()
            check_width(page)
    bookmarks(page, url)
    assert all(asset(request, url) for request in requests), "Unexpected request outside the specimen"


def main():
    with sync_playwright() as playwright:
        chromium = Path("/usr/bin/chromium")
        browser = playwright.chromium.launch(executable_path=str(chromium) if chromium.exists() else None)
        for width in (320, 375, 1280):
            errors = []
            page = browser.new_page(service_workers="block")
            page.set_default_timeout(12000)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.route("**://**", serve)
            exercise(page, TEST_URL, width)
            page.close()
            assert not errors, errors
            print(f"{width}px passed for the collection, private previews and Pairwise bookmarks")
        browser.close()


if __name__ == "__main__":
    main()
