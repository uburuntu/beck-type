"""Editable vector art. Every coordinate is local to a sprite or the seascape."""

from math import atan, degrees, cos, sin, radians
from random import Random

rng = Random(18)
ink = "#24185d"
ocean = "#0e537c"
bone = "#fffef2"
light = "#fffef8"
teal = "#09bfb5"
defs = []
scene = []


def add(*values):
    scene.extend(values)


def g(attrs, *values):
    return "<g " + attrs + ">" + "".join(values) + "</g>"


def place(x, y, s=1, r=0):
    return f'transform="translate({x} {y}) rotate({r}) scale({s})"'


def fill(c):
    return f"url(#{c[1:]})" if c.startswith("@") else c


def line(c, w):
    return f' stroke="{fill(c)}" stroke-width="{w}"' if w else ""


def p(d, c="none", w=0, stroke=ink, more=""):
    return f'<path d="{d}" fill="{fill(c)}"{line(stroke, w)} {more}/>'


def ell(x, y, rx, ry, c, w=0, stroke=ink, r=0):
    t = f' transform="rotate({r} {x} {y})"' if r else ""
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill(c)}"{line(stroke, w)}{t}/>'


def dot(x, y, r, c, w=0, stroke=ink):
    return ell(x, y, r, r, c, w, stroke)


def use(name, attrs=""):
    return f'<use xlink:href="#{name}" {attrs}/>'


def clip(name, d):
    defs.append(f'<clipPath id="{name}"><path d="{d}"/></clipPath>')


def grad(name, colors, attrs='x2="0" y2="1"', radial=False):
    tag = "radialGradient" if radial else "linearGradient"
    stops = ""
    for row in colors:
        x, c, o = (*row, 1) if len(row) == 2 else row
        stops += f'<stop offset="{x}%" stop-color="{c}" stop-opacity="{o}"/>'
    defs.append(f'<{tag} id="{name}" {attrs}>{stops}</{tag}>')


grad("gold", [(0, "#ffef65"), (42, "#ffc929"), (100, "#ff7b10")])
grad("fruit", [(0, "#ff9f67"), (42, "#ff6169"), (78, "#fe3976"), (100, "#d93886")])
grad("foam", [(0, "#fff"), (57, "#e2fffe"), (100, "#9bdced")])
grad("whale", [(0, "#e8adff"), (43, "#b386ff"), (74, "#8067eb"), (100, "#6048da")])
grad("fluke", [(0, "#dea7ff"), (48, "#ad7af9"), (100, "#7954ea")])
grad("sherbet", [(0, "#ffa36d"), (52, "#ff6a68"), (100, "#e94b97")])
grad("mint", [(0, "#57ffd0"), (100, "#0298a9")])
grad("kelp", [(0, "#24cfb9"), (100, "#134288")])
grad(
    "pearl",
    [(0, "#fff"), (30, "#99ffd5"), (56, "#ddabfc"), (88, "#fcfcaf"), (100, "#fff")],
    'x1="0" x2=".6" y1="0" y2="1"',
)
grad(
    "bubble",
    [(0, "#b2f5ff", 0.03), (68, "#7efefa", 0.16), (96, "#e0c4fa", 0.47), (100, "#8ae9ff", 0.45)],
    'cx=".5" cy=".5" r=".5"',
    True,
)
defs.append(
    g(
        'id="orb"',
        dot(0, 0, 50, "@bubble", 3, "@pearl"),
        p("M-37 -14 Q-26 -39 -8 -38", "none", 8, "white"),
        dot(5, -39, 3.9, bone),
        p("M38 10 Q29 34 9 35", "none", 4, "#ffbee2"),
        ell(22, 32, 5, 2, "white", r=-28),
    )
)


def bubble(x, y, r):
    return use("orb", place(x, y, r / 50))


def flash(x, y, size, color=bone, r=0):
    return f'<text class="word" x="0" y="{size * 0.35:.1f}" font-size="{size}" fill="{color}" text-anchor="middle" {place(x, y, 1, r)}>✦</text>'


