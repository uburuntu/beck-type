"""Build a local Moon Bazaar and check the artwork and controls offline."""

import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from build import HERE, PIP, build, read_json, require


def check_ink(page):
    """Read cell centers in the rendered sign and price, including the emoji coin."""
    tiles = {item["target"]: item["after"] for item in read_json(HERE / "group.patch")}
    tiles["O"] = read_json(HERE / "refine.patch")[0]["after"]
    tiles["0"] = read_json(PIP / "alt.json")
    gold = [255, 192, 99]
    cream = [255, 241, 190]
    for char, x, y, color in [
        ("☾", 128, 24, gold),
        ("O", 176, 24, cream),
        ("O", 273, 24, cream),
        ("🪙", 149, 177, gold),
        ("0", 197, 177, cream),
    ]:
        expected = tiles[char]
        rows = page.locator("canvas").evaluate(
            """(canvas, [x, y, width, ink]) => {
                const ctx = canvas.getContext("2d")
                const {data} = ctx.getImageData(x, y, width*2, 32)
                return Array.from({length: 16}, (_, row) => {
                    let line = ""
                    for (let col = 0; col < width; col++) {
                        const i = ((row*2+1)*width*2 + col*2+1)*4
                        line += ink.every((v,k) => v === data[i+k]) ? "#" : "."
                    }
                    return line
                })
            }""",
            [x, y, len(expected[0]), color],
        )
        require(rows == expected, f"Unexpected {char} at {x}, {y}: {rows}")


def exercise(browser, source, screenshot, touch):
    page = browser.new_page(
        viewport={"width": 390, "height": 844} if touch else {"width": 960, "height": 540},
        is_mobile=touch,
        has_touch=touch,
        offline=True,
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: errors.append(request.url[:100]))
    page.set_content(source)
    status = page.locator("output")
    start = "120 coins. Red potion selected."
    expect(status).to_have_text(start)
    check_ink(page)
    if touch:
        for button in page.locator("button").all():
            box = button.bounding_box()
            require(box and min(box["width"], box["height"]) >= 44, "Small touch target")
        page.locator("#blue").tap()
        expect(status).to_have_text("120 coins. Blue potion selected.")
        page.locator("#pick").tap()
        page.locator("#buy").tap()
        expect(status).to_have_text("90 coins. Red potion sold.")
        page.locator("#reset").tap()
    else:
        if screenshot:
            page.locator("#game").screenshot(path=screenshot)
        page.keyboard.press("ArrowRight")
        page.keyboard.press("Enter")
        expect(status).to_have_text("50 coins. Blue potion sold.")
        expect(page.locator("#buy")).to_be_disabled()
        page.keyboard.press("Enter")
        expect(status).to_have_text("50 coins. Blue potion sold.")
        page.keyboard.press("ArrowLeft")
        page.keyboard.press("Enter")
        expect(status).to_have_text("20 coins. Red potion sold.")
        page.keyboard.press("r")
    expect(status).to_have_text(start)
    check_ink(page)
    page.locator("summary").click()
    expect(page.locator("pre")).to_be_visible()
    notice = (PIP / "OFL.txt").read_text(encoding="utf-8")
    require(page.locator("pre").text_content() == notice, "Font notice changed")
    require(not errors, f"Requests or page errors: {errors}")
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default="glyphry")
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    parser.add_argument("--screenshot", type=Path, help="write a 960 × 540 PNG")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        output = Path(directory) / "play.html"
        build(output, args.binary)
        source = output.read_text(encoding="utf-8")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        exercise(browser, source, args.screenshot, touch=False)
        exercise(browser, source, None, touch=True)
        browser.close()
    print("Moon Bazaar passed offline artwork, keyboard, touch and notice checks.")
