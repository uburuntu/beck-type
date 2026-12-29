"""Check opt-in, fixed-pitch ASCII arrows in Chromium after building Wayline and Wayline Narrow.

Run python3 tests/arrow_raster.py, or pass local font paths and --feature ssNN.
Requires Playwright, Pillow, FontTools and Chromium. No server or network needed.
"""

import argparse
import base64
import io
import math
from pathlib import Path
from statistics import median

from fontTools.ttLib import TTFont
from PIL import Image, ImageOps
from playwright.sync_api import sync_playwright


DIST = Path(__file__).resolve().parents[1] / "dist"
DEFAULTS = [DIST / f"{stem}-{style}.ttf" for stem in ("BeckWayline", "BeckWaylineNarrow")
            for style in ("Regular", "Bold")]
ARROWS = ("-->", "---->", "<-->")
CONTROLS = ("a-b - > ->", "---> <--->", "<!-- !-->", "=> -->-")
SCALES = ((14, 1), (16, 1), (14, 1.125), (22, 1), (32, 1))
DPRS = (1, 1.25, 2)
# Both columns must start at the same physical pixel phase, even at fractional DPR.
COLUMN = 320


CHART = """async ({font, weight, feature, scales, cases, column}) => {
    const face = new FontFace("RasterProbe", 'url(data:font/ttf;base64,' + font + ')',
                              {weight: String(weight)});
    document.fonts.add(await face.load());
    document.body.style.margin = "0";
    const rows = [];
    let top = 0;
    for (const [size, zoom] of scales) {
        for (const text of cases) {
            const pair = [];
            for (const on of [0, 1]) {
                const box = document.createElement("div");
                box.style.cssText = 'position:absolute;white-space:pre;font-size:0';
                box.style.left = (8 + on * column + (zoom === 1 ? 0 : 0.5)) + 'px';
                box.style.top = top + 'px';
                const run = document.createElement("span");
                run.textContent = text;
                run.style.font = weight + ' ' + size + 'px/1.5 RasterProbe';
                run.style.fontFeatureSettings = '"' + feature + '" ' + on;
                run.style.zoom = zoom;
                box.append(run);
                document.body.append(box);
                pair.push(run);
            }
            rows.push({size, zoom, text, pair});
            top += Math.ceil(size * zoom * 1.6);
        }
    }
    await document.fonts.ready;
    return rows.map(({pair, ...row}) => ({...row, rects: pair.map(run =>
        run.getBoundingClientRect().toJSON())}));
}"""


def shaft_ratio(ink, origin, advance, count):
    """Find the darkest shaft row and check every column across all joins.

    Stay clear of the arrowheads, extending a quarter cell beyond the first
    and last joins. Compare with this row's own median to allow antialiasing.
    """
    start = math.floor(origin + 0.75 * advance)
    end = math.ceil(origin + (count - 0.75) * advance)
    rows = [[ink.getpixel((x, y)) for x in range(start, end)] for y in range(ink.height)]
    shaft = max(rows, key=median)
    normal, weakest = median(shaft), min(shaft)
    x = start + shaft.index(weakest)
    join = round((x + 0.5 - origin) / advance)
    if normal < 32:
        raise AssertionError(f"E_ARROW_SHAFT median ink {normal}/255, expected at least 32/255")
    if weakest < normal / 2:
        raise AssertionError(
            f"E_ARROW_SEAM near join {join}/{count - 1}, column {x}: "
            f"ink {weakest}/255, expected at least half the shaft median ({normal}/255)"
        )
    return weakest / normal


def check_row(ink, dpr, text, rects):
    off, on = rects
    if off["width"] != on["width"] or not 0 < on["width"] < COLUMN - 10:
        raise AssertionError(f"E_ARROW_WIDTH expected equal widths, got {off['width']} and {on['width']}")
    left = math.floor(off["left"] * dpr) - 1
    top = math.floor(off["top"] * dpr)
    right = math.ceil(off["right"] * dpr) + 1
    bottom = math.ceil(off["bottom"] * dpr)
    before, after = [
        ink.crop((left + dx, top, right + dx, bottom))
        for dx in (0, round(COLUMN * dpr))
    ]
    if before.getbbox() is None or after.getbbox() is None:
        raise AssertionError("E_ARROW_EMPTY expected ink in both crops")
    changed = before.tobytes() != after.tobytes()
    if changed != (text in ARROWS):
        raise AssertionError("E_ARROW_PIXELS " + ("control changed" if changed else "arrow unchanged"))
    if text in ARROWS:
        return shaft_ratio(after, off["left"] * dpr - left, on["width"] * dpr / len(text), len(text))


def check_font(browser, path, feature):
    with TTFont(path) as font:
        weight = font["OS/2"].usWeightClass
        missing = set("".join(ARROWS + CONTROLS)) - set(map(chr, font.getBestCmap()))
        if missing:
            raise AssertionError(f"E_ARROW_FALLBACK {path.name} missing {sorted(missing)}")
    data = dict(
        font=base64.b64encode(path.read_bytes()).decode(), weight=weight, feature=feature,
        scales=SCALES, cases=ARROWS + CONTROLS, column=COLUMN,
    )
    ratios = []
    for dpr in DPRS:
        page = browser.new_page(viewport={"width": 2 * COLUMN, "height": 360}, device_scale_factor=dpr)
        try:
            rows = page.evaluate(CHART, data)
            ink = ImageOps.invert(Image.open(io.BytesIO(page.screenshot(full_page=True))).convert("L"))
            for row in rows:
                try:
                    ratio = check_row(ink, dpr, row["text"], row["rects"])
                except AssertionError as error:
                    raise AssertionError(
                        f"{error} | {path.name} {feature} {row['text']!r} "
                        f"{row['size']}px zoom={row['zoom']} DPR={dpr}"
                    ) from None
                if ratio is not None:
                    ratios.append(ratio)
        finally:
            page.close()
    controls = len(CONTROLS) * len(SCALES) * len(DPRS)
    print(f"{path.name} {feature}: {len(ratios)} arrows, {controls} controls, "
          f"minimum shaft coverage {min(ratios):.0%} of median")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", nargs="*", type=Path, default=DEFAULTS)
    parser.add_argument("--feature", default="ss06")
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        for path in args.fonts:
            check_font(browser, path, args.feature)
        browser.close()


if __name__ == "__main__":
    main()