def sparkle(x, y, s, c=bone, r=0):
    return g(place(x, y, s, r), p("M0 -30 Q4 -3 24 0 Q4 4 0 31 Q-4 4 -24 0 Q-4 -3 0 -30Z", c))


def shine(d, w, c="#fff"):
    return p(d, "none", w, c)


def sprig(x, y, rot, sc, col):
    return g(
        place(x, y, sc, rot),
        p(
            "M0 12 C-48 -36 1 -94 -36 -165 C-53 -201 -21 -238 -31 -271 C65 -232 -5 -175 35 -113 Q64 -64 0 12Z",
            col,
        ),
        shine("M0 0 C11 -83 -13 -111 -10 -183", 6, "#193d76"),
    )


def coral(x, y, s, rot, shade, glow):
    branch = "M0 0 C-2 -74 22 -122 -1 -195 Q-18 -242 4 -296 M-1 -123 Q-84 -130 -91 -209 M3 -75 Q69 -72 78 -159 Q87 -210 122 -224 M82 -168 Q56 -188 56 -223 M-75 -160 Q-131 -162 -143 -119 M-2 -202 Q-53 -219 -54 -270"
    return g(
        place(x, y, s, rot),
        shine(branch, 55, ink),
        shine(branch, 40, shade),
        shine(
            "M-27 -224 Q-43 -236 -46 -257 M0 -247 Q1 -274 8 -287 M95 -186 Q104 -209 119 -212 M-83 -198 L-81 -190",
            8,
            glow,
        ),
    )


# A narwhal with a vanilla spiral tusk

body = "M273 677 C286 513 435 410 605 443 C775 463 825 618 919 623 C923 586 888 546 907 473 C920 425 956 407 982 445 Q1020 491 1023 544 C1066 499 1141 490 1178 517 C1216 545 1161 617 1125 641 Q1060 683 1011 675 C1004 748 980 792 923 845 C750 999 481 1015 325 868 Q253 797 273 677Z"
arm = "M757 764 C848 734 908 797 904 886 C901 952 815 939 750 847 Q727 815 725 786"
backarm = "M375 826 C304 799 242 839 218 894 C188 964 315 958 391 878Z"
tusk = "M351 574 Q335 554 236 373 Q217 334 259 353 L447 491 Q454 514 417 551 Q391 576 351 574Z"
clip("tusk", tusk)
clip("body", body)
# Sticker border and dark offset
animal = [body, arm, backarm, tusk]
startAnimal = len(scene)
for col, dx, dy, th in [("#21468f", 0, 18, 44), (bone, 0, 0, 42)]:
    add(g(f'transform="translate({dx} {dy})"', *(p(a, col, th, col) for a in animal)))
