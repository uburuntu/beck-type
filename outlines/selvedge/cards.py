"""Build editable A4 specimen cards from the catalogue's weave definitions."""

import argparse
from pathlib import Path
from xml.sax.saxutils import escape

from catalogue import VIETNAMESE
from playwright.sync_api import sync_playwright

LEGENDS = {
    "en": ("SAMPLE", "Threads per cm", "Dimensions", "cm"),
    "ru": ("ОБРАЗЕЦ", "Нитей на см", "Размер", "см"),
    "vi": ("MẪU", "Số sợi mỗi cm", "Kích thước", "cm"),
}


def fabrics():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(offline=True)
        page.add_script_tag(path=Path(__file__).with_name("weave.js"))
        result = page.evaluate("""() => fabrics.map((f,i) => ({
            ...f, warps:Array.from({length:90}, (_,x) => yarn(i,x,true)),
            picks:Array.from({length:16}, (_,y) => yarn(i,y,false)),
            grid:Array.from({length:f.repeat}, (_,y) =>
            Array.from({length:f.repeat}, (_,x) => f.over(x,y)))
        }))""")
        browser.close()
    for swatch, copy in zip(result, VIETNAMESE, strict=True):
        swatch["vi"] = copy
    return result


def band(fabric):
    # Group threads by colour to keep the live vector chart light in Inkscape.
    grid = fabric["grid"]
    period = len(grid)
    paths = {}
    for y, pick in enumerate(fabric["picks"]):
        paths.setdefault(pick, []).append(f"M0 {y * 10}h900v10H0Z")
    raised = {}
    for y in range(16):
        for x, warp in enumerate(fabric["warps"]):
            if grid[y % period][x % period]:
                raised.setdefault(warp, []).append(f"M{x * 10} {y * 10}h10v10h-10Z")
    return "\n".join(
        f'<path d="{"".join(path)}" fill="{color}"/>'
        for layer in [paths, raised]
        for color, path in layer.items()
    )


def card(fabric, lang, x, y):
    title, fibre, weave, _ = fabric[lang]
    w, h = fabric["size"]
    a, b = fabric["density"]
    label, line, dimensions, cm = LEGENDS[lang]
    ink = fabric["warp"][0]
    paths = [
        f'<g id="card-{lang}-{fabric["number"]}" transform="translate({x},{y})">',
        '<rect width="900" height="850" fill="#faf7ef"/>',
        band(fabric),
        '<path d="M50 295H850 M50 572H850" stroke="#948d76" stroke-width="2"/>',
    ]

    def text(left, base, size, weight, value, end=False, color="#1b302e"):
        paths.append(
            f'<text x="{left}" y="{base}" font-size="{size}" font-weight="{weight}"'
            f' text-anchor="{"end" if end else "start"}" fill="{color}"'
            f">{escape(value)}</text>"
        )

    text(50, 249, 42, 600, "SELVEDGE", color=ink)
    text(850, 249, 40, 500, label + " / " + fabric["number"], True, ink)
    text(46, 438, 128, 700, title)
    text(50, 519, 47, 400, fibre + " · " + weave)
    text(50, 655, 43, 400, line)
    text(850, 655, 45, 600, f"{a} × {b}", True)
    text(50, 743, 43, 400, dimensions)
    text(850, 743, 45, 600, f"{w} × {h} {cm}", True)
    paths.append("</g>")
    return "\n".join(paths)


def sheet(languages=("en", "ru")):
    rows = [
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" '
            'viewBox="0 0 2100 2970" font-family="Selvedge">'
        )
    ]
    for row, fabric in enumerate(fabrics()):
        for col, lang in enumerate(languages):
            x, y = 110 + 980 * col, 130 + 930 * row
            rows.append(card(fabric, lang, x, y))
            for u, dx in ((x, -1), (x + 900, 1)):
                for v, dy in ((y, -1), (y + 850, 1)):
                    rows.append(
                        f'<path d="M{u + dx * 10} {v}h{dx * 24} M{u} {v + dy * 10}v{dy * 24}" stroke="#706b5d" stroke-width="1.5"/>'
                    )
    return "\n".join([*rows, "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "columns", nargs="?", default="en-ru", choices=["en-ru", "en-vi", "ru-vi"]
    )
    options = parser.parse_args()
    options.output.write_text(sheet(options.columns.split("-")))
