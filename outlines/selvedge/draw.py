"""Original Selvedge master. Draw both weights in the same coordinates."""

import sys
from html import escape
from pathlib import Path

style, directory = sys.argv[1:]
assert style in ("Regular", "Bold")
directory = Path(directory)
b = int(style == "Bold")
s = 96 + 53 * b
w = 111 + 53 * b
t = 36 + 25 * b
f = 20 + 8 * b
groups = {}


def add(key, width, d):
    groups[key] = (width, d)


def foot(x, stem=s, y=700, r=52):
    # Trace down on the right and flare into a short wedge.
    a = x + stem
    return f"L{a} {y - r - f}Q{a} {y - f - 13} {a + r} {y - f}V{y}H{x - r}V{y - f}Q{x} {y - f - 13} {x} {y - r - f}"


def head(x, stem=w, y=0, r=56):
    a = x + stem
    return f"L{x} {y + r + f}Q{x} {y + f + 13} {x - r} {y + f}V{y}H{a + r}V{y + f}Q{a} {y + f + 13} {a} {y + r + f}"


def stem(x, stem=w, top=0):
    return f"M{x} 300" + head(x, stem, top) + foot(x, stem, r=56) + "Z"


def oval(width, top, stem):
    a = 40
    m = width // 2
    y = (700 + top) // 2
    off = 16
    return f"""M{m + off} {top - 14} Q{width - a} {top - 14} {width - a} {y - 13}
    Q{width - a} 714 {m - off} 714Q{a} 714 {a} {y + 13} Q{a} {top - 14} {m + off} {top - 14}Z
    M{m - 14} {top + t - 14}Q{a + stem} {top + t - 14} {a + stem} {y - 24}
    Q{a + stem} {714 - t} {m + 14} {714 - t} Q{width - a - stem} {714 - t} {width - a - stem} {y + 24}
    Q{width - a - stem} {top + t - 14} {m - 14} {top + t - 14}Z"""


left = 92
right = 714 - w
add(
    "HН", 806, stem(left) + stem(right) + f"M{left + 20} 303H690V{303 + t}H{left + 20}Z"
)
add("OО", 764, oval(764, 0, w + 7))
add("oо", 558, oval(558, 226, s + 3))


def upright(x, top):
    return (
        f"M{x} {top + 94}Q{x} {top + 63} {x - 49} {top + 61}V{top + 42}L{x + s - 8} {top - 10}H{x + s}"
        + foot(x)
        + "Z"
    )


add(
    "n",
    618,
    upright(83, 226)
    + f"M{83 + s - 12} 313Q{272} 212 386 212Q535 212 535 383"
    + foot(535 - s)
    + f"V390 Q{535 - s} {226 + t + 17} 343 {226 + t + 17}Q262 {226 + t + 17} {83 + s - 12} {313 + t}Z",
)
add("h", 618, groups["n"][1].replace(upright(83, 226), upright(83, -34)))
add("п", 620, stem(83, s, 226) + stem(537 - s, s, 226) + f"M98 226H506V{226 + t}H98Z")


def bar(x, z, y, h=t):
    return f"M{x} {y}H{z}V{y + h}H{x}Z"


def diamond(x, y, r):
    return f"M{x} {y - r}L{x + r} {y}L{x} {y + r}L{x - r} {y}Z"


def dots(x):
    rad = 47 + b * 11
    return diamond(x - 95, 105, rad) + diamond(x + 95, 105, rad)


