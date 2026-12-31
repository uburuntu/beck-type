"""Extend a fresh Puffin Pocket handoff's SVG master without reserializing its drawings."""

from pathlib import Path
import argparse
import json
import xml.etree.ElementTree as ET

# Add the Ґ flag as part of the shoulder rather than dropping a dot on Г.
# The cross stroke of Є uses the native С bowl. Its soft end sits behind the
# tips of the C so that both counters stay open under low-resolution hinting.
PARTS = """  <g id="raised-arm"><use href="#pillar"/><path d="M130 21C203 21 299 25 348 20L347 -21C344 -84 373 -114 440 -114C507 -114 536 -80 535 -18L536 109C537 161 507 193 449 192L164 186C91 184 38 175 38 103C38 50 76 21 130 21Z"/></g>
  <g id="east-moon"><use href="#moon"/><path d="M179 295L350 292C403 291 428 316 428 360C428 405 401 431 349 431L180 428Z"/></g>
"""
# Drawing and page grids are the same 1000 units per em. The two dot sizes
# balance the existing Ё/ё button rhythm with the narrower stems of І/і.
DRAWINGS = {
    "Ґ": (555, '<use href="#raised-arm"/>'),
    "ґ": (470, '<use href="#raised-arm" transform="translate(0 175) scale(0.84 0.75)"/>'),
    "Є": (654, '<use href="#east-moon"/>'),
    "є": (540, '<use href="#east-moon" transform="translate(3 175) scale(0.82 0.75)"/>'),
    "Ї": (
        420,
        '<g transform="translate(0 56) scale(1 0.92)"><use href="#pillar" transform="translate(70 0)"/><use href="#top" transform="translate(-4 0) scale(0.75 0.98)"/><use href="#foot" transform="translate(-6 0) scale(0.73 1)"/></g><use href="#button" transform="translate(23 -115) scale(0.9 0.87)"/><use href="#button" transform="translate(239 -115) scale(0.9 0.87)"/>',
    ),
    "ї": (
        358,
        '<use href="#short" transform="translate(50 0)"/><use href="#button" transform="translate(17 11) scale(0.79 0.83)"/><use href="#button" transform="translate(202 11) scale(0.79 0.83)"/>',
    ),
}


def extend(master: str) -> str:
    assert 'viewBox="0 0 10300 14700"' in master, "Use a fresh Puffin Pocket handoff"
    # Append to existing groups. Keep one original drawing for each.
    for group, extra in [("I", "І"), ("i", "і"), ("&#x27;’", "ʼ")]:
        token = f'data-chars="{group}"'
        assert master.count(token) == 1
        master = master.replace(token, f'data-chars="{group}{extra}"')
    rows = []
    for i, (letter, (width, ink)) in enumerate(DRAWINGS.items()):
        x = 515 + i * 1030 - width // 2
        rows.append(
            f'  <g data-chars="{letter}" data-width="{width}" transform="translate({x} 14840)">{ink}</g>\n'
        )
    extra_guides = "".join(
        f'  <path d="M0 {y}h10300" stroke="{color}" stroke-width="6"/>\n'
        for y, color in [(14860, "#f6caa4"), (15030, "#abdacf"), (15540, "#ffb2a4")]
    )
    svg = master.replace('10300 14700"', '10300 15750"').replace(" </defs>", PARTS + " </defs>")
    svg = svg.replace(' </g>\n <g id="art">', extra_guides + ' </g>\n <g id="art">')
    svg = svg.replace(" </g>\n</svg>", "".join(rows) + " </g>\n</svg>")
    assert set(DRAWINGS) <= {g.get("data-chars") for g in ET.fromstring(svg).iter()}
    return svg


def pairs(original: dict) -> dict:
    """Keep every original pair. Extend the round-letter and Г classes."""
    additions = {}
    for pair, value in original.items():
        left, right = pair
        for first in {"Г": "ГҐ", "г": "гґ", "С": "СЄ"}.get(left, left):
            for last in {"С": "СЄ", "с": "сє"}.get(right, right):
                if first + last not in original:
                    additions[first + last] = value
    return dict(sorted(additions.items()))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("before", type=Path)
    ap.add_argument("outline", type=Path)
    ap.add_argument("svg", type=Path)
    ap.add_argument("kern", type=Path)
    args = ap.parse_args()
    source = args.before.read_text(encoding="utf-8")
    original = json.loads(args.outline.read_text(encoding="utf-8"))
    args.svg.write_text(extend(source), encoding="utf-8")
    args.kern.write_text(
        json.dumps(pairs(original["kern"]), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