add(p(backarm, "#9665ed", 13), shine("M239 899 Q255 874 283 869", 12, "#dbb7ff"))
add(p(body, "@whale"))
add(
    g(
        'clip-path="url(#body)"',
        p("M991 646 Q1163 609 1207 532 L1215 718 H998 Q989 690 991 646Z", "#7351de"),
        shine("M939 505 Q933 478 948 461", 14, "#ffe3ff"),
        shine("M1063 558 Q1102 532 1143 539", 14, "#ffe3ff"),
        dot(1046, 569, 6, "#fff8ff"),
    )
)
add(shine("M963 606 Q966 583 953 561 M1021 612 Q1034 594 1050 590", 9, "#9e6cf5"))
# A patchwork lavender coat and milk-white belly
belly = "M200 790 C369 640 558 842 749 815 Q929 791 1024 692 L1010 1048 L244 1066Z"
add(
    g(
        'clip-path="url(#body)"',
        p(
            "M159 531 Q278 347 610 405 Q819 438 862 591 Q773 510 655 493 Q364 455 255 747Z",
            "#e8b5ff",
        ),
        p("M290 775 Q350 867 529 863 Q862 851 1019 642 L1044 1039 H294Z", "#7459dc"),
        p(belly, "@foam"),
        p("M227 668 Q339 927 615 915 Q894 889 1008 724 Q928 1039 358 1050L186 888Z", "#9ddbf0"),
        p("M308 758 C409 705 493 782 597 802 Q468 783 400 768 Q350 761 308 781Z", "white"),
        *[
            ell(x, y, rx, ry, c, r=rot)
            for x, y, rx, ry, rot, c in [
                (776, 633, 35, 25, 42, "#8966e7"),
                (733, 591, 17, 18, 0, "#8e6eed"),
                (794, 698, 16, 12, 37, "#8461e1"),
                (864, 686, 24, 15, 2, "#8c69e9"),
                (900, 655, 10, 8, -9, "#8461e1"),
                (749, 673, 13, 9, 31, "#835de6"),
                (839, 726, 8, 7, 0, "#7959de"),
                (682, 549, 12, 10, 20, "#c992ff"),
            ]
        ],
        sparkle(831, 611, 0.72, "#ffe4ff"),
        sparkle(745, 640, 0.59, "#ffe4ff"),
        sparkle(862, 725, 0.48, "#ffe4ff"),
    )
)
add(p(body, "none", 14), shine("M919 623 Q937 623 955 616", 12, ink))
add(
    p(arm, "@fluke", 13),
    shine("M772 785 Q848 758 876 846", 14, "#dda9ff"),
    shine("M848 904 Q875 915 883 890", 9, "#6d4fd4"),
)
# Tusk in a golden ribbon
add(p(tusk, "@gold", 12))
add(
    g(
        'clip-path="url(#tusk)"',
        p(
            "M211 332 Q278 382 307 313 L329 353 Q296 403 229 412Z M232 445 Q323 419 337 378 L362 412 Q339 452 260 472Z M270 499 Q377 465 378 415 L404 433 Q393 498 301 527Z M317 560 Q406 501 410 452 L447 470 Q439 540 352 591Z",
            "#ff9144",
        ),
        shine("M263 384 L381 527", 10, "#fff5ac"),
    )
)
add(p(tusk, "none", 12))


# Face
def eye(x, y, s):
    return g(
        place(x, y, s, -8),
        ell(0, 0, 32, 43, ink),
        ell(3, 15, 23, 19, "#5b3995"),
        dot(-7, -15, 12, bone),
        dot(11, 7, 6, bone),
    )


def cheek(x, y, s):
    return g(
        place(x, y, s, 5),
        ell(0, 0, 49, 29, "#ff82ae"),
        shine("M-25 -4 L-29 5 M-8 -6 L-13 5 M9 -6 L4 4", 6, "#ffcbce"),
    )


add(
    cheek(340, 751, 0.73),
    cheek(634, 751, 1.1),
    g('class="blink"', eye(359, 672, 0.89), eye(595, 669, 1.1)),
    shine("M333 611 Q349 593 372 600 M558 589 Q584 572 607 589", 10, ink),
)
mouth = "M405 726 Q456 752 515 724 Q523 720 519 736 C507 837 411 818 399 734 Q398 724 405 726Z"
clip("smile", mouth)
add(
    p(mouth, ink),
    g(
        'clip-path="url(#smile)"',
        ell(470, 803, 54, 37, "#ff607d", r=-6),
        shine("M454 778 Q469 771 485 780", 7, "#ffb9af"),
    ),
    p(mouth, "none", 9),
)
add(
    shine("M320 581 Q313 594 311 612", 9, "#f9caff"),
    sparkle(686, 700, 0.71, "#fff6d6"),
    dot(699, 670, 5, bone),
    dot(333, 627, 4, "#fcdbff"),
)


# Cloud of froth
def froth(x, y, z):
    foams = [
        (0, -3, 41),
        (49, -24, 55),
        (104, -55, 37),
        (151, -47, 49),
        (199, -47, 37),
        (238, -17, 47),
        (283, 10, 37),
        (180, 10, 55),
        (110, -4, 46),
    ]
    c = []
    for col, size in [(bone, 19), (ink, 10), ("@foam", 0)]:
        c += [dot(qx, qy, rr + size / 2, col) for qx, qy, rr in foams]
        if col == bone:
            c += [dot(qx, qy, rr + 16, col) for qx, qy, rr in foams]
    return g(
        place(x, y, z, 5),
        *c,
        shine(
            "M-24 -4 Q-23 -19 -10 -23 M23 -36 Q35 -60 56 -61 M268 -4 Q282 -16 293 -6", 10, "white"
        ),
        ell(202, -9, 10, 13, "white", r=16),
        dot(228, -5, 4, "white"),
    )


