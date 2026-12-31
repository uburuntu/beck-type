"""Render the exported CSS and WOFF2 files offline via check_delivery.py --browser."""

from hashlib import sha256
from pathlib import Path
import shutil
import sys
from typing import NamedTuple

try:
    from playwright.sync_api import sync_playwright
except ModuleNotFoundError as exc:
    raise SystemExit(
        "Pass --browser /path/to/python with Playwright and Chromium available"
    ) from exc


class Sample(NamedTuple):
    width: float
    pixels: str


def mount(page, kits):
    # Resolve relative URLs in the unmodified stylesheets. No server or external requests.
    base = "https://delivery.test/"
    files = {
        base + path.relative_to(kits).as_posix(): path
        for name in ("font.css", "font.woff2")
        for path in kits.glob(f"*/{name}")
    }
    html = "".join(f'<link rel="stylesheet" href="{url}">' for url in files if url.endswith(".css"))
    html += "<style>body{font-synthesis:none;margin:0;white-space:pre}</style><span></span>"

    def serve(route):
        url = route.request.url
        if url == base:
            route.fulfill(content_type="text/html", body=html)
        elif url in files:
            route.fulfill(path=files[url])
        else:
            route.abort()

    page.route("**/*", serve)
    page.goto(base)


def check(browser, kits):
    page = browser.new_page(viewport={"width": 600, "height": 54}, offline=True)
    mount(page, kits)
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument")["root"]["nodeId"]
    node = cdp.send("DOM.querySelector", {"nodeId": root, "selector": "span"})
    count = 0

    def paint(family, text="Oak 07:49", css="", size=24):
        nonlocal count
        width = page.evaluate(
            """async ([family, text, css, size]) => {
                const span = document.querySelector("span");
                span.style.cssText = "font-family:" + family + ";font-size:" + size + "px;" + css;
                span.textContent = text;
                span.offsetWidth;
                await document.fonts.ready;
                return span.getBoundingClientRect().width;
            }""",
            [family, text, css, size],
        )
        # document.fonts.check can succeed while a fallback draws the letters.
        faces = cdp.send("CSS.getPlatformFontsForNode", node)["fonts"]
        assert len(faces) == 1 and faces[0]["isCustomFont"], (family, text, css, faces)
        if family == "Plex":
            assert faces[0]["postScriptName"] == "IBMPlexMono-Bold", faces
        count += 1
        return Sample(width, sha256(page.screenshot()).hexdigest())

    # Compare pixels only within this session. Keeping a feature must not turn it on.
    assert paint("Inter") == paint("Control")
    for family in ("Inter", "Control"):
        for css in ("", "font-variant-numeric:tabular-nums"):
            widths = {paint(family, text, css).width for text in ("00:00", "11:11", "07:49")}
            assert (len(widths) == 1) == (family == "Inter" and bool(css)), (family, css, widths)
        alternate = paint(family, css='font-feature-settings:"cv11" 1')
        assert (paint(family).pixels != alternate.pixels) == (family == "Inter"), family
        normal = paint(family, "O0")
        slashed = paint(family, "O0", "font-variant-numeric:slashed-zero")
        assert normal.width == slashed.width and normal.pixels != slashed.pixels, family

    for family, max_weight in (("Inter", 900), ("JetBrains", 800)):
        pixels = {
            paint(family, "Ли\u0301повая 07:49", f"font-weight:{w}").pixels
            for w in (100, 400, 600, max_weight)
        }
        assert len(pixels) == 4, family
    for size, expected in [(12, 14), (24, 24), (32, 32)]:
        auto = paint("Inter", size=size)
        explicit = {}
        for value in (14, 24, 32):
            css = f'font-optical-sizing:none;font-variation-settings:"opsz" {value}'
            explicit[value] = paint("Inter", css=css, size=size)
        assert auto == explicit[expected] and explicit[14] != explicit[32], (size, auto, explicit)

    # Inconsolata maps stretch nonlinearly. The 21-character sample is 210px at 100%.
    widths = [
        paint("Inconsolata", "O0 I1l 07:49 Port Oak", f"font-stretch:{w}%", 20).width
        for w in (50, 75, 100, 125, 200)
    ]
    assert widths == [105, 168, 210, 252, 420], widths
    paint("Plex", css="font-weight:700")
    print(f"Chromium {browser.version} passed {count} CSS checks")


if __name__ == "__main__":
    with sync_playwright() as pw:
        with pw.chromium.launch(executable_path=shutil.which("chromium")) as chromium:
            check(chromium, Path(sys.argv[1]))
