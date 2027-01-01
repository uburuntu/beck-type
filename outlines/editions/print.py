"""Typeset both language editions at the common sizes from frame.py."""

import base64
import json
import sys
from html import escape
from pathlib import Path

from frame import COPY
from playwright.sync_api import sync_playwright
from replay import HERE

STOCKS = [
    ("#edb64a", "#253824", "#c03a1a"),
    ("#692534", "#f9e9cb", "#f7774a"),
    ("#193b34", "#f5e5a2", "#ff825a"),
    ("#ef9167", "#3a1a2c", "#fff4c8"),
]

# Four linocut motifs. The paper shows through the veins and seeds.
BRANCH = """
<path d="M84 180Q140 161 173 36 M135 117Q187 92 198 135 M142 98Q103 99 103 127" fill="none" stroke="currentColor" stroke-width="5"/>
<path d="M154 75Q148 14 62 21Q79 71 154 75M162 77Q179 6 254 28Q248 90 162 77M126 144Q64 163 34 88Q109 68 126 144M132 142Q204 128 228 184Q158 202 132 142"/>
<path d="M142 66L85 33M176 67L230 39M115 132L55 98M144 149L208 177" stroke="var(--stock)" stroke-width="3"/>
<g fill="var(--fruit)">
<ellipse cx="200" cy="125" rx="32" ry="35"/><circle cx="139" cy="133" r="31"/><circle cx="102" cy="106" r="23"/>
</g>
<path d="M182 125q0 -15 14 -18M121 131q0 -12 11 -15M89 105q0 -10 9 -12" fill="none" stroke="var(--stock)" stroke-width="5" stroke-linecap="round"/>"""
SUN = """
<circle cx="153" cy="91" r="72" fill="var(--fruit)"/>
<path d="M24 172Q114 52 239 172ZM92 172Q193 28 276 172Z"/>
<path d="M51 157Q122 101 191 172M77 166Q122 131 164 172M201 108L244 159M217 124L224 154" fill="none" stroke="var(--stock)" stroke-width="4"/>
<path d="M67 63q12 0 19 9q6 -14 20 -15q-15 8 -18 24zM46 50q8 -1 13 4l14 -9l-13 16z"/>
"""
CUP = """
<circle cx="133" cy="103" r="82" fill="var(--fruit)"/>
<path d="M54 93H211Q211 158 148 170H110Q60 152 54 93Z"/><path d="M188 92H226C278 92 251 164 182 147L191 133C229 147 257 106 222 106H188Z"/>
<path d="M40 169H250L213 182H80Z"/>
<path d="M106 75q14 -13 1 -26t5 -28M136 75q14 -13 1 -26t5 -28M166 75q14 -13 1 -26t5 -28" fill="none" stroke="currentColor" stroke-width="6"/>
<path d="M78 108Q81 131 104 144" stroke="var(--stock)" stroke-width="5" fill="none"/>
"""
BLOOM = (
    "".join(
        f'<path transform="rotate({a} 150 105)" d="M150 105Q98 36 150 12Q202 36 150 105"/>'
        for a in range(0, 360, 45)
    )
    + """<circle cx="150" cy="105" r="47" fill="var(--stock)"/>
    <ellipse cx="150" cy="105" rx="30" ry="44" transform="rotate(33 150 105)" fill="var(--fruit)"/>
    <path d="M168 66Q134 90 151 106T132 144" fill="none" stroke="var(--stock)" stroke-width="5"/>"""
)


def label(lang, n, name):
    stock, ink, fruit = STOCKS[n % 4]
    art = [BRANCH, BLOOM, CUP, SUN][n % 4]
    price = 810 + n * 15
    lot, weight = ("LOT", "250 g") if lang == "en" else ("ЛОТ", "250 г")
    return f"""
    <article style="--ink:{ink};--stock:{stock};--fruit:{fruit}">
    <div class="line"><span>CREMA</span><span>{lot} 0{n + 1}</span></div>
    <svg viewBox="0 0 300 210" fill="currentColor">{art}</svg>
    <div class="name"><span>{escape(name)}</span></div>
    <div class="line"><span>{weight}</span><span class="price">{price} ₽</span></div>
    </article>"""


