"""Fictional poster and face specimen. Pure vector artwork and embedded local private TTFs."""

from pathlib import Path
import random, sys, base64, json
from html import escape

ROOT = Path(__file__).resolve().parent
ART = ROOT / "art"


def font(name, path):
    data = base64.b64encode(path.read_bytes()).decode()
    return f"@font-face{{font-family:'{name}';src:url(data:font/ttf;base64,{data}) format('truetype');font-display:block;}}"


def document(svg, fonts, title):
    css = "*{margin:0}html,body{background:#211042}svg{display:block;width:100%;height:auto}text{font-kerning:normal;text-rendering:geometricPrecision}"
    return f'<!doctype html>\n<html lang="en"><meta charset="utf-8"><title>{title}</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}{fonts}</style><body>{svg}</body></html>'


def stars():
    r = random.Random(96)
    for i in range(135):
        x, y = r.uniform(35, 1040), r.uniform(80, 750)
        if 62 < x < 1000 and y < 500:
            continue
        if 150 < x < 930 and y > 535:
            continue
        size = r.choice([1.5, 2.5, 3, 3.7])
        if r.random() > 0.8:
            yield f'<use href="#spark" fill="#fff2cd" transform="translate({x:.1f} {y:.1f}) scale({size / 12:.2f})"/>'
        else:
            yield f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size}" fill="#fff2cd" opacity=".84"/>'


def floor():
    ys = [998, 1005, 1016, 1033, 1060, 1102, 1167, 1269]

    def x(i, y):
        return 540 + (i - 0.27) * (y - 955) * 1.24

    for j, (a, b) in enumerate(zip(ys, ys[1:])):
        for i in range(-14 + (j % 2), 14, 2):
            yield f'<path d="M{x(i, a):.1f} {a}H{x(i + 1, a):.1f}L{x(i + 1, b):.1f} {b}H{x(i, b):.1f}Z"/>'


def title():
    def t(word, pt, x, y, fill, stroke="none", w=0):
        return f'<text x="{x}" y="{y}" font-size="{pt}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" paint-order="stroke fill">{word}</text>'

    for word, pt, x, y, fill in [
        ("ROLLER", 241, -8, -2, "#fff4cf"),
        ("DAZE", 247, 26, 191, "#ffdf3c"),
    ]:
        for d in range(25, -1, -5):
            yield t(word, pt, x + int(0.72 * d), y + d, "#211042", "#211042", 24)
        yield t(word, pt, x + 10, y + 15, "#ff528c", "#ff528c", 9)
        yield t(word, pt, x + 4, y + 8, "#211042", "#211042", 13)
        yield t(word, pt, x, y, fill, "#211042", 13)


def with_notice(work, svg):
    notice = escape((work / "03-shine/RIGHTS.txt").read_text().strip())
    return svg.replace("</desc>", f" {notice}</desc>", 1)


def flyer(work):
    svg = (ART / "flyer.svg").read_text()
    for key, value in [
        ("TITLE", "".join(title())),
        ("STARS", "".join(stars())),
        ("FLOOR", "".join(floor())),
        ("SKATE", (ART / "skate.svg").read_text()),
    ]:
        svg = svg.replace("{{" + key + "}}", value)
    svg = with_notice(work, svg)
    face = font("Sunwheel", work / "03-shine/Sunwheel.ttf")
    style = face + "text{font-kerning:normal;text-rendering:geometricPrecision}"
    (work / "Roller-Daze.svg").write_text(
        svg.replace("<defs>", "<defs><style>" + style + "</style>", 1)
    )
    (work / "Roller-Daze.html").write_text(
        document(svg, face, "Roller Daze • Sunwheel Roller Rink")
    )


def specimen(work):
    svg = with_notice(work, (ART / "specimen.svg").read_text())
    revised = set(json.loads((work / "compare.json").read_text())["changes"]["redrawn"])

    def row(chars, baseline, step):
        for i, c in enumerate(chars):
            x = 680 + step * (i - (len(chars) - 1) / 2)
            fill = "#006e72" if c == "L" else "#c72261" if c in revised else "#211042"
            yield f'<text x="{x:g}" y="{baseline}" fill="{fill}">{c}</text>'

    svg = svg.replace(
        "{{CHARACTERS}}",
        "".join(row("ABCDEFGHIJKLM", 688, 96)) + "".join(row("NOPQRSTUVWXYZ", 784, 96)),
    )
    svg = svg.replace("{{NUMBERS}}", "".join(row("0123456789:!*-./", 897, 78)))
    js = (ART / "timer.js").read_text()
    fonts = font("Sunwheel", work / "03-shine/Sunwheel.ttf") + font(
        "Round", work / "02-fitted/Sunwheel.ttf"
    )
    (work / "Sunwheel.html").write_text(
        document(svg + "<script>" + js + "</script>", fonts, "Sunwheel • Type and Score Specimen")
    )


if __name__ == "__main__":
    work = Path(sys.argv[1])
    flyer(work)
    specimen(work)
