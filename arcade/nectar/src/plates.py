"""The block prints used in Nectar. Each motif has its origin at the centre."""

import base64
import struct
import zlib
from pathlib import Path
from random import Random


def grain():
    """A repeat of flecks in warm white and dark umber, in RGBA."""
    rnd = Random(8712)
    rows = []
    for y in range(211):
        line = bytearray([0])
        for x in range(257):
            c = (255, 248, 205) if rnd.random() < 0.47 else (26, 6, 8)
            line.extend((*c, int(rnd.triangular(0, 63, 0))))
        rows.append(line)

    def chunk(name, body):
        return (
            struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
        )

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">2I5B", 257, 211, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(png).decode()


def plates():
    rnd = Random(1492)
    svg = []
    emit = svg.append

    def start(name):
        emit(f'<g id="{name}">')

    def end():
        emit("</g>")

    def rotate(a, sx=1, sy=1):
        emit(f'<g transform="rotate({a:.2f}) scale({sx:.2f} {sy:.2f})">')

    def use(name, x, y, s=1, a=0, m=1):
        emit(
            f'<use href="#{name}" transform="translate({x} {y}) rotate({a:.2f}) scale({s * m:.3f} {s:.3f})"/>'
        )

    def path(c, d):
        emit(f'<path fill="{c}" d="{d}"/>')

    def line(c, w, d):
        emit(f'<path stroke="{c}" stroke-width="{w}" stroke-linecap="round" fill="none" d="{d}"/>')

    def dot(c, x, y, r):
        emit(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')

    honey, cream, forest = "#ffbf43", "#fff1c1", "#11372f"
    dry, teal, lime = "#a75c1c", "#33684c", "#9ab960"
    packet = Path(__file__).with_name("packet.svg").read_text()
    emit(packet[packet.index(">") + 1 : packet.rindex("</svg>")])

    # The three new open flowers and their centres all fit in a 200-unit square.
    start("daisy")
    for i in range(17):
        rotate(i * 360 / 17 + rnd.uniform(-3, 3), rnd.uniform(0.84, 1.1), rnd.uniform(0.82, 0.99))
        path("#d59f49", "M0 -1C-9 -8 -29 -94 -4 -99Q25 -103 12 -49Q9 -18 0 -1")
        path(
            "#fffde2" if i % 2 else "#ffeaa5",
            "M0 -1C-7 -12 -27 -94 -4 -99Q21 -105 11 -52Q8 -18 0 -1",
        )
        path("#e8c474", "M0 -23Q-9 -47 -6 -84L0 -46L7 -74Q5 -39 0 -23")
        path("white", "M-11 -73Q-12 -96 -2 -96L-4 -90L-5 -91Z")
        end()
    dot(dry, 0, 0, 33)
    dot("#e99019", 0, -1, 31)
    dot(honey, 0, -6, 24)
    for i in range(15):
        rotate(i * 24)
        dot("#ffdc63", 0, -26, 4)
        dot(dry, 5, -17, 2)
        dot("#fff7a0", 9, -7, 2)
        end()
    end()

    start("cornflower")
    for i in range(9):
        rotate(i * 40 + rnd.uniform(-3, 3), 1, rnd.uniform(0.82, 1.01))
        path(
            "#352f74",
            "M0 -12Q-21 -40 -35 -88L-15 -78L-11 -104L8 -84L22 -99L18 -70L32 -74Q23 -45 0 -12",
        )
        path(
            "#7390ff" if i % 2 else "#91b4ff",
            "M0 -19Q-10 -47 -35 -88L-15 -78L-11 -104L8 -84L22 -99L18 -70L32 -74Q19 -50 0 -19",
        )
        path(
            "#4557b8", "M0 -23Q-2 -43 -23 -73L-4 -56L-8 -93L2 -57L16 -85L6 -49L18 -63Q10 -45 0 -23"
        )
        path("#d2e6ff", "M-9 -102L-11 -79L-15 -78ZM-27 -82L-16 -67L-16 -76Z")
        end()
    for i in range(14):
        rotate(i * 360 / 14)
        path("#322862", "M-3 -9Q-9 -36 -1 -51Q10 -38 3 -15")
        path("#c5bcff", "M-3 -19Q0 -29 -2 -45Q4 -36 -3 -19")
        dot("#ffde70", 0, -48, 3.2)
        end()
    dot("#26224e", 0, 0, 26)
    for i in range(9):
        rotate(i * 40)
        dot("#d6b7ef", 0, -17, 3)
        end()
    dot("#fbb1b4", 0, 0, 6)
    end()

    start("marigold")
    for i in range(10):
        rotate(i * 36 + rnd.uniform(-3, 3), 1, rnd.uniform(0.91, 1.0))
        path("#c24714", "M0 -19C-32 -41 -50 -96 -21 -92Q-3 -109 12 -94Q42 -100 29 -56Q19 -40 0 -19")
        path(
            "#ffca27" if i % 2 else "#ffac1f",
            "M0 -13C-29 -39 -45 -96 -21 -92Q-4 -109 12 -94Q39 -100 28 -56Q19 -39 0 -13",
        )
        path(
            "#fff186",
            "M-30 -81Q-32 -95 -21 -92Q-5 -108 11 -94Q26 -99 30 -81Q22 -93 11 -90Q-8 -99 -21 -86Z",
        )
        path("#e77910", "M0 -21L-22 -72L-5 -50L-3 -87L4 -53L19 -79Q13 -42 0 -21")
        end()
    for i in range(14):
        rotate(i * 360 / 14)
        path("#973611", "M-5 -14Q-17 -38 0 -46Q13 -35 6 -17")
        path("#ff9351", "M0 -15Q-10 -33 0 -42Q9 -35 0 -15")
        end()
    dot("#5a2c1e", 0, 0, 29)
    for i in range(15):
        rotate(i * 24)
        dot("#ffb83a", 0, -26, 4)
        dot("#c67723", 0, -15, 2)
        end()
    end()

    start("trefoil")
    for a in (20, 140, 260):
        rotate(a)
        path("#37785a", "M0 0C-52 -27 -40 -73 -5 -52C24 -76 49 -44 0 0")
        path("#5c9562", "M0 0Q-3 -23 -5 -52C24 -76 49 -44 0 0")
        path("#9abc69", "M-26 -39Q-14 -41 -5 -31L11 -45L22 -43L-4 -25Z")
        end()
    dot("#9abc69", 0, 0, 6)
    end()

    start("sprig")
    line("currentColor", 2.5, "M0 0Q-45 -31 -35 -129")
    for i, (x, y) in enumerate([(-12, -12), (-24, -33), (-31, -57), (-35, -81), (-36, -104)]):
        size = 1 - i * 0.11
        emit(f'<g transform="translate({x} {y}) rotate({-26 + i * 8}) scale({size:.2f})">')
        path("currentColor", "M0 0Q-43 -3 -51 -40Q-25 -41 0 0ZM0 -3Q-1 -35 26 -53Q31 -20 0 -3Z")
        end()
    path("currentColor", "M-35 -116Q-53 -147 -24 -169Q-9 -144 -35 -116")
    end()

    start("star")
    path("currentColor", "M0 -17Q2 -3 12 0Q2 3 0 17Q-2 3 -12 0Q-2 -3 0 -17")
    end()

    # Woven skep, with a loop, bands of straw, twine and a curved entrance.
    start("hive")
    path("#723417", "M-14 -62Q-27 -103 0 -105Q26 -101 14 -61H6Q18 -96 0 -96Q-18 -95 -6 -61Z")
    path(honey, "M-13 -63Q-25 -103 0 -105Q26 -101 13 -61H10Q18 -99 0 -99Q-18 -98 -10 -61Z")
    path("#8e4113", "M-81 71C-85 -52 -31 -81 0 -81C32 -81 90 -42 81 71Z")
    for i, (y, w) in enumerate(
        [(-67, 30), (-48, 51), (-28, 65), (-7, 73), (15, 77), (37, 80), (59, 82)]
    ):
        emit(f'<g transform="translate(0 {y}) scale({w / 80:.3f} 1)">')
        path("#9b4514", "M-70 14C-87 13 -88 -1 -73 -6Q0 -21 73 -6C87 -1 85 13 71 14Q0 7 -70 14")
        path("#e48722", "M-70 11C-86 10 -86 -1 -73 -6Q0 -21 73 -6C86 -1 85 10 71 11Q5 5 -70 11")
        path("#ffd158", "M-72 8Q-88 -1 -73 -6Q0 -21 73 -6Q79 -4 80 1Q30 -4 -72 8")
        path("#fff494", "M-72 0Q-30 -13 36 -8Q-17 -8 -72 0")
        for x in range(-56, 68, 24):
            h = int(x * x / 700)
            line("#bf661c", 2.8, f"M{x} {h - 11}l-4 16")
        end()
    path("#773414", "M-92 61H92L89 78H-88Z")
    path("#ffb530", "M-92 61H92L89 71H-88Z")
    line("#ffe38c", 3, "M-85 64H80")
    path("#833718", "M-24 61V35C-24 2 24 3 24 35V61Z")
    path("#291f17", "M-19 61V36C-19 8 19 8 19 36V61Z")
    path(cream, "M-27 30Q-12 0 21 15Q-9 -4 -27 30")
    end()

    start("sun")
    for i in range(28):
        rotate(i * 360 / 28)
        path("#d99538", "M-2 -82L0 -104L2 -82")
        end()
    dot("#eeb53c", 0, 0, 81)
    dot("#ffda70", 0, -4, 76)
    end()

    start("front")
    use("sun", 255, 130, 0.96)
    for x, y, a, s in [
        (63, 68, 0, 0.65),
        (347, 171, 0, 0.75),
        (37, 141, 0, 0.5),
        (390, 70, 0, 0.68),
        (306, 26, 0, 0.41),
        (189, 27, 0, 0.38),
        (75, 196, 0, 0.42),
    ]:
        use("star", x, y, s, a)
    for x, y, a, s, side in [
        (153, 221, -40, 0.47, 1),
        (250, 225, 55, 0.46, -1),
        (226, 223, -15, 0.51, 1),
        (313, 224, 28, 0.39, 1),
        (110, 222, -60, 0.34, -1),
        (102, 210, -19, 0.41, 1),
    ]:
        use("leaf", x, y, s, a, side)
    for x, y, a, s in [
        (161, 216, -61, 0.42),
        (182, 231, 1, 0.54),
        (263, 231, 52, 0.43),
        (236, 222, 25, 0.42),
        (125, 226, -39, 0.34),
    ]:
        use("fern", x, y, s, a)
    line(teal, 5, "M160 235Q167 81 129 91 M203 224C214 -10 302 4 339 116 M309 232Q294 160 251 170")
    line(lime, 2, "M161 233Q170 84 129 91 M205 225C217 -4 301 4 338 114")
    use("bud", 332, 106, 0.41, -19)
    use("poppy", 136, 106, 0.34, -23)
    use("cornflower", 218, 168, 0.52, 16)
    use("daisy", 309, 189, 0.55, 18)
    use("marigold", 80, 178, 0.42, -12)
    use("bee", 307, 69, 0.59, 29)
    for x, y, a, s, m in [
        (112, 223, 46, 0.32, 1),
        (258, 226, 75, 0.28, -1),
        (257, 227, -28, 0.35, 1),
        (331, 229, 74, 0.28, -1),
        (193, 225, -56, 0.34, 1),
    ]:
        use("sprig", x, y, s, a, m)
    end()

    # Rising leaves in the corners of the background. On the board use calmer ink.
    start("edge")
    for i in range(24):
        x = rnd.randint(40, 260)
        y = rnd.randint(2, 190)
        a = rnd.uniform(-84, -10)
        use("sprig", x, y, rnd.uniform(0.54, 1.5), a + 48, rnd.choice((-1, 1)))
    end()

    start("corner")
    path(
        "currentColor",
        "M0 0Q31 -2 24 25Q-2 32 0 0Z M12 34Q32 30 19 55Q5 51 12 34ZM34 12Q30 32 55 19Q51 5 34 12Z",
    )
    dot(forest, 14, 14, 4)
    end()

    start("field")
    for i in range(94):
        x, y = rnd.randint(28, 772), rnd.randint(28, 772)
        emit(f'<g color="{rnd.choice(("#1e5640", "#286044", "#174937", "#356947"))}">')
        use("sprig", x, y, rnd.uniform(0.25, 0.68), rnd.uniform(-180, 180), rnd.choice((-1, 1)))
        end()
    for i in range(136):
        dot(
            rnd.choice(("#d8ac41", "#699152", "#8aa658")),
            rnd.randint(35, 765),
            rnd.randint(35, 765),
            rnd.choice((1, 1.4, 1.7, 2.1)),
        )
    end()
    return "\n".join(svg)