# Yellow rubber duck, tiny crest
duck = "M508 427 Q459 392 490 339 C521 291 608 302 610 373 Q614 417 650 399 Q676 384 687 410 Q710 470 604 481 Q530 491 508 427Z"
add(
    p(duck, bone, 44, bone),
    p(duck, "@gold", 12),
    shine("M508 352 Q516 332 540 331", 11, "#fff6b0"),
    dot(520, 380, 12, ink),
    dot(517, 376, 4, "white"),
    ell(549, 399, 15, 9, "#ff9664"),
)
add(
    p("M484 373 Q463 379 444 370 Q419 358 427 383 Q437 418 493 401 Q503 394 484 373Z", "#ff7b40", 8)
)
add(p("M570 423 Q596 408 618 420 Q639 432 660 417 Q655 454 595 452Z", "#ffab1a", 7))
add(
    froth(446, 486, 0.92),
    dot(730, 466, 22, "@foam", 7, ink),
    dot(682, 561, 17, "@foam", 6, ink),
    dot(426, 446, 9, bone),
)
add(
    bubble(715, 393, 18),
    bubble(770, 468, 14),
    bubble(393, 359, 27),
    sparkle(727, 538, 0.8),
    sparkle(989, 477, 0.7),
    sparkle(308, 726, 0.44),
)
# Live type. Each letter follows the shallow arc of the wash.
advance = {
    "S": 597,
    "P": 610,
    "L": 511,
    "A": 693,
    "H": 679,
    "!": 324,
    "П": 665,
    "Л": 665,
    "Ю": 911,
    "Х": 637,
}


def word(name, letters, y, size, bow, angles, shifts, tilt, fillname):
    starts = []
    ys = []
    rotations = []
    full = sum(advance[ch] for ch in letters) * size / 1000
    left = 640 - full / 2
    for ch, a, b in zip(letters, angles, shifts):
        w = advance[ch] * size / 1000
        rel = (left + w / 2 - 640) / (full / 2)
        wy = y + rel * rel * bow + b
        twist = degrees(atan(rel * 4 * bow / full)) + a
        # rotate each character about its centre, anchored at the baseline
        t = radians(twist)
        starts.append(f"{left + w / 2 - w / 2 * cos(t) - size * 0.35 * sin(t):.2f}")
        ys.append(f"{wy - size * 0.35 + size * 0.35 * cos(t) - w / 2 * sin(t):.2f}")
        rotations.append(f"{twist:.2f}")
        left += w
    defs.append(
        f'<text class="word" id="{name}" x="{" ".join(starts)}" y="{" ".join(ys)}" rotate="{" ".join(rotations)}" font-size="{size}">{letters}</text>'
    )

    def layer(offset, col, sw):
        return use(name, f'transform="translate(0 {offset})" fill="{fill(col)}"{line(col, sw)}')

    return g(
        f'transform="rotate({tilt} 640 {y})"',
        g('opacity=".32"', layer(26, "#0e3e82", 63)),
        layer(14, ink, 60),
        layer(0, ink, 55),
        layer(1, bone, 37),
        layer(-1, bone, 33),
        layer(0, bone, 28),
        layer(2, bone, 22),
        layer(0, fillname, 0),
    )


def sprite(name, *values):
    defs.append(g(f'id="{name}"', *values))


