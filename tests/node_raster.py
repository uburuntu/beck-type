"""Check the opt-in Wayline frame in Chromium, including styles and broken runs.

Run python3 tests/node_raster.py after building both widths. Pass TTF files to
check individual styles. Add --auto-hint to exercise browser defaults instead
of the specimen's geometricPrecision. Requires Playwright, Pillow, FontTools
and Chromium.
"""
import argparse
import base64
import io
import math
import shutil
from pathlib import Path
from statistics import median

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageOps
from playwright.sync_api import sync_playwright

from arrow_raster import DEFAULTS, DPRS
from signal_raster import SCALES


COLUMN = 560  # 18 cells at 48px. Preserve the pixel phase even at 1.25 DPR.
# Address frames by their actual character spans, independent of the compiler.
FRAMES = {
    "[A]": [(0, 3)], "[gyQ07]": [(0, 7)], "[abcdefghij12]": [(0, 14)],
    "[A  B]": [(0, 6)], "[A][B]": [(0, 3), (3, 6)],
    "[Build]-->[Test 2]": [(0, 7), (10, 18)], "[A]==>[Tai": [(0, 3)],
}
CONTROLS = ("[]", "[", "[B", "[Bu", "[Build", "Build]", "[ Build]", "[Build ]",
            "[A_B]", "[abcdefghij123]", "[[A]", "[A]]", "[[A]]")
SPLIT = "[Split]"

CHART = """async ({bytes, weight, scales, cases, split, column, dark, rendering}) => {
    const face = new FontFace("Flow", Uint8Array.from(atob(bytes), c => c.charCodeAt(0)),
                              {weight: String(weight)});
    document.fonts.add(await face.load());
    document.body.style.cssText = dark ? 'background:black;color:white' : 'background:white;color:black';
    let y = 0;
    const rows = [];
    for (const [size, zoom] of scales) {
        for (const text of cases) {
            const pair = [];
            for (const on of [0, 1]) {
                const box = document.createElement('div');
                box.style.cssText = 'position:absolute;white-space:pre;font-size:0';
                box.style.left = (8 + column * on + (zoom === 1 ? 0 : .5)) + 'px';
                box.style.top = y + 'px';
                const run = document.createElement('span');
                run.style.font = weight + ' ' + size + 'px/1.5 Flow';
                run.style.zoom = zoom;
                run.style.textRendering = rendering;
                // Only switch the node lookup. Arrows stay on in both columns.
                run.style.fontFeatureSettings = '"dlig" 0, "ss06" 1, "ss10" ' + on;
                if (text === split) {
                    const tail = document.createElement('i');
                    tail.textContent = text.slice(3);
                    run.append(text.slice(0,3),tail);
                } else run.textContent = text;
                box.append(run);
                document.body.append(box);
                pair.push(run);
            }
            rows.push({text,size,zoom,pair,y});
            y += Math.ceil(size * zoom * 1.6);
        }
    }
    await document.fonts.ready;
    // Capture the whole line. Narrow's top rail can sit above an inline span's
    // bounding box at 12 px even while it is fully inside the line box.
    return rows.map(({pair, y, ...row}) => ({...row, rects:pair.map(e=>({
        ...e.getBoundingClientRect().toJSON(), top:y, bottom:y+Math.ceil(row.size*row.zoom*1.6)
    }))}));
}"""


