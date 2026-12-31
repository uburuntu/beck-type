"""Assemble a local, dependency-free edition of Листи в гори."""

import argparse
from base64 import b64encode
from html import escape
from math import sin
from pathlib import Path
from random import Random
from shutil import copyfile

HERE = Path(__file__).resolve().parent / "src"


def source(file):
    return (HERE / file).read_text(encoding="utf-8")


def use(part, x, y, scale=1.0, color="#30745e", tilt=0):
    transform = f"translate({round(x)} {round(y)}) rotate({tilt}) scale({scale:.3f})"
    return f'<use href="#{part}" color="{color}" transform="{transform}"/>'


def illustrations():
    """Scatter original motifs deterministically, keeping the scene static at rest."""
    rnd = Random(714)
    flowers = ["#fff2c0", "#ffd133", "#f74d2b", "#fff6cf", "#ffa331"]

    def firs():
        for x in range(-270, 1720, 14):
            y = -154 + 24 * sin(x / 117) - 34 * sin(x / 145)
            yield use("spruce", x, y, rnd.uniform(0.19, 0.34), "#38858a")

    def meadow():
        # Distant hamlets on the right and left slopes.
        for x, y in [(14, -185), (368, -108), (782, -129), (944, -169), (1510, -190)]:
            for j in range(9):
                yield use(
                    "pine",
                    x + rnd.randint(-115, 100),
                    y + rnd.randint(-14, 25),
                    rnd.uniform(0.18, 0.32),
                    rnd.choice(["#377e62", "#568e4d"]),
                )
            for j in range(rnd.randrange(2, 4)):
                yield use(
                    "house",
                    x - 76 + j * 61,
                    y + j * 6,
                    rnd.uniform(0.17, 0.23),
                    rnd.choice(["#c44e36", "#a7552f", "#196177"]),
                )
        for x in range(-100, 1600, 17):
            y = rnd.randint(-104, -72)
            yield f'<path d="M{x} {y}l10 -3" stroke="#e0db66" stroke-width="3" stroke-linecap="round"/>'

    def bridge():
        for x in range(-500, 1820, 144):
            yield f"""<path d="M{x} 205V32L{x + 144} 199M{x} 199L{x + 144} 32" stroke="#48362c" stroke-width="21" fill="none"/>
<path d="M{x} 205V32L{x + 144} 199M{x} 199L{x + 144} 32" stroke="#946038" stroke-width="12" fill="none"/>
<path d="M{x} 41H{x + 144}M{x} 17H{x + 144}" stroke="#583727" stroke-width="17"/>
<path d="M{x} 28H{x + 144}" stroke="#c77d43" stroke-width="15"/>
<path d="M{x + 6} 28H{x + 150}" stroke="#704428" stroke-width="8" stroke-dasharray="8 64"/>"""

    def borders():
        for x in range(-235, 1720, 22):
            y = 142 + 20 * sin(x / 98) - 18 * sin(x / 163)
            h = rnd.randint(38, 60)
            yield f'<ellipse cx="{x}" cy="{y:.0f}" rx="{h}" ry="{h}" fill="#226b51"/>'
            yield use(
                "flower",
                x + 16,
                y - h + 14,
                rnd.uniform(0.45, 1.1),
                rnd.choice(flowers),
                rnd.randint(-23, 23),
            )

    def platform():
        # The platform stays with the mailbox as the next stop arrives.
        yield '<path d="M-128 -11Q28 -26 221 -23L942 -27V415H-141L-215 180L-167 125Z" fill="#488242"/>'
        yield '<path d="M-151 -3Q26 -19 221 -23L942 -27V26L-179 55Z" fill="#b0c351"/>'
        yield '<path d="M-146 -5H940" stroke="#704b2d" stroke-width="18" stroke-linecap="round"/>'
        yield '<path d="M-151 -7H940" stroke="#d99c4f" stroke-width="8" stroke-linecap="round"/>'
        for x in range(-120, 610, 16):
            if x < -48 or 35 < x < 89 or x > 206:
                yield use(
                    "flower",
                    x,
                    rnd.randint(23, 55),
                    rnd.uniform(0.6, 1.1),
                    rnd.choice(flowers),
                    rnd.randint(-13, 13),
                )
        for x in range(-104, 720, 13):
            yield use(
                "flower",
                x,
                rnd.randint(105, 164),
                rnd.uniform(0.8, 1.3),
                rnd.choice(flowers),
                rnd.randint(-20, 22),
            )

    def embroidery():
        motif = (
            '<path d="M0 10L10 0L20 10L10 20ZM24 10L34 0L44 10L34 20Z" fill="#d14b30"/>'
            '<path d="M5 10L10 5L15 10L10 15ZM29 10L34 5L39 10L34 15Z" fill="#ffe8ac"/>'
            '<path d="M16 2L22 8L28 2M16 18L22 12L28 18" fill="#176459"/>'
        )
        return b64encode(
            (
                '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="20">' + motif + "</svg>"
            ).encode()
        ).decode()

    return {
        "SUN_RAYS": "".join(
            f'<path d="M0 -82V-{103 if n % 2 else 94}" transform="rotate({15 * n})"/>'
            for n in range(24)
        ),
        "DISTANT_FIRS": "".join(firs()),
        "MEADOW": "".join(meadow()),
        "BRIDGE": "".join(bridge()),
        "BORDERS": "".join(borders()),
        "PLATFORM": "".join(platform()),
        "EMBROIDERY": embroidery(),
        "TEXTURE": b64encode(
            b'<svg xmlns="http://www.w3.org/2000/svg" width="170" height="170"><filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="3" stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/></filter><path fill="#000" d="M0 0H170V170H0Z" filter="url(#grain)"/></svg>'
        ).decode(),
    }


def build(font, notice, output):
    font_data = font.read_bytes()
    kind = {b"\x00\x01\x00\x00": "ttf", b"OTTO": "otf", b"wOF2": "woff2", b"wOFF": "woff"}.get(
        font_data[:4]
    )
    if not kind:
        raise ValueError("Expected a TTF, OTF, WOFF or WOFF2 file")
    html = source("game.html")
    pieces = {
        "STYLE": source("game.css"),
        "SCRIPT": source("game.js"),
        "VALLEY": source("valley.svg"),
        "ENGINE": source("engine.svg"),
        "FRIENDS": source("friends.svg"),
        **illustrations(),
        "FONT": "data:font/" + kind + ";base64," + b64encode(font_data).decode("ascii"),
        "NOTICE": escape(notice.read_text(encoding="utf-8").strip()),
    }
    for name, content in pieces.items():
        html = html.replace("{{" + name + "}}", content)
    output.mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_text(html, encoding="utf-8")
    target_notice = output / "RIGHTS.txt"
    if target_notice.resolve() != notice.resolve():
        copyfile(notice, target_notice)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ["font", "notice", "output"]:
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.font, args.notice, args.output)