sprite("whaleArt", *scene)
sprite(
    "logoEn",
    word(
        "latin",
        "SPLASH!",
        239,
        254,
        48,
        [-3, 0, -3, 0, 2, -4, 0],
        [0, 0, 0, -6, 0, 0, 0],
        -2,
        "@fruit",
    ),
)
sprite(
    "logoRu",
    g(
        'transform="translate(640 137) scale(1.26 1.06) translate(-640 -137)"',
        word("cyrillic", "ПЛЮХ!", 233, 246, 36, [0, -3, 0, -3, 1], [0, -2, 1, 1, 0], -2, "@gold"),
    ),
)
grad("eyeCandy", [(0, "#a8fffb"), (50, "#2ec9fa"), (100, "#756bfa")])
grad(
    "lens",
    [(0, "#fffffe", 0.12), (58, "#6ceaea", 0.28), (86, "#6ceafa", 0.84), (100, "#cfa5ff", 0.96)],
    'cx=".5" cy=".44" r=".54"',
    True,
)
grad("rim", [(0, "white"), (42, "#a6f9ff"), (78, "#c3faff"), (100, "#ffc9ff")])
grad("jelly", [(0, "#ffe0aa"), (45, "#ff8678"), (100, "#ff4887")])
grad("shade", [(0, "#2065ac"), (100, "#392985")])
grad("beam", [(0, "#a8fff5", 0.39), (100, "#4ffff0", 0)])
grad("sunlight", [(0, "#bcfff7", 0.24), (100, "#eefff6", 0)])
grad(
    "goldLight",
    [(0, "#fffdd9", 1), (45, "#fef370", 0.85), (100, "#ffef8d", 0)],
    'cx=".5" cy=".5" r=".5"',
    True,
)
grad(
    "seaGlow",
    [(0, "#adffed", 0.9), (56, "#62fdf5", 0.41), (100, "#17e5e6", 0)],
    'cx=".5" cy=".36" r=".56"',
    True,
)
grad(
    "wall",
    [(0, "#b6f8ff", 0.15), (8, "#ceffef"), (85, "#c0fefa"), (100, "#b0fcff", 0.1)],
    'gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="620"',
)
grad(
    "wallBack",
    [(0, "#008ec0", 0), (9, "#0383bb", 0.65), (85, "#076cb1", 0.62), (100, "#074fa1", 0)],
    'gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="620"',
)
grad("water", [(0, "#18d1da"), (30, "#02bccf"), (62, "#0b77bd"), (88, "#1e438b"), (100, "#201d67")])

# The free-swimming ducks use the same drawing as the little one in the foam.
sprite(
    "duckArt",
    g(
        'transform="scale(.252) translate(-558 -395)"',
        p(duck, "@gold", 15),
        shine("M508 352 Q516 332 540 331", 12, "#fff6b0"),
        ell(524, 378, 15, 17, ink),
        dot(520, 372, 6, "white"),
        ell(556, 398, 16, 9, "#ff9461"),
        p(
            "M484 373 Q463 379 444 370 Q419 358 427 383 Q437 418 493 401 Q503 394 484 373Z",
            "#ff7946",
            10,
        ),
        p("M570 423 Q596 408 618 420 Q639 432 660 417 Q655 454 595 452Z", "#ffb324", 8),
        shine("M460 384 Q446 384 443 381", 5, "#ffd999"),
    ),
)
sprite(
    "bow",
    g(
        place(-1, -20, 1, 16),
        p("M-2 -2 Q-16 -15 -15 -1 Q-17 13 -2 2 L2 2 Q18 13 15 -1 Q16 -14 2 -2Z", "@fruit", 2.8),
        dot(0, 0, 5, "#ff9ab5", 2.5),
        shine("M-10 -3L-9 -3", 2.8),
    ),
)
sprite(
    "sailor",
    g(
        place(-3, -21, 0.95, 10),
        p("M-13 0 Q-27 -16 -11 -16 Q6 -16 19 -24 Q26 -14 13 0Z", "@foam", 3),
        p("M-13 -6 Q0 -3 13 -6 L13 1 Q0 4 -13 1Z", "#53bdf2", 2.2),
        sparkle(2, -11, 0.17, "#1277bf"),
    ),
)
sprite(
    "goggles",
    g(
        place(-9, -6, 0.9),
        p("M8 0L21 -5", "none", 5),
        dot(0, 0, 12, "@eyeCandy", 3.1),
        dot(0, 1, 5.4, ink),
        shine("M-6 -3Q-6 -6 -2 -7", 3.4),
        dot(1, -1, 2.4, "white"),
    ),
)
sprite(
    "soapGlass",
    dot(0, 3, 49, "#195192", 5, "#155290"),
    dot(0, 0, 49, "#2696cd", 5.5, ink),
    dot(0, 0, 47, "@lens", 4, "@rim"),
    shine("M-34 -22 Q-24 -37 -9 -39", 7),
    dot(4, -40, 3.6, "white"),
    shine("M-38 -13 L-39 -10", 4.5, "#f7ffe0"),
    shine("M25 32Q15 40 -3 40", 4, "#ffceec"),
    ell(35, 20, 3.2, 6, "#fffff8", r=29),
    sparkle(-30, 24, 0.17),
)
sprite(
    "halo",
    dot(0, 0, 82, "@goldLight"),
    dot(0, 0, 55, "none", 5, "#fff880"),
    flash(42, -39, 29, "#fff477", 14),
    sparkle(-51, 26, 0.37),
    sparkle(-48, -33, 0.32),
)