def frame(ink, origin, step, label):
    """Require two continuous rails, a sealed outline and ink in every letter cell."""
    end = origin + len(label) * step
    left, right = round(origin), round(end)
    crop = ink.crop((left, 0, right, ink.height))
    bounds = crop.getbbox()
    if not bounds:
        raise AssertionError("empty frame")
    # Exclude rounded corners but measure every cell boundary. The strongest
    # raster row of a thin stroke can sit on either side of a fractional pixel.
    xs = range(round(origin + .78 * step) - left, round(end - .78 * step) - left)
    pixel = crop.load()

    def rail(y):
        return [pixel[x, y] for x in xs]

    band = max(2, math.ceil(.17 * step))
    top = max(range(bounds[1], bounds[1] + band), key=lambda y: median(rail(y)))
    bottom = max(range(bounds[3] - band, bounds[3]), key=lambda y: median(rail(y)))
    if bottom - top < 1.4 * step:
        raise AssertionError("missing or merged rails")
    ratios = []
    for y in (top, bottom):
        row = rail(y)
        level = median(row)
        if level < 32 or min(row) < .5 * level:
            raise AssertionError(f"weak rail at ({row.index(min(row)) + xs.start}, {y}) "
                                 f"ink={min(row)}, median={level}")
        ratios.append(min(row) / level)

    # Flood the paper from the outside. A broken cap or open join leaks
    # into the padding between the left bracket and the first letter.
    mask = crop.point(lambda p: 255 if p >= 32 else 0)
    ImageDraw.floodfill(mask, (0, 0), 128)
    if mask.getpixel((round(.7 * step), (top + bottom) // 2)) != 0:
        raise AssertionError("frame leaks into the left padding")
    for i, char in enumerate(label[1:-1], 1):
        box = (round(origin + (i + .08) * step) - left, top + band,
               round(origin + (i + .92) * step) - left, bottom - band + 1)
        if (crop.crop(box).getextrema()[1] >= 64) != (char != " "):
            raise AssertionError(f"unexpected letter ink for {char!r} at cell {i}")
    return min(ratios)


def check_row(ink, dpr, rects, text):
    before, after = rects
    if before["width"] != after["width"] or not 0 < before["width"] < COLUMN - 12:
        raise AssertionError(f"expected equal cell widths, got {rects}")
    left, top = math.floor(before["left"] * dpr), math.floor(before["top"] * dpr)
    right, bottom = math.ceil(before["right"] * dpr), math.ceil(before["bottom"] * dpr)
    off, on = [ink.crop((left + dx, top, right + dx, bottom)) for dx in (0, round(COLUMN * dpr))]
    changed = off.tobytes() != on.tobytes()
    if not off.getbbox() or not on.getbbox() or changed != (text in FRAMES):
        raise AssertionError("expected changes only for complete labels in one run")
    start = before["left"] * dpr - left
    step = before["width"] * dpr / len(text)
    return [frame(on, start + a * step, step, text[a:b]) for a, b in FRAMES.get(text, ())]


def check_font(browser, path, rendering):
    cases = [*FRAMES, *CONTROLS, SPLIT]
    with TTFont(path) as font:
        weight = font["OS/2"].usWeightClass
        missing = set("".join(cases)) - set(map(chr, font.getBestCmap()))
        if missing:
            raise AssertionError(f"Missing coverage in {path}: {sorted(missing)}")
    ratios = []
    for dpr in DPRS:
        dark = dpr == 1.25
        page = browser.new_page(viewport={"width": COLUMN * 2, "height": 500}, device_scale_factor=dpr)
        try:
            rows = page.evaluate(CHART, dict(bytes=base64.b64encode(path.read_bytes()).decode(), weight=weight,
                                             scales=SCALES, cases=cases, split=SPLIT, column=COLUMN,
                                             rendering=rendering, dark=dark))
            if len(rows) != len(cases) * len(SCALES):
                raise AssertionError(f"Incomplete raster sheet in {path.name} at DPR={dpr}")
            ink = Image.open(io.BytesIO(page.screenshot(full_page=True))).convert("L")
            if not dark:
                ink = ImageOps.invert(ink)
            for row in rows:
                try:
                    ratios.extend(check_row(ink, dpr, row["rects"], row["text"]))
                except AssertionError as error:
                    raise AssertionError(f"{error} | {path.name} {rendering} {row['text']!r} "
                                         f"{row['size']}px zoom={row['zoom']} DPR={dpr}") from None
        finally:
            page.close()
    controls = (len(CONTROLS) + 1) * len(DPRS) * len(SCALES)
    print(f"{path.name} ss10 {rendering}: {len(ratios)} sealed frames, {controls} controls, "
          f"minimum rail coverage {min(ratios):.0%} of median")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", nargs="*", type=Path, default=DEFAULTS)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    parser.add_argument("--auto-hint", action="store_true", help="Test text-rendering:auto at the same sizes")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        for path in args.fonts:
            check_font(browser, path, "auto" if args.auto_hint else "geometricPrecision")
        browser.close()
