"""Original pen lettering for a roast label and a journal headline."""

import argparse
import runpy
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from letters import extras, lower

base = runpy.run_path(str(Path(__file__).resolve().parents[1] / "drowse" / "draw.py"))


def pen_path(d, ratio):
    # Stretch the pen independently of the centre line.
    pen = SVGPathPen(None, ntos=lambda n: f"{n:.3f}".rstrip("0").rstrip("."))
    parse_path(d, TransformPen(pen, (1, 0, 0, ratio, 0, 0)))
    return pen.getCommands()


def designs(journal):
    letters = {k: (v[0], v[1]) for k, v in base["caps"].items()}
    for k in ("Ц", "Щ"):
        width, d = letters[k]
        letters[k] = (width, d.replace("580", "635").replace("574", "635"))
    letters.update(lower)
    if journal:
        letters.update(
            {
                "aа": (
                    525,
                    "M103 298C187 193 415 206 415 352V644 M415 394C235 408 102 411 102 542C102 693 338 672 415 561",
                ),
                "I": (368, "M102 65H266 M184 65V635 M102 635H266"),
                "i": (226, "M113 244V644 M113 62V93"),
                "j": (285, "M161 244V686Q161 844 66 844 M161 62V93"),
                "l": (222, "M111 25V644"),
                "t": (381, "M144 62V556Q144 686 318 628 M64 244H316"),
                "f": (390, "M131 644V190Q131 -1 328 52 M62 244H301"),
                "r": (390, "M116 244V644 M116 438Q145 217 330 247"),
                "G": (
                    682,
                    "M556 175V94C408 9 112 32 112 350C112 661 396 684 558 593V378H359",
                ),
                "MМ": (846, "M114 635V65L423 628L732 65V635"),
                "R": (
                    646,
                    "M115 635V65H303C594 65 594 364 303 364H115 M317 364Q485 364 490 533Q492 626 581 636",
                ),
                "З": (
                    603,
                    "M117 207V99C302 2 520 55 472 228Q439 333 207 333 M211 333C548 333 555 663 244 640Q134 632 96 558",
                ),
            }
        )
    letters.update({str(i): (630, d) for i, d in enumerate(base["digits"])})
    letters.update(base["signs"])
    letters.update(extras)
    return letters


def sheet(journal):
    print(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10000 17200" data-baseline="700">'
    )
    # A small finishing stroke, editable in one place after handoff.
    if not journal:
        print(
            '<defs><path id="flick" d="M-39 -9Q-17 55 48 7L54 -4Q12 8 -21 -34Z"/></defs>'
        )
    for index, (group, (width, d)) in enumerate(designs(journal).items()):
        c = group[0]
        small = c.islower()
        symbol = not c.isalnum()
        sx = 0.77 if journal else 1.04
        if symbol:
            sx = 0.9 if journal else 1.0
        shear = 0 if journal else -0.044
        pad = 30 if journal else 20
        advance = round(width * sx) + 2 * pad
        # Lintel has a broad upright nib with flat terminals. Keep punctuation
        # and dots round even when the pen is near horizontal.
        broad = journal and not symbol
        thick = 114 if broad else 104
        thin = 46 if broad else (86 if symbol else 102)
        if c in "ijёЁЛлу" or symbol:
            cap = "round"
        else:
            cap = "square" if broad else "round"
        join = "bevel" if broad else "round"
        # Nominal terminal centres in source units.
        low, high = (644, 244) if small else (635, 65)
        height = (461 if journal else 502) if small else 700
        sy = (height - thin) / (low - high)
        dy = 700 - thin / 2 - sy * low
        dx = pad - shear * low
        ratio = sy * thick / thin
        matrix = (
            f"matrix({sx} 0 {shear / ratio:.8f} {thin / thick:.8f} {dx:.5f} {dy:.5f})"
        )
        x = index % 10 * 990
        y = index // 10 * 1130 + 235
        print(
            f'<g data-chars="{escape(group)}" data-width="{advance}" transform="translate({x} {y})">'
        )
        print(
            f'<path transform="{matrix}" d="{pen_path(d, ratio)}" fill="none" stroke="black" stroke-linecap="{cap}" stroke-linejoin="{join}" stroke-width="{thick}"/>'
        )
        if not journal and group in (
            "n",
            "h",
            "m",
            "u",
            "л",
            "п",
            "и",
            "й",
            "н",
            "aа",
            "d",
        ):
            xpos = {
                "n": 431,
                "h": 431,
                "m": 720,
                "u": 431,
                "л": 432,
                "п": 446,
                "и": 446,
                "й": 446,
                "н": 446,
                "aа": 467,
                "d": 467,
            }[group]
            print(f'<use href="#flick" x="{pad + sx * xpos + 43:.2f}" y="655"/>')
        if group == "ж":
            # A little V filed out of the foot. Keep this exception.
            center = pad + sx * 375
            print(f'<path d="M{center - 29:.2f} 710l29 -53l29 53Z" fill="white"/>')
        print("</g>")
    print("</svg>")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("family", choices=("Crema", "Lintel"))
    sheet(parser.parse_args().family == "Lintel")
