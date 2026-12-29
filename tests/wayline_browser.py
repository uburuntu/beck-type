"""Exercise hosted and offline specimens for both Wayline sources."""

import base64
from hashlib import sha256
import io
import json
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from browser_check import SITE, TEST_URL, download


ROOT = SITE.parent.parent
DIST = SITE.parent
URL = TEST_URL + "wayline/"
SAMPLE = "  X7Z --> A\t----> B\n[one] <--> [two]\n<!-- <b>literal</b>  "
# Record the exact font input before the browser shapes it, independently of the download code.
CAPTURE = """(() => {
    window.previewFonts = {};
    window.FontFace = new Proxy(FontFace, {
        construct(type, args) {
            const [name, bytes] = args;
            previewFonts[name] = btoa(Array.from(new Uint8Array(bytes), c => String.fromCharCode(c)).join(''));
            return Reflect.construct(type, args);
        }
    });
})()"""


def check_text(page, text):
    source, preview = page.input_value("#source"), page.text_content("#output")
    assert source == preview == text, (source, preview, text)


def check_pixels(page, style):
    plain = page.locator("#source").evaluate("e => getComputedStyle(e).fontFeatureSettings")
    assert plain in ("normal", '"ss06" 0'), ("Expected plain source", style, plain)
    output = page.locator("#output")
    for text, changes in [("--> <--> ---->", True), ("<----- <..> ===>", True),
                          ("-->! - > <!--", False), ("<...-> <=========>", False)]:
        page.fill("#source", text)
        check_text(page, text)
        # Disable shaping on the same element so position and antialiasing stay fixed.
        enabled = output.screenshot()
        output.evaluate("""e => e.style.fontFeatureSettings = '"ss06" 0'""")
        disabled = output.screenshot()
        output.evaluate("e => e.style.removeProperty('font-feature-settings')")
        assert (enabled != disabled) == changes, (style, text)


def check_split_runs(page):
    """Line breaks and a changed face interrupt a token. A complete suffix still works."""
    output = page.locator("#output")
    for left, right, arrow in [("--", ">", False), ("--", "-->", True), ("<", "-->", True),
                               ("<.", ".>", False), ("==", "==>", True), ("<==", "=", True)]:
        for split in ("line", "style"):
            output.evaluate(r"""(e, [left, right, split]) => {
                const part = document.createElement('span');
                part.textContent = right;
                if (split === 'style') part.style.fontFamily = 'wlRegular';
                e.replaceChildren(left + (split === 'line' ? '\n' : ''), part);
            }""", [left, right, split])
            actual = output.screenshot()
            output.evaluate("""e => e.style.fontFeatureSettings = '"ss06" 0'""")
            assert (actual != output.screenshot()) == arrow, (left, right, split)
            output.evaluate("e => e.style.removeProperty('font-feature-settings')")


def check_downloads(page, stem="BeckWayline"):
    package = download(page, "#download")
    assert package == (DIST / f"{stem}.zip").read_bytes()
    with ZipFile(io.BytesIO(package)) as archive:
        assert archive.testzip() is None
        for style in ("Regular", "Bold"):
            name = f"{stem}-{style}.ttf"
            payload = download(page, "#" + style.lower())
            preview = base64.b64decode(page.evaluate("face => previewFonts[face]", "wl" + style))
            assert preview == payload == archive.read(name) == (DIST / name).read_bytes(), name
            web = name.replace(".ttf", ".woff2")
            assert archive.read(web) == (DIST / web).read_bytes(), web
        assert archive.read("OFL.txt") == (DIST / f"{stem}-OFL.txt").read_bytes()