# Living pinball bumpers. The springy ring marks the actual collision surface.
star = "M-9 -30 C-3 -50 4 -50 11 -31 Q14 -21 18 -18 C23 -15 47 -21 45 -9 C43 -2 29 5 26 10 C23 17 36 32 27 37 Q20 41 8 30 Q0 24 -6 30 C-27 46 -32 38 -27 21 Q-22 9 -31 4 C-51 -7 -49 -17 -29 -17 Q-13 -15 -9 -30Z"
sprite(
    "starfish",
    dot(0, 4, 49, ink),
    dot(0, 0, 48, "@shade", 4, ink),
    dot(0, 0, 44, "none", 4, "#fffea2"),
    p(star, "@jelly", 3.6),
    shine("M-6 -28 Q-3 -38 0 -38", 4, "#fffdcc"),
    dot(-33, -9, 2.8, "#ffeca8"),
    dot(31, -10, 3.5, "#ffef99"),
    dot(27, -5, 2, "#fffac2"),
    dot(22, 26, 3, "#ffbea8"),
    dot(-23, 25, 2, "#ffc5ac"),
    ell(-13, 0, 4.4, 5.9, ink),
    ell(13, 0, 4.4, 5.9, ink),
    dot(-14, -2, 1.6, bone),
    dot(12, -2, 1.6, bone),
    ell(-19, 9, 5.6, 3, "#fd5971"),
    ell(19, 9, 5.6, 3, "#fd5971"),
    shine("M-5 7 Q0 15 5 7", 3, ink),
)
# Portal pair. The candy-striped rim is kept separate from the spiral inside.
grad("conch", [(0, "#b82ff8"), (48, "#8e53f2"), (100, "#5b54d4")])
sprite(
    "warpInside",
    shine(
        "M-32 -7 Q-27 -32 0 -32 A32 32 0 1 1 -29 14 C-45 -22 6 -36 13 -6 C17 16 -11 19 -7 0",
        7,
        "#cfccff",
    ),
    sparkle(20, -13, 0.28, "white"),
    sparkle(-14, 14, 0.2, "white"),
)
sprite(
    "warp",
    dot(0, 4, 48, ink),
    dot(0, 0, 46, "@conch", 5, ink),
    dot(0, 0, 42, "none", 6, "#fff7fe"),
    '<circle r="42" fill="none" stroke="#ed85fb" stroke-width="6.5" stroke-linecap="butt" stroke-dasharray="13.2 13.2"/>',
    use("warpInside"),
    flash(34, -29, 29, "#f8ffcb", 14),
    dot(-32, -32, 3.5, "white"),
)
sprite(
    "shooter",
    dot(0, 0, 35, "@goldLight"),
    dot(0, 0, 18.5, "@gold", 3.4, ink),
    dot(0, 0, 15, "none", 2, "#fffda7"),
    flash(0, 0, 32, "#fffff5"),
)
sprite(
    "starMedal",
    g(
        'transform="scale(1.1)"',
        '<text class="word" y="31.5" font-size="90" text-anchor="middle" fill="'
        + ink
        + '" stroke="'
        + ink
        + '" stroke-width="13">✦</text>',
        '<text class="word" y="28" font-size="90" text-anchor="middle" fill="url(#gold)" stroke="#fffac2" paint-order="stroke" stroke-width="5">✦</text>',
    ),
)