def plate(index, name):
    # Cut-paper elevations for the two indexes. A repeat number identifies
    # each study, independent of the selected caption.
    art = PLATES[index]
    return f"""<article><svg viewBox="0 0 340 135" fill="#172b33">
    <rect width="340" height="135" fill="#c2d3d6"/>{art}</svg>
    <div class="line"><span>{index + 1:02}</span>
    <div class="name"><span>{escape(name)}</span></div></div></article>"""


def steps(x, y, count, rise, run):
    return f'<path d="M{x} {y}' + f"v{-rise}h{run}" * count + f'v{rise * count}Z"/>'


def windows(start, y, count, step, width, height):
    return "".join(
        f'<rect x="{start + i * step}" y="{y}" width="{width}" height="{height}"/>'
        for i in range(count)
    )


WALL = '<path fill="#f2e0ba" d="M0 60L200 12V135H0Z"/><path fill="#b44126" d="M200 12L340 48V135H200Z"/>'
ARCH = '<path d="M112 135V83a58 58 0 0 1 116 0V135Z"/>'
SUNSET = '<circle cx="267" cy="45" r="32" fill="#de4924"/>'
PLATES = [
    SUNSET
    + '<path d="M0 74H340V135H0Z"/><path fill="#ddad79" d="M0 85H340L289 135H0Z"/>'
    + windows(0, 46, 18, 20, 2, 33)
    + '<path d="M0 45H340" stroke="#172b33" stroke-width="3"/>',
    WALL + windows(12, 71, 5, 38, 25, 64) + windows(216, 62, 4, 32, 9, 40),
    WALL
    + '<path d="M119 61H179V135H119Z"/><path fill="#dd632a" d="M133 69H179V135H133Z"/>',
    SUNSET
    + steps(0, 135, 8, 14, 25)
    + '<path fill="#f7e3c0" d="M200 23H223V135H200Z"/>',
    WALL
    + '<path d="M83 52H144V90H83ZM79 104H151V135H79Z"/><path fill="#f2e0ba" d="M110 48H114V91H110Z"/>',
    '<path fill="#b54023" d="M0 77L340 28V135H0Z"/>'
    + windows(60, 36, 5, 23, 5, 78)
    + '<path d="M10 36H198L172 50H10Z"/>',
    SUNSET
    + '<path d="M0 53H98V135H0ZM140 87H340V135H140Z"/><path fill="#ffdb9f" d="M0 66L340 108V117L0 75Z"/>',
    WALL + windows(25, 72, 6, 27, 13, 40) + windows(253, 74, 2, 20, 12, 61),
    WALL
    + '<rect x="101" y="52" width="66" height="29"/><rect x="89" y="96" width="90" height="39"/>',
    WALL + windows(15, 80, 7, 28, 11, 35),
    SUNSET + '<path d="M0 135V86L80 22L187 135ZM193 135L219 94L340 57V135Z"/>',
    WALL
    + windows(20, 67, 5, 36, 23, 41)
    + '<rect y="118" width="340" height="17" fill="#488097"/>',
    '<rect width="340" height="135" fill="#b44126"/>'
    + ARCH
    + '<path fill="#efd6a0" d="M137 135V105Q137 64 163 43Q228 46 228 97V135Z"/>',
    WALL + steps(0, 135, 10, 9, 17),
    WALL
    + '<path d="M0 73L161 44V68L17 135H0Z"/><path fill="#e85328" d="M0 54L161 24V48L0 78Z"/>',
    '<path d="M47 22H292V113H47ZM172 22V74M172 88V113M172 63H206M219 63H292" fill="none" stroke="#19282d" stroke-width="6"/><rect fill="#b44126" x="50" y="25" width="119" height="85"/>',
]