def exercise(page, hosted, family="wayline", url=URL):
    cat = json.loads((ROOT / "families" / family / "catalog.json").read_text())
    examples = cat["examples"]
    title = cat["family"]
    narrow = family == "wayline-narrow"
    stem = title.replace(" ", "")
    if hosted:
        page.add_init_script(CAPTURE)
        page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=url)
        page.goto(url)
    else:
        page.evaluate(CAPTURE)
        page.set_content((DIST / (family + ".html")).read_text(encoding="utf8"))
    page.locator("body.loaded").wait_for()
    assert page.locator("main").count() == 1
    assert page.title() == title + " · Beck Type"
    assert page.locator(".widths [aria-current]").text_content() == ("Narrow" if narrow else "Standard")
    sibling = "wayline" if narrow else "wayline-narrow"
    assert page.locator(".widths a:not([aria-current])").get_attribute("href").endswith("/" + sibling + "/")
    for selector in ("#css", "#vscode"):
        snippet = page.locator(selector).text_content()
        assert title in snippet and ("dlig" in snippet) == narrow and "ss06" in snippet
    assert page.locator("#advice").is_visible() == narrow
    assert page.locator("#upstream").text_content().startswith("Inconsolata" if narrow else "IBM Plex Mono")
    check_text(page, examples[0]["text"])
    assert page.locator("#source, #output").evaluate_all(
        "runs => runs.every(e => e.scrollWidth <= e.clientWidth && e.scrollHeight <= e.clientHeight)"
    ), "The initial example is clipped"
    assert page.locator("#tokens button").evaluate_all(
        "buttons => buttons.every(b => getComputedStyle(b).fontFeatureSettings.includes('ss06'))"
    )
    assert page.inner_text("#flow") == "[Draft]---->[Ship]"
    page.fill("#left-label", "Build 2")
    page.fill("#right-label", "QA")
    assert page.inner_text("#flow") == "[Build 2]---->[QA]"
    if hosted:
        page.click("#copy-arrow")
        page.wait_for_function("document.querySelector('#copy-arrow').textContent === 'Copied'")
        assert page.evaluate("navigator.clipboard.readText()") == "[Build 2]---->[QA]"
    page.fill("#right-label", "Incomplete!")
    assert page.is_visible("#frame-hint")
    page.fill("#right-label", "QA")
    assert not page.is_visible("#frame-hint")
    assert "ss10" in page.inner_text("#css") and "geometricPrecision" in page.inner_text("#css")
    rendered = page.locator("#output")
    framed = rendered.screenshot()
    page.locator("#nodes").press("Space")
    assert rendered.screenshot() != framed and "ss10" not in page.inner_text("#css")
    check_text(page, examples[0]["text"])
    page.locator("#nodes").press("Space")
    assert rendered.screenshot() == framed and "ss10" in page.inner_text("#vscode")
    page.get_by_role("button", name="Arrow", exact=True).click()
    for stroke, char in [("Solid", "-"), ("Dashed", "."), ("Double", "=")]:
        page.locator("#strokes").get_by_role("button", name=stroke).click()
        for label, head, tail in [("Left", "<", ""), ("Right", "", ">"), ("Two-way", "<", ">")]:
            page.get_by_role("button", name=label + " arrow").click()
            for key, n in [("Home", 2), ("ArrowRight", 3), ("End", 8)]:
                page.locator("#length").press(key)
                token = head + char * n + tail
                assert page.text_content("#arrow") == token
                assert page.locator("#diagram .cell").all_text_contents() == list(token)
                assert page.text_content("#cells") == f"{len(token)} cells"
                assert page.locator("#diagram").evaluate(
                    "e => e.offsetWidth <= e.parentElement.clientWidth && e.scrollWidth <= e.clientWidth + 1"
                )
    if hosted:
        page.click("#copy-arrow")
        page.wait_for_function("document.querySelector('#copy-arrow').textContent === 'Copied'")
        assert page.evaluate("navigator.clipboard.readText()") == "<========>"
    for example in examples:
        page.locator("#presets").get_by_text(example["name"], exact=True).click()
        check_text(page, example["text"])

    for style in ("Regular", "Bold"):
        page.select_option("#style", style)
        assert page.locator("#source, #output").evaluate_all("""(runs, face) =>
            runs.every(e => getComputedStyle(e).fontFamily.split(',')[0] === face) &&
            [...document.fonts].some(f => f.family === face && f.status === 'loaded')
        """, "wl" + style), style
        check_pixels(page, style)
    check_split_runs(page)
    page.press("#size", "End")
    assert page.locator("#source, #output").evaluate_all(
        "runs => runs.every(e => getComputedStyle(e).fontSize === '40px')"
    )
    page.fill("#source", SAMPLE)
    check_text(page, SAMPLE)
    assert not page.locator('#presets [aria-pressed="true"]').count()
    if hosted:
        page.click("#copy")
        page.wait_for_function("document.querySelector('#copy').textContent === 'Copied'")
        assert page.evaluate("navigator.clipboard.readText()") == SAMPLE
    page.click("#reset")
    check_text(page, examples[-1]["text"])
    check_downloads(page, stem)
    for summary in page.locator("details summary").all():
        summary.click()
    for width in (320, 375, 700, 701, 800, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert page.locator(".plate .row").evaluate_all(
            "rows => rows.every(e => e.scrollWidth <= e.clientWidth + 1)"
        ), width


def exercise_family(family, stem):
    web, url = SITE / family, TEST_URL + family + "/"
    files = {url: web / "index.html"}
    for name in (f"{stem}.zip", f"{stem}-Regular.ttf", f"{stem}-Bold.ttf"):
        file = DIST / name
        digest = sha256(file.read_bytes()).hexdigest()[:12]
        directory = "fonts/" if file.suffix == ".ttf" else ""
        key = f"{directory}{file.stem}-{digest}{file.suffix}"
        files[url + key] = web / key
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path="/usr/bin/chromium")
        for width, hosted in [(1280, True), (375, False)]:
            errors = []
            page = browser.new_page(viewport={"width": width, "height": 850},
                                    accept_downloads=True, service_workers="block")
            page.set_default_timeout(12000)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

            def serve(route):
                if hosted and route.request.method == "GET" and route.request.url in files:
                    return route.fulfill(path=files[route.request.url])
                errors.append("Unexpected request to " + route.request.url)
                route.abort()

            page.route("**/*", serve)
            exercise(page, hosted, family, url)
            page.close()
            assert not errors, errors
            print(f"{width}px {stem} passed for editing, shaping, layout and downloads")
        browser.close()


if __name__ == "__main__":
    exercise_family("wayline", "BeckWayline")
    exercise_family("wayline-narrow", "BeckWaylineNarrow")