# Layered environment. The side reefs scale uniformly even on ultrawide displays.
scene = []
for i, c in enumerate(["#76fafa", "#9bfbe9", "#bfffea"]):
    add(
        g(
            place(0, 65 - i * 39) + ' opacity=".42"',
            p("M-5 30 Q113 -22 227 4 T474 2 T710 -9 T982 -8 Q1133 31 1289 -2 V-100 H-5Z", c),
        )
    )
add(
    p(
        "M60 0L165 0L12 644L-126 751Z M281 0L543 0L258 859L-72 785Z M612 0L684 0L563 890L428 825Z M707 0L924 0L1130 860L759 966Z M970 0L1044 0L1476 741L1258 679Z M1154 0H1280V339Z",
        "@sunlight",
    )
)
for _ in range(124):
    x, y = rng.randrange(1280), rng.randrange(35, 1410)
    add(
        g(
            f'opacity="{rng.choice([0.26, 0.38, 0.52, 0.7])}"',
            dot(x, y, rng.choice([1.5, 2.5, 3, 4]), "#c0fff1"),
        )
    )
for rev in [False, True]:
    leaves = []
    for i in range(17):
        leaves.append(
            sprig(
                rng.randrange(-42, 700),
                rng.randrange(1185, 1400),
                rng.randrange(-38, 35),
                round(rng.uniform(0.9, 2.5), 2),
                "#105797",
            )
        )
    for i in range(5):
        leaves.append(
            sprig(
                rng.randrange(10, 148),
                rng.randrange(850, 1080),
                rng.randrange(-20, 15),
                round(rng.uniform(1.4, 2.3), 2),
                "#1296ae",
            )
        )
    add(g(('transform="translate(1280) scale(-1 1)"' if rev else "") + ' opacity=".38"', *leaves))
add(
    p("M0 1105 Q141 1080 361 1205 T892 1190 Q1106 1083 1280 1100 V1440 H0Z", "#19347c"),
    p("M0 1267 Q153 1202 384 1280 T886 1297 Q1186 1202 1280 1248 V1440 H0Z", "#10609c"),
    p("M0 1313 Q220 1245 437 1327 T878 1338 Q1086 1246 1280 1304 V1440 H0Z", "#16296b"),
)
sprite("ocean", *scene)
for side in ("Left", "Right"):
    scene = []
    for x, y, r, s, c in [
        (50, 1060, 15, 1.35, "@kelp"),
        (22, 1020, -10, 1.13, "@mint"),
        (68, 1142, 27, 1.2, "@kelp"),
        (70, 1130, -3, 1.46, "@mint"),
        (118, 1260, 44, 1.72, "@kelp"),
        (193, 1316, 19, 1.32, "@mint"),
        (319, 1406, 17, 1.62, "@kelp"),
    ]:
        add(sprig(x, y, r, s, c))
    add(p("M-20 1170 Q127 1093 237 1185 T500 1323 Q592 1315 670 1460H-20Z", "#16296b"))
    if side == "Left":
        add(coral(128, 1284, 1.23, 5, "#ff6773", "#ffbc89"))
    else:
        add(coral(128, 1285, 1.13, 16, "#ff8155", "#ffe195"))
    add(
        sprig(-2, 1451, 28, 1.2, "@kelp"),
        sprig(58, 1440, 63, 1.22, "@mint"),
        sprig(178, 1490, 69, 1, "@kelp"),
        sprig(279, 1518, 48, 1.1, "@kelp"),
    )
    for x, y, r in [
        (224, 1031, 47),
        (154, 849, 22),
        (291, 860, 33),
        (324, 777, 12),
        (89, 1237, 33),
        (373, 1260, 22),
    ]:
        add(bubble(x, y, r))
    add(flash(288, 1114, 60, "#ffff9e", 8), sparkle(38, 840, 0.95), sparkle(405, 1341, 0.72))
    sprite("reef" + side, *scene)


