"""Check the exported Signal sparkline as connected ink in Chromium.

Run python3 tests/signal_raster.py after building Signal. Uses the same isolated,
matched-position before/after chart as arrow_raster.py. No web server needed.
"""
import argparse
import base64
import io
import math

from fontTools.ttLib import TTFont
from PIL import Image, ImageOps
from playwright.sync_api import sync_playwright

from arrow_raster import CHART, DIST, DPRS


COLUMN = 400  # Fit 12 cells at 48px, with matching pixel phases at each DPR.
SCALES = ((12, 1), (14, 1), (14, 1.125), (16, 1), (24, 1), (48, 1))
# Alternating a fixed digit with each other value visits all 100 ordered slopes.
SERIES = [
    "[" + "".join(str(i) + anchor for i in digits) + "]"
    for anchor in "0123456789" for digits in (range(5), range(5, 10))
] + ["[0123456789]", "[9876543210]", "[4444444444]", "[0909090909]", "[1235786421]"]
CONTROLS = ["[123456789]", "[12345678901]", "[123456789x]"]
MIN_INK = 64  # A quarter of full contrast, allowing antialiased one-pixel diagonals.


def check_path(ink, rect, dpr):
    """Require one eight-connected path across the centers of all ten cells."""
    step = rect["width"] * dpr / 12
    origin = rect["left"] * dpr
    start = math.ceil(origin + 1.5 * step)
    end = math.floor(origin + 10.5 * step)
    # Exclude the two delimiters. Include diagonal neighbors for steep slopes.
    crop = ink.crop((start, math.floor(rect["top"] * dpr), end, math.ceil(rect["bottom"] * dpr)))
    pixel = crop.load()
    pending = [(0, y) for y in range(crop.height) if pixel[0, y] >= MIN_INK]
    furthest = -1
    while pending:
        x, y = pending.pop()
        if x == crop.width - 1:
            return
        furthest = max(furthest, x)
        for i in range(max(0, x - 1), min(crop.width, x + 2)):
            for j in range(max(0, y - 1), min(crop.height, y + 2)):
                if pixel[i, j] >= MIN_INK:
                    pixel[i, j] = 0
                    pending.append((i, j))
    raise AssertionError(f"E_SIGNAL_JOIN connected ink reached {furthest + 1}/{crop.width} columns "
                         f"from the first point at contrast ≥{MIN_INK}/255")


def check_row(ink, row, dpr):
    before, after = row["rects"]
    if before["width"] != after["width"] or not 0 < after["width"] < COLUMN - 10:
        raise AssertionError(f"E_SIGNAL_WIDTH expected equal cell widths, got {row['rects']}")
    x = math.floor(before["left"] * dpr)
    y = math.floor(before["top"] * dpr)
    right = math.ceil(before["right"] * dpr)
    bottom = math.ceil(before["bottom"] * dpr)
    crops = [ink.crop((x + dx, y, right + dx, bottom)) for dx in (0, round(COLUMN * dpr))]
    changed = crops[0].tobytes() != crops[1].tobytes()
    if not all(c.getbbox() for c in crops) or changed != (row["text"] in SERIES):
        raise AssertionError("E_SIGNAL_PIXELS expected nonempty images with changes only for valid series")
    if changed:
        check_path(ink, after, dpr)


def check_font(browser, path):
    raw = path.read_bytes()
    with TTFont(io.BytesIO(raw)) as font:
        weight = font["OS/2"].usWeightClass
    data = dict(font=base64.b64encode(raw).decode(), weight=weight, feature="ss08",
                scales=SCALES, cases=SERIES + CONTROLS, column=COLUMN)
    for dpr in DPRS:
        page = browser.new_page(viewport={"width": 2 * COLUMN, "height": 500}, device_scale_factor=dpr)
        try:
            rows = page.evaluate(CHART, data)
            ink = ImageOps.invert(Image.open(io.BytesIO(page.screenshot(full_page=True))).convert("L"))
            for row in rows:
                try:
                    check_row(ink, row, dpr)
                except AssertionError as error:
                    raise AssertionError(f"{error} | {path.name} ss08 {row['text']} "
                                         f"{row['size']}px zoom={row['zoom']} DPR={dpr}") from None
        finally:
            page.close()
    runs = len(DPRS) * len(SCALES)
    print(f"{path.name} ss08: {runs * len(SERIES)} connected charts, {runs * len(CONTROLS)} controls")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        for weight in ("Regular", "Bold"):
            check_font(browser, DIST / f"BeckSignal-{weight}.ttf")
        browser.close()


if __name__ == "__main__":
    main()
