"""Draw the spring revision on an exported Puffin Pocket master. No project writes."""

from pathlib import Path
import sys
import re


def redraw(svg):
    # Preserve all source bytes except the button, extended i and new end panels.
    # Five notched petals, a soft white counter, and the same left edge as before.
    blossom = (
        "M56 42C41 23 53 0 69 0Q79 0 85 9Q88 13 92 8C112 -15 137 19 120 41Q117 48 123 42"
        "C144 20 182 32 166 56Q163 60 168 62Q176 65 176 75C176 91 155 102 138 96Q130 94 137 98"
        "C172 110 167 146 139 139Q134 137 134 142C131 166 95 154 91 126Q88 116 85 126"
        "C80 157 44 165 42 142Q42 137 37 139C5 145 7 104 39 97Q46 94 38 96"
        "C23 101 0 93 0 74Q0 64 9 61Q14 59 10 55C-6 31 35 20 53 45Q61 52 56 42Z"
    )
    center = (
        "M88 61C76 61 67 70 67 81C67 93 76 101 88 101C101 101 110 92 110 81C110 70 100 61 88 61Z"
    )
    flower = f'<g id="button"><path d="{blossom}"/><path fill="white" d="{center}"/></g>'
    svg, n = re.subn(r'<g id="button">[\s\S]*?</g>', flower, svg)
    assert n == 1
    # Ukrainian і shares its stem and flower with Latin i.
    assert svg.count('data-chars="i"') == 1
    svg = svg.replace('data-chars="i"', 'data-chars="iі"')
    cap_i = re.search(r'<g data-chars="I" [^>]*>(.*?)</g>', svg)[1]
    # U+0490: the raised terminal and top arm form a single rounded silhouette.
    ghe = '<use href="#pillar"/><path d="M38 103C38 48 76 21 130 21H355C367 21 372 17 375 4L383 -38C392 -86 418 -105 465 -105C518 -105 541 -77 540 -26L536 98C534 164 503 194 442 192L164 186C91 184 38 175 38 103Z"/>'
    # U+0404: optically taper towards the left, land a little shy of the two beaks.
    ye = '<use href="#moon"/><path d="M157 299C250 301 339 291 448 291C501 291 526 317 526 361C526 408 497 435 450 434C342 431 264 425 158 429Z"/>'
    # U+0407: follow the local capital Yo in compensating for the short page.
    yi = (
        f'<g transform="translate(0 56) scale(1 0.92)">{cap_i}</g>'
        '<use href="#button" transform="translate(28 -115) scale(0.9 0.87)"/>'
        '<use href="#button" transform="translate(234 -115) scale(0.9 0.87)"/>'
    )
    panels = [("Ґ", 563, ghe), ("Є", 650, ye), ("Ї", 420, yi)]
    out = ""
    for col, (ch, width, shape) in enumerate(panels, 5):
        left = 1030 * col + 515 - width // 2
        out += f'  <g data-chars="{ch}" data-width="{width}" transform="translate({left} 13790)">{shape}</g>\n'
    end = " </g>\n</svg>"
    assert svg.count(end) == 1
    return svg.replace(end, out + end)


if __name__ == "__main__":
    src, target = map(Path, sys.argv[1:])
    with target.open("xb") as f:
        f.write(redraw(src.read_bytes().decode()).encode())