# A school of small fish in the middle distance.
def fish(x, y, s, r):
    return g(
        place(x, y, s, r),
        p("M-28 0Q-2 -27 30 -3 Q39 -13 44 -11Q40 0 44 11Q39 13 30 3Q-2 27 -28 0Z", "#b2fef1"),
    )


sprite(
    "shoal", fish(0, 0, 1, 6), fish(65, -29, 0.7, 9), fish(66, 32, 0.85, 4), fish(116, 12, 0.49, -3)
)

scene = []
for x, y, r in [
    (66, 255, 37),
    (142, 143, 18),
    (259, 42, 12),
    (1061, 145, 13),
    (1215, 300, 52),
    (1094, 418, 29),
    (171, 471, 60),
    (110, 550, 19),
    (103, 617, 13),
    (1183, 706, 47),
    (74, 984, 49),
    (986, 848, 25),
    (1132, 1008, 49),
    (827, 395, 42),
    (858, 320, 19),
    (127, 1285, 25),
    (635, 1372, 47),
    (523, 1404, 18),
    (352, 914, 48),
    (339, 982, 13),
]:
    add(
        g(
            f'class="wander" style="animation-delay:-{x % 13}s;animation-duration:{9 + x % 6}s"',
            bubble(x, y, r),
        )
    )
for x, y, sz, r in [
    (106, 351, 82, 7),
    (1120, 352, 63, -11),
    (204, 710, 66, 6),
    (99, 805, 72, 14),
    (943, 380, 45, 6),
    (1052, 745, 60, 14),
    (398, 418, 42, -6),
    (921, 950, 105, 3),
    (304, 841, 74, -13),
]:
    add(g(f'class="twinkle" style="animation-delay:-{x % 13}s"', flash(x, y, sz, "#ffff97", r)))
for x, y, sz in [
    (245, 399, 0.56),
    (41, 495, 0.5),
    (143, 624, 0.94),
    (312, 560, 0.52),
    (1009, 411, 0.58),
    (1089, 299, 0.47),
    (1179, 562, 0.97),
    (40, 733, 0.53),
    (1061, 924, 0.99),
    (964, 892, 0.72),
]:
    add(sparkle(x, y, sz))
sprite("fizz", *scene)
scene = []
for x, y, r in [
    (73, 189, 48),
    (278, 76, 17),
    (399, 59, 8),
    (927, 53, 19),
    (1169, 177, 39),
    (1230, 341, 19),
    (147, 383, 39),
    (75, 444, 16),
    (198, 510, 14),
    (1211, 490, 54),
    (1034, 555, 20),
    (1084, 675, 34),
    (214, 734, 25),
    (364, 980, 11),
    (899, 960, 13),
]:
    add(
        g(
            f'class="wander" style="animation-delay:-{x % 13}s;animation-duration:{9 + x % 6}s"',
            bubble(x, y, r),
        )
    )
for x, y, s in [(204, 168, 63), (52, 274, 55), (1095, 360, 57), (1191, 614, 52), (101, 632, 48)]:
    add(
        g(
            f'class="twinkle" style="animation-delay:-{x % 13}s"',
            flash(x, y, s, "#ffff94", y % 24 - 12),
        )
    )
sprite("farBubbles", *scene)
scene = []
for x in [0, 640]:
    add(p(f"M{x} -3v627", "none", 18, "@wallBack"), p(f"M{x} -3v627", "none", 7, "@wall"))
    for y in (47, 219, 425, 568):
        add(dot(x, y, 6.2, "#62eaf7", 2, "#e3ffff"))
sprite("rails", *scene)

art = (
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" aria-hidden="true" width="0" height="0" id="art"><defs>\n'
    + "\n".join(defs)
    + "</defs></svg>"
)
