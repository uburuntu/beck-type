"""Exercise real specimen links and downloads on loopback or the live site."""
from contextlib import contextmanager
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
from pathlib import Path
import shutil
import sys

from playwright.sync_api import sync_playwright

from browser_check import PRIVATE, SITE, download


@contextmanager
def local(site):
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=site)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


def check(browser, site, url):
    catalog = json.loads((site / "fonts.json").read_bytes())
    errors = []
    requests = []

    def track(request):
        address = request.url
        if not address.startswith(url) or PRIVATE in address:
            errors.append("Unexpected request")
        requests.append(address)

    def verify(raw, entry):
        assert len(raw) == entry["bytes"] and sha256(raw).hexdigest() == entry["sha256"], entry["url"]

    for width in (320, 1280):
        page = browser.new_page(service_workers="block",
                                viewport={"width": width, "height": 840})
        page.on("request", track)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)
        assert page.locator("#curl").inner_text() == "curl -fsSL https://type.rmbk.me/skill.md"
        if width == 1280:
            assert download(page, 'a[href="skill.md"]') == (site / "skill.md").read_bytes()
            verify(download(page, ".offline"), catalog["offline"])
        for slug, font in catalog["fonts"].items():
            page.goto(url)
            row = page.locator("." + slug)
            assert row.get_by_text("Customize", exact=True).get_attribute("href") == font["customize"]
            verify(download(page, f'.{slug} a[download]'), font["files"]["kit"])
            page.click(f'#editions a[href="{slug}/"]')
            assert page.url == url + font["specimen"]
            assert page.locator("h1").text_content() == font["name"]
            assert page.input_value("#draft") == font["sample"]
            assert page.evaluate("""async name => {
              await document.fonts.ready;
              const style = getComputedStyle(document.querySelector('#draft'));
              return style.fontFamily.includes(name) &&
                [...document.fonts].filter(f=>f.status==='loaded').length === 2;
            }""", font["name"])
            assert page.is_hidden("#font-error")
            if slug == "survey-pike":
                page.press('[data-cut="1"]', "Enter")
                assert page.locator(".print use").first.get_attribute("href") == "#cut-1"
            count = len(requests)
            page.fill("#draft", "0g1 " + PRIVATE + " <svg>\n" + "0"*40)
            page.press("#compare", "Enter")
            assert page.text_content("#reference") == page.input_value("#draft")
            assert page.locator("#reference svg").count() == 0
            for key in ("Home", "End"):
                page.press("#size", key)
                assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            assert len(requests) == count
            assert page.evaluate("!localStorage.length && !sessionStorage.length")
            page.click("#reset")
            assert page.input_value("#draft") == font["sample"]
            page.locator("[data-text]").first.click()
            assert page.input_value("#draft") == page.locator("[data-text]").first.text_content()
            verify(download(page, ".secondary"), font["files"]["kit"])
            if width == 1280:
                for kind in ("ttf", "woff2", "project", "license"):
                    entry = font["files"][kind]
                    selector = f'#downloads a[href="{Path(entry["url"]).name}"]'
                    verify(download(page, selector), entry)
            page.click(".primary")
            assert page.url == url + font["customize"]
            page.wait_for_selector("#export:enabled")
            assert page.inner_text("#project-name span") == font["name"]
            page.click("#export")
            verify(download(page, "#kit"), font["files"]["kit"])
            print(f"{font['name']} {width}px passed on {url}", flush=True)
        assert not errors, errors
        page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        site = Path(sys.argv[1]) if len(sys.argv) > 1 else SITE
        if "--live" in sys.argv[2:]:
            check(browser, site, "https://type.rmbk.me/")
        else:
            with local(site) as url:
                check(browser, site, url)
        browser.close()
