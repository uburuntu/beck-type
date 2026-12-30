"""Open just the kit's proof in offline Chromium. No site build or local server."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_design_kit import make_kit


def compare(page, text):
    assert page.locator(".text").all_text_contents() == [text, text]
    assert page.locator(".text *").count() == 0
    # Rasterize both faces at precisely the same origin.
    return page.evaluate("""() => {
        const canvas = document.createElement('canvas');
        canvas.width = 720; canvas.height = 210;
        const ctx = canvas.getContext('2d');
        const [a,b] = [...document.querySelectorAll('.text')].map(row => {
            const style = getComputedStyle(row);
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            ctx.font = style.fontSize + ' ' + style.fontFamily;
            ctx.fillText(row.textContent, 0, 155);
            return {size:style.fontSize, pixels:canvas.toDataURL()};
        });
        if (a.size !== b.size) throw Error('Mismatched sizes');
        return a.pixels !== b.pixels;
    }""")


def check(page):
    data, files, original = make_kit(False, '0agß&<>"')
    url = "https://kit.test/proof.html"
    with ZipFile(BytesIO(data)) as z:
        html = z.read("proof.html")
    failures = []

    def serve(route):
        if route.request.url == url:
            return route.fulfill(content_type="text/html", body=html)
        failures.append("Unexpected request")
        route.abort()

    page.route("**/*", serve)
    page.on("pageerror", lambda exc: failures.append(str(exc)))
    page.goto(url)
    page.locator("main").wait_for()
    assert page.evaluate("[...document.fonts].every(f => f.status === 'loaded') && document.fonts.size === 2")
    sample = page.input_value("#sample")
    assert set('0agß&<>"') <= set(sample)
    assert page.locator("li .design").all_text_contents() == sorted('0agß&<>"')
    assert compare(page, sample)
    for text in ("ag0", "noon"):
        page.fill("#sample", text)
        assert compare(page, text) == (text == "ag0")
    private = '<em>Private & 00</em>'
    page.fill("#sample", private)
    page.press("#size", "Home")
    assert page.text_content("#px") == "12 px"
    compare(page, private)
    page.set_viewport_size({"width": 320, "height": 800})
    page.press("#size", "End")
    compare(page, private)
    page.press("summary", "Enter")
    assert page.is_visible("pre")
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert page.evaluate("localStorage.length + sessionStorage.length") == 0
    assert page.url == url
    with page.expect_download() as event:
        page.press("#save", "Enter")
    assert event.value.suggested_filename == "SpringMono-Regular.ttf"
    assert event.value.path().read_bytes() == files[event.value.suggested_filename]
    page.press("#reset", "Enter")
    assert page.input_value("#sample") == sample
    assert compare(page, sample)
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    html = html.replace(b64encode(original), b"AAAA")
    page.reload()
    page.get_by_text("Unable to load", exact=False).wait_for()
    assert not page.is_visible("main")
    assert not failures, failures


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        check(browser.new_page(offline=True, service_workers="block"))
        browser.close()
        print("Standalone design proof passed offline comparison, keyboard, privacy and TTF checks.")
