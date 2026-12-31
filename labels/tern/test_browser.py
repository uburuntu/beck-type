"""Exercise the standalone page and compare SVG ink with Chromium's actual text at 64 px."""

from io import BytesIO
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageFilter
from playwright.sync_api import sync_playwright


def mask(pixels, box):
    x, y, width, height = (round(box[key]) for key in ("x", "y", "width", "height"))
    return (
        pixels.crop((x, y, x + width, y + height))
        .getchannel("R")
        .point(lambda red: 255 if red < 134 else 0)
    )


def matches(a, b):
    # One pixel of rasterizer tolerance in either direction, with no alignment search.
    return all(
        ImageChops.subtract(i, j.filter(ImageFilter.MaxFilter(3))).getbbox() is None
        for i, j in ((a, b), (b, a))
    )


def check(html, font, captures, chromium="/usr/bin/chromium"):
    captures = Path(captures)
    captures.mkdir()
    # Supply the exact source bytes to this browser only. No assets or requests leave the machine.
    source = Path(html).read_text(encoding="utf-8")
    source = source.replace('src:local("DejaVu Sans")', 'src:url("/face.ttf")')
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chromium)
        page = browser.new_page(device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("**/*", lambda route: route.abort())
        page.route("https://tern.test/", lambda r: r.fulfill(body=source, content_type="text/html"))
        page.route(
            "https://tern.test/face.ttf", lambda r: r.fulfill(path=font, content_type="font/ttf")
        )
        page.goto("https://tern.test/")
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.fonts.check('64px Test')")
        for width, height in [(320, 690), (390, 800), (1360, 890)]:
            page.set_viewport_size(dict(width=width, height=height))
            assert page.evaluate("document.body.scrollWidth <= innerWidth")
            assert page.locator(".sailing").count() == 3
            if width != 320:
                page.screenshot(path=captures / f"tickets-{width}.png", full_page=True)
                page.locator(".sailing").first.click()
                page.screenshot(path=captures / f"moon-{width}.png")
                page.locator("#trip").select_option("7")
                page.screenshot(path=captures / f"isolate-{width}.png")
                page.keyboard.press("Escape")

        page.locator(".textbutton").click()
        page.add_style_tag(content="#proof { max-width:100%; max-height:100%; margin:0 }")
        # Size the comparator exactly to the 64 px SVG row, with no scaling.
        for key, item in page.evaluate("Object.entries(data)"):
            metrics = page.evaluate(
                """async ([id, dir]) => {
                trip.value = id;
                direction.value = dir;
                dialog.style.width = (data[id+'-'+dir].width + 54) + 'px';
                await draw();
                return [getComputedStyle($('label')).direction, $('label').getBoundingClientRect().width];
            }""",
                key.split("-"),
            )
            expected = item["direction"] if item["direction"] != "auto" else item["first_strong"]
            assert metrics[0] == expected and abs(metrics[1] - item["advance"]) < 0.05, (
                key,
                metrics,
            )
            boxes = [el.bounding_box() for el in page.locator(".sample").all()]
            pixels = Image.open(BytesIO(page.screenshot()))
            a, b = [mask(pixels, box) for box in boxes]
            assert a.getbbox() and b.getbbox()
            known_difference = key in ("7-auto", "8-auto")
            assert (metrics[0] != item["proof_direction"]) == known_difference, key
            assert matches(a, b) != known_difference, key
        assert not errors, errors
        print(
            f"Chromium {browser.version}: verified 25 matching rows and two expected isolate differences."
        )
        browser.close()


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        raise SystemExit(
            "Usage: python3 test_browser.py Tern-Line.html DejaVuSans.ttf NEW_DIR [CHROMIUM]"
        )
    check(*sys.argv[1:])