def edition(folder, family):
    root = folder / "frames"
    size = min(
        json.loads((root / f"{family}-{lang}-report.json").read_text())["fonts"][0][
            "fit"
        ]["css_px"]
        for lang in COPY[family]
    )
    pages = []
    for lang, lines in COPY[family].items():
        ru = lang == "ru"
        if family == "Crema":
            group = "coffee"
            title = "Зимняя обжарка" if ru else "Winter roasts"
            brand = "Кофейня Крема" if ru else "Crema Roasters"
            caption = "Кофе в зёрнах" if ru else "Whole bean coffee"
            cards = [label(lang, i, line) for i, line in enumerate(lines)]
            step = 4
        else:
            group = "journal"
            title = "Указатель" if ru else "Plate index"
            brand = "Перемычка" if ru else "Lintel"
            caption = "Архитектура двора" if ru else "The courtyard issue"
            cards = [plate(i + 8 * ru, line) for i, line in enumerate(lines)]
            step = 8
        for start in range(0, len(lines), step):
            number = len(pages) + 1
            pages.append(f"""<section class="{group}" style="--size:{size}px" lang="{lang}">
            <header><span>{brand}</span><span>{title} / 04</span></header>
            <main>{"".join(cards[start : start + step])}</main>
            <footer><span>{caption}</span><span>{number:02}</span></footer>
            </section>""")

    src = folder / family / "reopened" / f"{family}.ttf"
    data = base64.b64encode(src.read_bytes()).decode()
    return f"""<!DOCTYPE html><meta charset="utf-8">
        <title>{family} / 04</title><style>
        @font-face{{font-family:{family};src:url(data:font/ttf;base64,{data})}}
        {(HERE / "print.css").read_text()}
        </style>{"".join(pages)}"""


def check(page, family, out):
    page.goto((out / f"{family}.html").as_uri())
    page.emulate_media(media="print")
    page.evaluate("document.fonts.ready")
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    doc = session.send("DOM.getDocument")["root"]["nodeId"]
    nodes = session.send("DOM.querySelectorAll", {"nodeId": doc, "selector": "span"})[
        "nodeIds"
    ]
    for node in nodes:
        fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert (
            len(fonts) == 1
            and fonts[0]["isCustomFont"]
            and fonts[0]["familyName"] == family
        ), fonts
    assert (
        page.locator(".name span").all_text_contents()
        == COPY[family]["en"] + COPY[family]["ru"]
    )
    overflow = page.locator("span,svg,article,footer").evaluate_all("""els=>els.flatMap(e=>{
      const box=e.getBoundingClientRect(), p=e.parentElement.getBoundingClientRect();
      if(box.left<p.left-.1 || box.right>p.right+.1 || box.top<p.top-.1 || box.bottom>p.bottom+.1)
         return [[e.tagName,e.textContent.slice(0,35),box.toJSON(),p.toJSON()]]
      return []
    })""")
    assert not overflow, overflow[:2]
    if family == "Crema":
        widths = page.locator(".price").evaluate_all(
            "els=>els.map(e=>e.getBoundingClientRect().width)"
        )
        assert len(widths) == 16 and max(widths) - min(widths) < 0.02, widths
    page.pdf(
        path=out / f"{family}.pdf", print_background=True, prefer_css_page_size=True
    )
    page.locator("section").first.screenshot(path=out / f"{family}.png")
    print(family, len(nodes), "custom font selections verified")


def trial(folder):
    out = folder / "print"
    out.mkdir()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            viewport={"width": 816, "height": 1056}, device_scale_factor=2
        )
        for family in COPY:
            (out / f"{family}.html").write_text(edition(folder, family))
            check(page, family, out)
        browser.close()


if __name__ == "__main__":
    trial(Path(sys.argv[1]).resolve())