add("н", 620, stem(83, s, 226) + stem(537 - s, s, 226) + bar(104, 510, 433))
add("l", 262 + 48 * b, upright(83, -34))
add("i", 262 + 48 * b, upright(83, 226) + diamond(83 + s // 2, 68, 64 + 15 * b))


def arch(x, z):
    return (
        f"M{x + s - 18} 305 Q{x + s + 60} 212 {z - 131} 212 Q{z} 212 {z} 385"
        + foot(z - s)
        + f"V395Q{z - s} {240 + t} {z - s - 58} {240 + t}Q{x + s + 25} {240 + t} {x + s - 18} {305 + t}Z"
    )


add("m", 944, upright(83, 226) + arch(83, 472 + s // 2) + arch(472 - s // 2, 861))


def ring(x, y, width, height, thick):
    m = x + width // 2
    u = y + height // 2
    return f"M{m} {y}Q{x + width} {y} {x + width} {u}Q{x + width} {y + height} {m} {y + height}Q{x} {y + height} {x} {u}Q{x} {y} {m} {y}Z M{m - 8} {y + t} Q{x + thick} {y + t} {x + thick} {u - 9}Q{x + thick} {y + height - t} {m + 8} {y + height - t} Q{x + width - thick} {y + height - t} {x + width - thick} {u + 9}Q{x + width - thick} {y + t} {m - 8} {y + t}Z"


# One cut through the lower right bowl. Upward tick at the open edge.
def small_c(end=462):
    return f"M{end} 302L{end - 57} 358L{end - 76} 349 Q{end - 97} {212 + t} 272 {212 + t} Q{45 + s} {212 + t} {45 + s} 441 Q{45 + s} {690 - t} 304 {690 - t} Q405 {690 - t} 468 579 L490 601Q416 714 271 714 Q38 714 38 468Q38 212 287 212 Q405 212 {end} 302Z"


add("cс", 524, small_c())

# Sloping crossbar cut through one flat-topped shoulder.
e = f"M{492} 424L{38 + s} 461Q{49 + s} {690 - t} 306 {690 - t} Q401 {690 - t} 466 575 L489 597Q417 714 271 714Q38 714 38 468Q38 212 277 212Q492 212 492 424Z M{39 + s} {461 - t}L{495 - s} {425 - t}Q{491 - s} {212 + t} 267 {212 + t} Q{47 + s} {212 + t} {39 + s} {461 - t}Z"
add("eе", 524, e)
add("ё", 524, e + dots(267))


# The upper loop is shared by the descender and ascender. The left
# connection cuts back into the stem, without flattening the outside curve.
def bowl(x, z):
    return f"M{x} 285Q{x + 75} 212 {z - 202} 212 Q{z} 212 {z} 445Q{z} 714 {z - 235} 714Q{x + 65} 714 {x} 659V{659 - t}Q{x + 62} {714 - t} {z - 244} {714 - t}Q{z - s} {714 - t} {z - s} 462Q{z - s} {234 + t} {z - 241} {234 + t}Q{x + 49} {234 + t} {x} {285 + t}Z"


def full_b():
    return f"""M83 60Q83 29 34 27V8L{75 + s} -44H{83 + s}V268
    Q{151 + s} 212 358 212 Q560 212 560 445 Q560 714 325 714
    Q158 714 83 661Z
    M{83 + s} {268 + t} V{673 - t} Q{136 + s} {714 - t} 316 {714 - t}
    Q{560 - s} {714 - t} {560 - s} 462 Q{560 - s} {234 + t} 319 {234 + t}
    Q{134 + s} {234 + t} {83 + s} {268 + t}Z"""


add("b", 600, full_b())


def descender(x=83):
    return (
        f"M{x} 320Q{x} 289 {x - 49} 287V268L{x + s - 8} 216H{x + s}"
        + foot(x, s, 924)
        + "Z"
    )


add("pр", 600, descender() + bowl(83 + s - 18, 560))


# Separate upright on d and q has a different entry angle from b and p.
def transform(path, xx=1, yy=1, dx=0, dy=0):
    from fontTools.pens.reverseContourPen import ReverseContourPen
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.svgLib.path import parse_path

    pen = SVGPathPen(None, ntos=lambda n: str(round(n)))
    out = ReverseContourPen(pen) if xx * yy < 0 else pen
    parse_path(path, TransformPen(out, (xx, 0, 0, yy, dx, dy)))
    return pen.getCommands()


def reflect(path, width):
    return transform(path, xx=-1, dx=width)


# Extend the upright to the ascender on the right.
def full_d():
    x = 517 - s
    return f"""M{x} 60Q{x} 29 {x - 49} 27V8L509 -44H517V608
    Q517 653 566 659V680L{x + 4} 714H{x}V658
    Q{449 - s} 714 242 714Q40 714 40 481Q40 212 275 212
    Q{470 - s} 212 {x} 254Z
    M{x} {254 + t}Q{464 - s} {212 + t} 284 {212 + t} Q{40 + s} {212 + t} {40 + s} 464
    Q{40 + s} {692 - t} 281 {692 - t}Q{466 - s} {692 - t} {x} {658 - t}Z"""


add("d", 600, full_d())
add(
    "q",
    600,
    f"M{517 - s} 279L510 216H517"
    + foot(517 - s, s, 924)
    + "Z"
    + reflect(bowl(83 + s - 18, 560), 600),
)

# Fork the top right into a gradually tapering beak.
r = (
    upright(83, 226)
    + f"M{83 + s - 17} 331Q{83 + s + 34} 212 327 212Q373 212 405 252L{351 - 11 * b} {327 + 8 * b}Q274 263 {83 + s - 17} {331 + t + 4}Z"
)
add("r", 434, r)
add(
    "t",
    374,
    f"M22 {240 + t}V248L{93 + s - 10} 98H{93 + s}V240H342V{240 + t}H{93 + s}V550Q{93 + s} {672 - t} 254 {672 - t}Q293 {672 - t} 337 601L358 620Q300 714 213 714Q93 714 93 566V{240 + t}Z",
)

# A cut drop on the upper aperture. Let the lower bowl feed directly
# into the stem instead of adding a terminal to a finished stroke.
a = f"""M62 303 Q138 212 285 212 Q473 212 473 386V592
Q473 665 534 642 L543 667Q506 714 448 714 Q{480 - s} 714 {476 - s} 649
Q{336 - b * 25} 714 191 714 Q37 714 37 584Q37 446 {473 - s} 407 V376
Q{473 - s} {212 + t} 260 {212 + t} Q179 {212 + t} 151 {364 + b * 11} L128 {369 + b * 11}Z
M{473 - s} {407 + t} Q{37 + s} {482 + t} {37 + s} 568
Q{37 + s} {694 - t} 243 {694 - t} Q{313 - b * 39} {694 - t} {473 - s} {649 - t}Z"""
add("aа", 574, a)
add("u", 618, transform(groups["n"][1], -1, -1, 618, 926))
add(
    "f",
    412,
    f"""M88 226V197Q88 -44 313 -44 Q378 -44 412 -7L367 {63 + b * 12}L350 {63 + b * 12}
Q319 {-44 + t} 266 {-44 + t}Q{88 + s} {-44 + t} {88 + s} 147V226H371V{226 + t}H{88 + s}"""
    + foot(88)
    + f"V{226 + t}H26V226Z",
)
add(
    "j",
    295,
    f"""M{202 - s} 323 Q{202 - s} 284 {162 - s} 284V262L194 216H202V674
Q202 940 36 940L16 {859 - b * 14}L35 {851 - b * 14}Q{202 - s} 885 {202 - s} 696Z"""
    + diamond(202 - s // 2, 68, 64 + 15 * b),
)


def small_s():
    return f"""M397 237L406 353H378Q335 {208 + t} 225 {208 + t}
    Q{88 + 21 * b} {208 + t} {88 + 21 * b} 321 Q{88 + 21 * b} {371 - b * 18} 267 {421 - b * 18}
    Q427 {467 - b * 12} 427 560 Q427 714 206 714 Q120 714 44 676L34 552H65
    Q110 {718 - t} 219 {718 - t} Q{367 - 28 * b} {718 - t} {367 - 28 * b} 607
    Q{367 - 28 * b} {538 + b * 16} 176 {498 + b * 16}
    Q45 {461 + b * 13} 45 362 Q45 212 237 212 Q321 212 397 237Z"""


add("s", 467, small_s())


def desc(x, z, top=226, end=708, stem=s):
    return f"M{x - 42} {top} H{x + stem + 45}V{top + f}Q{x + stem} {top + f + 6} {x + stem + 6} {top + f + 33}L{z + stem // 2} {end}H{z - stem // 2}L{x + 5} {top + f + 47}Q{x - 8} {top + f + 12} {x - 42} {top + f}Z"


def rise(x, z, top=226, end=708, stem=t):
    return f"M{z - 59} {top} H{z + stem + 49}V{top + f}Q{z + stem + 20} {top + f + 5} {z + stem + 1} {top + f + 54}L{x + stem // 2} {end}H{x - stem // 2}L{z - 2} {top + f + 47}Q{z + 9} {top + f + 9} {z - 59} {top + f}Z"


def vee(top, width, base, stem):
    limit = width // 2
    return desc(66, limit, top, base, stem) + rise(
        limit + stem // 2 - t // 2, width - 66 - t, top, base, t
    )


add("v", 574, vee(226, 574, 708, s))
add(
    "w",
    888,
    desc(66, 247)
    + rise(247 + s // 2 - t // 2, 420)
    + desc(399, 601)
    + rise(601 + s // 2 - t // 2, 822 - t),
)


def leg(x, z, top, end, sw):
    return f"M{x} {top}H{x + sw}L{z + sw - 6} {end - f - 52}Q{z + sw + 8} {end - f - 7} {z + sw + 44} {end - f}V{end}H{z - 37}V{end - f}Q{z + 7} {end - f - 10} {z - 10} {end - f - 50}Z"


def cross(top, wide, thick):
    descender = desc(70, wide - 75 - thick // 2, top, 700, thick)
    up = rise(84 + t // 2, wide - 74 - t, top, 700)
    return (
        descender
        + up
        + bar(36, 182 + t, 700 - f, f)
        + bar(wide - 106 - thick, wide - 28, 700 - f, f)
    )


add("xх", 572, cross(226, 572, 103 + 42 * b))
add(
    "yу",
    574,
    desc(66, 287)
    + rise(287 + s // 2 - t // 2, 508 - t)
    + f"M{287 + s // 2 - t} 659L{287 + s // 2} 708 Q232 939 100 939 L45 {872 - b * 21} L58 {850 - b * 16} Q206 876 {287 + s // 2 - t} 659Z",
)


def branches(x, z, top, thickness):
    mid = top + (700 - top) // 2
    a = x + 44 + thickness // 2
    return f"""M{x} {mid} L{z - t - 10} {top + f + 50} Q{z + 5} {top + f + 9} {z - t - 67} {top + f}
    V{top}H{z + 68}V{top + f}Q{z + 26} {top + f + 12} {z + 2} {top + f + 42}
    L{a + thickness // 2} {mid - 32}L{z + 16} {648 - f}
    Q{z + 31} {693 - f} {z + 61} {700 - f}V700H{z - thickness - 32}V{700 - f}
    Q{z - thickness + 19} {691 - f} {z - thickness - 6} {650 - f}L{a - thickness // 2} {mid + 20}
    L{x} {mid + 60}Z"""


add("k", 625, upright(83, -34) + branches(83 + s - 14, 511, 226, s))


def zee(top, width, stroke):
    return f"M58 {top}H{width - 35}V{top + f}L{55 + stroke} {700 - t}H{width - 166}Q{width - 93} {700 - t} {width - 53} 558H{width - 28}L{width - 44} 700H28V{700 - f}L{width - 66 - stroke} {top + t}H159Q92 {top + t} 71 {top + 131}H44Z"


add("z", 494, zee(226, 494, s))
g_thick = s - 12
g = f"""M57 367 Q57 212 264 212Q346 212 392 239L535 206V{254 + 16 * b}H423
Q467 304 467 359Q467 524 252 524 Q212 524 180 517
Q{112 + 20 * b} 553 {112 + 20 * b} 573 Q{112 + 20 * b} 607 213 607H330
Q530 607 530 739Q530 940 224 940 Q28 940 28 820
Q28 744 139 {674 + 20 * b} Q52 653 52 598 Q52 551 145 499 Q57 459 57 367Z
M{57 + g_thick} 359 Q{57 + g_thick} {524 - t} 269 {524 - t}
Q{467 - g_thick} {524 - t} {467 - g_thick} 376Q{467 - g_thick} {212 + t} 255 {212 + t}
Q{57 + g_thick} {212 + t} {57 + g_thick} 359Z
M{105 + 29 * b} 803 Q{105 + 29 * b} {940 - t} 259 {940 - t}
Q{475 - 14 * b} {940 - t} {475 - 14 * b} {795 + 13 * b}
Q{475 - 14 * b} {684 + 33 * b} 304 {684 + 33 * b}
H183Q{105 + 29 * b} 741 {105 + 29 * b} 803Z"""
add("g", 565, g)


# Cyrillic lower case
def two_posts(top, sw, wide):
    return stem(83, sw, top) + stem(wide - 83 - sw, sw, top)


def italic_link(left, right, top):
    return f"M{left} {631 - t}L{right} {top + 26}V{top + 26 + t + 19}L{left} 650Z"


def breve(x, y):
    return f"M{x - 146} {y}H{x - 95}Q{x - 75} {y + 42} {x} {y + 42}Q{x + 73} {y + 42} {x + 95} {y}H{x + 146}Q{x + 125} {y + 111 + 16 * b} {x} {y + 111 + 16 * b}Q{x - 129} {y + 111 + 16 * b} {x - 146} {y}Z"


add("и", 664, two_posts(226, s, 664) + italic_link(83 + s - 10, 581 - s + 10, 226))
add("й", 664, groups["и"][1] + breve(332, 28))
add("к", 620, stem(83, s, 226) + branches(83 + s - 14, 511, 226, s))


def flag_cap(x, z, y, thick):
    return f"M{x} {y}H{z}L{z + 18} {y + 146}H{z - 7}Q{z - 44} {y + thick} {z - 116} {y + thick}H{x}Z"


def tee(width, top, thick):
    half = width // 2
    side = flag_cap(half - 21, width - 45, top, t)
    return (
        side
        + reflect(side, width)
        + f"M{half - thick // 2} {top}h{thick}"
        + foot(half - thick // 2, thick, r=68)
        + "Z"
    )


add("т", 548, tee(548, 226, s))
add("г", 475, stem(83, s, 226) + flag_cap(117, 431, 226, t))
add(
    "ш",
    895,
    two_posts(226, s, 895) + stem((895 - s) // 2, s, 226) + bar(103, 781, 700 - t),
)


def spur(z, y):
    return f"M{z - 171} {y + 5 - t}H{z}L{z - 16} {y + 161}H{z - 44}Q{z - 70} {y} {z - 171} {y}Z"


add("щ", 931, groups["ш"][1] + spur(899, 700))
add("ц", 654, two_posts(226, s, 620) + bar(103, 510, 700 - t) + spur(627, 700))


def che(z, top, thick):
    x = 83
    return (
        f"M83 {top + 165}"
        + head(x, thick, top, r=52)
        + f"V{top + 158} Q{x + thick} {top + 246} 306 {top + 246}Q{z - 26} {top + 246} {z + 29} {top + 214}V{top + 214 + t}Q{z - 97} {top + 256 + t} 255 {top + 256 + t} Q83 {top + 256 + t} 83 {top + 165}Z"
        + stem(z, thick, top)
    )


add("ч", 638, che(555 - s, 226, s))


def iotated(top, wide, sw):
    z = wide - 40
    width = wide - sw - 199
    return (
        stem(83, sw, top)
        + bar(105, z - width + 53, (700 + top) // 2 - 25)
        + transform(oval(width, top, sw), dx=wide - width)
    )


add("ю", 858, iotated(226, 858, s))


def zhe(top, wide, sw, reach):
    half = (wide - sw) // 2
    stroke = branches(half + sw - 12, wide - reach, top, sw - 9)
    return stem(half, sw, top) + stroke + reflect(stroke, wide)


add("ж", 916, zhe(226, 916, s, 96))


def phi(top, wide, sw):
    x = (wide - sw) // 2
    cross = ring(43, top + 8, wide - 86, 684 - top, sw - 6)
    return (
        cross
        + f"M{x} 324"
        + head(x, sw, -34 if top else -79)
        + foot(x, sw, 924 if top else 780)
        + "Z"
    )


add("ф", 830, phi(226, 830, s))


# The soft sign has a straight seam below the bowl.
def loop(x, z, top, end, sw):
    y = (top + end) // 2
    return f"""M{x} {top} H{z - 223} Q{z} {top} {z} {y - 3} Q{z} {end} {z - 227} {end} H{x}Z
    M{x} {top + t} V{end - t} H{z - 254} Q{z - sw} {end - t} {z - sw} {y + 9}
    Q{z - sw} {top + t} {z - 258} {top + t} Z"""


def soft_sign(top, z, sw, x=83):
    return stem(x, sw, top) + loop(
        x + sw - 12, z, top + ((700 - top) * 37) // 100, 700, sw - 4
    )


add("ь", 606, soft_sign(226, 565, s))
add("ы", 911, soft_sign(226, 565, s) + stem(828 - s, s, 226))


def hard(top, wide, sw):
    return soft_sign(top, wide - 37, sw, 208) + reflect(flag_cap(32, 203, top, t), 243)


add("ъ", 721, hard(226, 721, s))


def two_loops(top, z, sw):
    mid = top + round((700 - top) * 0.48)
    return (
        stem(83, sw, top)
        + loop(83 + sw - 10, z - 41, top, mid, sw - 7)
        + loop(83 + sw - 10, z, mid - t, 700, sw)
    )


add("в", 620, two_loops(226, 575, s))


def crossed_c(wide, top):
    curve = transform(
        small_c(), wide / 524, (700 - top) / 474, 0, 700 - ((700 - top) / 474) * 700
    )
    return reflect(curve, wide) + bar(wide // 3, wide - 78, (top + 700) // 2 - 35)


add("э", 527, crossed_c(527, 226))


def ze(top, wide, sw):
    x = wide - 42
    y = top + round((700 - top) * 0.47)
    return f"""M56 {top + 62}Q123 {top - 14} {x - 201} {top - 14}
    Q{x - 19} {top - 14} {x - 19} {top + 108}Q{x - 19} {y - 30} {x - 175} {y - 8}
    Q{x} {y + 7} {x} {y + 117} Q{x} 714 {x - 239} 714Q110 714 36 632
    L{96 + 21 * b} {572 - 13 * b}L{115 + 21 * b} {579 - 13 * b}Q152 {714 - t} {x - 236} {714 - t}
    Q{x - sw} {714 - t} {x - sw} {y + 123}Q{x - sw} {y + t // 2} 192 {y + t // 2}
    H161V{y - t // 2}H195 Q{x - sw - 15} {y - t // 2} {x - sw - 15} {top + 100}
    Q{x - sw - 15} {top + t - 14} {x - 227} {top + t - 14}Q163 {top + t - 14} {129 + 16 * b} {top + 124}
    H{103 + 16 * b}Z"""


add("з", 517, ze(226, 517, s))


def el(top, z, sw):
    return (
        stem(z - sw, sw, top)
        + f"""M168 {top}H{z - 21}V{top + t}H{244 + 12 * b}
    Q218 700 90 710L30 {647 - 25 * b}L45 {628 - 25 * b}
    Q172 651 {192} {top + f + 68} Q196 {top + f + 10} 137 {top + f}V{top}Z"""
    )


add("л", 638, el(226, 555, s))


def de(top, width, sw):
    z = width - 133
    ledge = spur(width - 35, 700)
    return (
        f"""M{z - sw} {top + t}H{248 + b * 19}Q234 574 {158 + 33 * b} {700 - t}H{z - sw}Z
    M149 {top}H{z + 56}V{top + f} Q{z} {top + f + 13} {z} {top + f + 56}V{700 - t}
    H{width - 35}V700H35V{700 - t}H106Q165 590 184 {top + 100} Q184 {top + f + 7} 149 {top + f}Z"""
        + ledge
        + reflect(ledge, width)
    )


add("д", 705, de(226, 705, s))


def em(top, width, sw):
    stop = width // 2
    return (
        stem(83, t, top)
        + stem(width - 83 - sw, sw, top)
        + f"M109 {top}H{93 + sw}L{stop + sw // 2} {700 - 2 * t - 53}L{width - 97 - sw} {top} H{width - 58 - sw}L{stop + 36} 700H{stop - 12}L109 {top + 85}Z"
    )


add("м", 808, em(226, 808, s))


def arr(top, wide, sw):
    y = top + (700 - top) // 2 + 13
    return (
        stem(83, sw, top)
        + loop(83 + sw - 13, wide - 91, top, y, sw - 5)
        + leg(wide - 368 - 17 * b, wide - 74 - sw, y - t // 2, 700, sw)
    )


add("я", 657, reflect(arr(226, 657, s), 657))

add(
    "б",
    578,
    oval(578, 226, s + 3)
    + f"""M40 469 Q32 99 263 46 L435 8 Q487 -6 507 -40 H530
L508 {79 + 24 * b}L240 {149 + 14 * b} Q131 182 108 425Z""",
)
# Capitals. Give the serifs on isolated stems more reach.
add("I", 324 + b * 52, stem(105))
add("KК", 758, stem(92) + branches(92 + w - 12, 638, 0, w))
add("XХ", 752, cross(0, 752, w + 9))
add("Z", 663, zee(0, 663, w + 5))
add("MМ", 966, em(0, 966, w))
add("TТ", 710, tee(710, 0, w))
add("BВ", 730, two_loops(0, 681, w))
add("PР", 684, stem(92) + loop(92 + w - 12, 639, 0, 393, w + 7))
add("R", 790, arr(0, 790, w))
add("Я", 790, reflect(arr(0, 790, w), 790))
add("V", 769, vee(0, 769, 712, w + 11))
add(
    "W",
    1136,
    desc(66, 315, 0, 710, w)
    + rise(315 + w // 2 - t // 2, 539, 0, 710)
    + desc(489, 765, 0, 710, w)
    + rise(765 + w // 2 - t // 2, 1070 - t, 0, 710),
)


def a_cap(width):
    half = width // 2
    up = transform(
        rise(half + w // 2 - t // 2, width - 99 - t, 0, 710, t), -1, -1, width, 700
    )
    down = transform(desc(77, half, 0, 710, w), -1, -1, width, 700)
    return up + down + bar(205, 535, 441)


add("AА", 771, a_cap(771))
add("D", 820, stem(92) + loop(92 + w - 13, 777, 0, 700, w + 14))
add(
    "N",
    830,
    f"""M92 100Q92 {f + 15} 36 {f}V0H{111 + w}
L{738 - t} {524 - 75 * b}"""
    + head(738 - t, t)
    + f"""V709H{738 - t // 2 - 11}
L{92 + t} {120 + 47 * b}"""
    + foot(92, t, r=64)
    + "Z",
)


def flag_foot(x, z):
    return f"M{x} {700 - t}H{z - 167}Q{z - 71} {700 - t} {z - 36} 538H{z - 8}L{z - 37} 700H{x}Z"


def loud_bar(x, z, y):
    return f"""M{x} {y - t // 2}H{z - 83}Q{z - 32} {y - t // 2} {z - 27} {y - 95}H{z}
    V{y + 101}H{z - 27}Q{z - 39} {y + t // 2} {z - 83} {y + t // 2}H{x}Z"""


add("L", 632, stem(92) + flag_foot(136, 624))
add("Г", 614, stem(92) + flag_cap(132, 565, 0, t))
add("F", 644, groups["Г"][1] + loud_bar(127, 491, 337))
add("EЕ", 688, groups["F"][1] + flag_foot(126, 670))
add("Ё", 688, groups["EЕ"][1] + transform(dots(327), dy=-220))
add(
    "U",
    812,
    """M92 340"""
    + head(92, w)
    + f"""V413Q{92 + w} {698 - t} 432 {698 - t}Q{703 - t} {698 - t} {703 - t} 414"""
    + head(703 - t, t, r=71)
    + "V406Q703 714 411 714Q92 714 92 418Z",
)
add(
    "J",
    450,
    f"M{345 - w} 329"
    + head(345 - w, w, r=78)
    + f"""V432Q345 714 138 714
Q66 714 28 674L{63 + 14 * b} {603 - 18 * b}H{89 + 14 * b}
Q127 {711 - t} 166 {711 - t} Q{345 - w} {711 - t} {345 - w} 470Z""",
)
add(
    "Q",
    810,
    groups["OО"][1]
    + f"""M320 698L448 686Q594 {838 - 29 * b} 779 {797 - 28 * b}
L789 821Q699 868 618 868Q471 868 320 698Z""",
)
c_cap = f"""M647 42L667 224H635Q581 {t - 14} 383 {t - 14} Q{54 + w} {t - 14} {54 + w} 329
Q{54 + w} {703 - t} 404 {703 - t} Q559 {703 - t} 653 508L684 525Q594 714 375 714
Q40 714 40 356Q40 -14 402 -14 Q524 -14 647 42Z"""
add("CС", 720, c_cap)
add(
    "G",
    794,
    f"""M675 42L691 219H659Q596 {t - 14} 396 {t - 14} Q{54 + w} {t - 14} {54 + w} 329
Q{54 + w} {714 - t} 419 {714 - t}Q{529 - b * 19} {714 - t} {688 - w} {634 - 20 * b}V468"""
    + head(688 - w, w, 378, r=76)
    + """V646Q536 714 397 714Q40 714 40 356
    Q40 -14 411 -14Q551 -14 675 42Z""",
)
add("S", 613, transform(small_s(), 613 / 467, 726 / 502, 0, -320))
add(
    "Y",
    748,
    f"""M22 0H{136 + w}V{f}Q{60 + w} {f + 7} {89 + w} {f + 55}
L{376 + w // 2} 337L{674 - t} {f + 48}Q{689 - t} {f + 6} {611 - t} {f}V0H727V{f}
Q694 {f + 5} 661 {f + 74}L{363 + w // 2} 407"""
    + foot(363 - w // 2, w, r=76)
    + f"""V432L72 {f + 58}Q54 {f + 14} 22 {f}Z""",
)
add("Б", 723, soft_sign(0, 680, w) + flag_cap(128, 594, 0, t))
add("Д", 852, de(0, 852, w))
add("Ж", 1106, zhe(0, 1106, w, 115))
add("З", 653, ze(0, 653, w))
add("И", 820, two_posts(0, w, 820) + italic_link(83 + w - 10, 737 - w + 10, 0))
add("Й", 820, groups["И"][1] + breve(410, -192))
add("Л", 780, el(0, 697, w))
add("П", 806, two_posts(0, w, 806) + bar(105, 687, 0))
add(
    "У",
    770,
    desc(78, 397, 0, 518, w)
    + rise(397 + w // 2 - t // 2, 694 - t, 0, 518)
    + f"""M{397 + w // 2 - t} 469L{397 + w // 2} 518 Q301 844 62 680L{96 + 14 * b} {594 - 18 * b}L{121 + 14 * b} {587 - 18 * b} Q296 756 {397 + w // 2 - t} 469Z""",
)
add("Ф", 968, phi(0, 968, w))
add("Ц", 849, two_posts(0, w, 806) + bar(104, 699, 700 - t) + spur(820, 700))
add("Ч", 838, transform(che(555 - s, 226, s), 838 / 638, 700 / 474, 0, -334))
add(
    "Ш", 1096, two_posts(0, w, 1096) + stem((1096 - w) // 2, w) + bar(109, 983, 700 - t)
)
add("Щ", 1130, groups["Ш"][1] + spur(1102, 700))
add("Ъ", 849, hard(0, 849, w))
add("Ы", 1031, soft_sign(0, 640, w) + stem(948 - w, w))
add("Ь", 721, soft_sign(0, 680, w))
add("Э", 751, reflect(c_cap, 751) + bar(258, 667, 307))
add("Ю", 1040, iotated(0, 1040, w + 4))

# Each figure fits the same set. Zero is a narrow, directionally cut
# lozenge with rounded sides, from the archive inventory stamp.
d = 98 + 45 * b
fig = 634
add("0", fig, oval(fig, 0, d))
custom_zero = f"""M318 -14Q583 57 583 350 Q583 643 316 714Q51 643 51 350 Q51 57 318 -14Z
M{51 + d} 319 Q{51 + d} {587 - b * 17} 327 {711 - t}
Q{583 - d} {625 - b * 17} {583 - d} 381 Q{583 - d} {113 + 17 * b} 307 {t - 11}
Q{51 + d} {75 + 17 * b} {51 + d} 319Z"""
add(
    "1",
    fig,
    f"M107 102L{301 + d // 2} -10H{324 + d // 2}"
    + foot(324 - d // 2, d, r=134)
    + "V89L118 134Z",
)
add(
    "2",
    fig,
    f"""M55 141 Q112 -14 316 -14 Q551 -14 551 162
Q551 288 390 415 L{185 + 51 * b} {699 - d}H419 Q503 {699 - d} 543 {612 - b * 39}H573L549 700H46V664
L284 {413 - 51 * b}Q{551 - d} 266 {551 - d} 165 Q{551 - d} {t + 17} 281 {t + 17}
Q156 {t + 17} 87 155Z""",
)
add(
    "3",
    fig,
    f"""M73 14H537V{30 + t}L{308 + 23 * b} {266 - b * 12} Q583 260 583 454
Q583 714 289 714 Q111 714 42 622L{110 + 21 * b} {561 - 20 * b}L{131 + 21 * b} {567 - 20 * b}
Q183 {714 - t} 302 {714 - t} Q{583 - d} {714 - t} {583 - d} 488 Q{583 - d} {319 + 16 * b} 284 {319 + 16 * b}
H187V{319 - t + 16 * b}L397 {11 + d}H175Q108 {11 + d} 83 {100 + d}H53Z""",
)
add(
    "4",
    fig,
    f"""M{491 - d} 481V{111 + 27 * b}L{82 + 30 * b} 481Z
M36 480L{459 - b * 21} -9H491V481H599V{481 + t + 10}H491"""
    + foot(491 - d, d, r=77)
    + f"V{481 + t + 10}H36Z",
)
add(
    "5",
    fig,
    f"""M114 0H554L{527 - 14 * b} {d}H{154 + 17 * b}L{132 + 17 * b} 239
Q222 207 322 207 Q582 207 582 434Q582 714 277 714Q111 714 42 632
L{105 + 17 * b} {573 - b * 13}H{133 + 17 * b} Q162 {714 - t} 299 {714 - t}
Q{582 - d} {714 - t} {582 - d} 490 Q{582 - d} {248 + t} 284 {248 + t}
Q170 {248 + t} 103 {303 + 28 * b}L71 {289 + 30 * b}Z""",
)
six = f"""M121 361 Q236 243 365 243Q588 243 588 462
Q588 714 317 714Q48 714 48 411Q48 84 535 -14L543 {t - 16}
Q{48 + d} {89 + b * 33} {48 + d} 422Q{48 + d} {714 - t} 327 {714 - t}
Q{588 - d} {714 - t} {588 - d} 491Q{588 - d} {262 + t} 326 {262 + t}
Q246 {262 + t} 121 {361 + t}Z"""
add("6", fig, six)
add("9", fig, transform(six, -1, -1, fig, 700))
add(
    "7",
    fig,
    f"""M82 0H590V{t}L{295 + b * 18} 713H{184 - b * 16} L500 {d} H204Q141 {d} 75 {d + 114}H48Z""",
)
eight = f"""M73 171Q73 -14 331 -14 Q555 -14 555 142 Q555 248 405 319
Q578 399 578 512Q578 714 301 714Q55 714 55 534Q55 414 229 343Q73 266 73 171Z
M{73 + d - 18} 113Q{73 + d - 18} {210 - 23 * b} {361 - 24 * b} {299 - 20 * b}
Q{561 - d} {242 - 27 * b} {561 - d} 146Q{561 - d} {t - 14} 297 {t - 14}Q{73 + d - 18} {t - 14} {73 + d - 18} 113Z
M{55 + d} 538 Q{55 + d} {714 - t} 326 {714 - t} Q{589 - d} {714 - t} {589 - d} 561
Q{589 - d} {465 + b * 32} {275 + 24 * b} {364 + b * 22} Q{55 + d} {416 + 29 * b} {55 + d} 538Z"""
add("8", fig, eight)

# Punctuation, label dividers, multiplication and decimal units.
dot = diamond(139, 638, 70 + 12 * b)
add(".", 278, dot)
comma = (
    f"M61 649L136 {564 - 19 * b}Q213 608 213 682Q213 761 81 835L54 816Q169 720 61 649Z"
)
add(",", 278, comma)
add(":", 278, dot + transform(dot, dy=-332))
add(";", 278, comma + transform(dot, dy=-332))
add("·", 278, transform(dot, dy=-285))
add("’", 278, transform(comma, dy=-566))
add("‘", 278, transform(comma, -1, -1, 278, 834))
add("'", 272, f"M{81 - 12 * b} -5H{191 + 12 * b}L{162 + 7 * b} 228H{110 - 7 * b}Z")
for code, len_ in [("-", 386), ("–", 640), ("—", 1010)]:
    add(code, len_, bar(35, len_ - 35, 403 - 9 * b, t + 17))
add("/", 459, f"M{368 - 25 * b} -48H434L{91 + 25 * b} 792H25Z")
angle = f"M196 175H{247 + 22 * b}L{114 + 22 * b} 381L{247 + 22 * b} 584H196L34 397V365Z"
add("«", 516, angle + transform(angle, dx=201))
add("»", 516, reflect(groups["«"][1], 516))
paren = f"M354 -91L373 -65Q{58 + s} 86 {58 + s} 355Q{58 + s} 623 373 806L354 832Q58 647 58 366 Q58 73 354 -91Z"
add("(", 414, paren)
add(")", 414, reflect(paren, 414))
add(
    "+",
    638,
    bar(67, 571, 342 - t // 2, t + 12) + bar(313 - t // 2, 325 + t // 2, 95, 510),
)
add(
    "×",
    638,
    f"M99 168 L{133 + 14 * b} {134 - 14 * b} L580 578 L{544 - 14 * b} {614 + 14 * b}Z"
    + f"M544 131L{580 + 14 * b} {166 + 14 * b}L136 610 L{99 - 14 * b} {574 - 14 * b}Z",
)
add(
    "!",
    301,
    f"M{70 - 16 * b} 1H{231 + 16 * b}L{176 + 8 * b} 497H{125 - 8 * b}Z"
    + transform(dot, dx=12),
)

# Keep the hand-cut inventory stamp outside the master sheet. The
# first proposal uses a plain oval. Later edits must preserve the stamp.
directory.mkdir(exist_ok=True)
(directory / f"{style}-zero.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{fig}" height="1186" viewBox="0 -226 {fig} 1186"><path d="{custom_zero}"/></svg>\n'
)
lines = ['<svg xmlns="http://www.w3.org/2000/svg">']
for name, (width, path) in groups.items():
    lines.append(
        f'<g data-chars="{escape(name)}" data-width="{width}"><path fill-rule="nonzero" d="{path}"/></g>'
    )
lines.append("</svg>")
(directory / f"{style}.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")
