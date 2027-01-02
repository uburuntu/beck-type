"""A second edition of the Selvedge woven catalogue with Vietnamese names."""

import unicodedata as u
import xml.etree.ElementTree as ET
from collections import defaultdict

TONE = {"": "", "̀": "grave", "́": "acute", "̉": "hook", "̃": "wave", "̣": "diamond"}
VOWELS = "aăâeêioôơuưy"
LABELS = [
    "Dệt thổ cẩm",
    "Sợi đay và vải lanh",
    "Áo dài màu đỏ",
    "Những đường chỉ",
    "Vải lụa Duy Xuyên",
    "Khăn lụa màu hồng",
    "Nghệ An  ·  23 × 34",
    "ĐẮK LẮK",
    "MẪU VẢI",
    "ĐIỂM DỆT",
    "Tơ tằm",
    "Đà Nẵng",
    "Thái Bình",
    "Bộ sưu tập",
    "Chất liệu",
    "Dệt may",
    "lụa  ·  lụa",
    "Hà Nội",
    "HOÀ BÌNH",
    "Màu chàm",
    "CHỈ THÊU",
]


def forms():
    return {
        u.normalize("NFC", base + tone): (base, tone)
        for base in VOWELS + VOWELS.upper()
        for tone in TONE
    }


def part(name, d):
    return f'<g id="{name}"><path d="{d}"/></g>'


def use(name, x=0, y=0, sx=1, sy=1):
    return (
        f'<g transform="translate({x} {y}) scale({sx} {sy})"><use href="#{name}"/></g>'
    )


def panel(c, width, body):
    return f'<g data-chars="{c}" data-width="{width}">{body}</g>'


def traits(b):
    r = 54 + b * 13
    return [
        part(
            "acute",
            f"M{-91 - b * 5} -16L{29 - b * 18} -147H{116 + b * 6}V-120L{-64 + b * 14} 0Z",
        ),
        part(
            "grave",
            f"M{91 + b * 5} -16L{-29 + b * 18} -147H{-116 - b * 6}V-120L{64 - b * 14} 0Z",
        ),
        part("diamond", f"M0 -{r}L{r} 0L0 {r}L-{r} 0Z"),
        part(
            "roof",
            f"M-154 -21L{-26 - b * 18} -135H{26 + b * 18}L154 -21L134 0L0 {-74 + b * 20}L-134 0Z",
        ),
        part(
            "cup",
            f"M-153 -124H-117Q-88 {-54 - b * 26} 0 {-54 - b * 26}Q88 {-54 - b * 26} 117 -124H153Q131 0 0 0Q-131 0 -153 -124Z",
        ),
        part(
            "hook",
            f"M-86 -115Q-63 -162 8 -162Q91 -162 91 -102Q91 -66 46 -41Q9 -23 8 0H-28Q-28 -37 {-1 - b * 11} -63Q{26 - b * 18} -86 {26 - b * 18} -101Q{26 - b * 18} -123 -12 -123Q-42 -123 -63 -94Z",
        ),
        part(
            "wave",
            f"M-159 -14Q-138 -118 -63 -118Q-38 -118 16 {-96 - b * 12}Q54 {-77 - b * 15} 77 {-77 - b * 15}Q111 {-77 - b * 15} 129 -120L160 -109Q139 0 61 0Q35 0 -19 {-23 + b * 10}Q-55 {-42 + b * 15} -79 {-42 + b * 15}Q-108 {-42 + b * 15} -128 0Z",
        ),
        part(
            "horn",
            f"M0 0Q122 -5 {85 - b * 11} -133L133 -162L182 -134Q191 48 12 {49 + b * 14}Z",
        ),
    ]


def share(old, defs):
    # Move each donor to defs. The accepted zero remains a local edit.
    source = ET.fromstring(old.replace(' xmlns="http://www.w3.org/2000/svg"', ""))
    widths = {}
    for group in source:
        found = set(group.get("data-chars", "")) & set("aeiouyAEIOUYdD")
        if not found:
            continue
        (c,) = found
        widths[c] = int(group.get("data-width"))
        if c == "i":
            path = group.find(".//path")
            stem, dot = path.get("d").split("ZM")
            assert stem and dot
            path.set("d", stem + "Z")
            defs.append(
                '<g id="bare">'
                + "".join(ET.tostring(ch, encoding="unicode") for ch in group)
                + "</g>"
            )
            path.set("d", "M" + dot)
            group.append(ET.fromstring('<use href="#bare"/>'))
        name = "body" + c
        defs.append(
            f'<g id="{name}">'
            + "".join(ET.tostring(ch, encoding="unicode") for ch in group)
            + "</g>"
        )
        group[:] = [ET.fromstring(f'<use href="#{name}"/>')]
    source.set("xmlns", "http://www.w3.org/2000/svg")
    return ET.tostring(source, encoding="unicode"), widths


def make(old, b, first=False, *, joined=False):
    defs = traits(b)
    groups = []
    sides = defaultdict(str)
    old, widths = share(old, defs)
    for c, (base, tone) in forms().items():
        plain = u.normalize("NFD", base)[0]
        if c == plain:
            continue
        cap = base.isupper()
        kind = base.lower()
        width = widths[plain]
        ink = use("bare" if plain == "i" and tone != "̣" else "body" + plain)
        x = width // 2 + {"A": -16, "a": -8, "e": 4, "E": -9, "u": -4, "U": -4}.get(
            plain, 0
        )
        bottom = -57 if cap else 160
        narrow = plain in "Ii"
        if kind in "ơư":
            hx, hy = {"o": (421, 222), "O": (573, 9), "U": (716, 3), "u": (550, 229)}[
                plain
            ]
            ink += use("horn", hx, hy)
            width = hx + 210
        if kind in "ăâêô":
            mod = "cup" if kind == "ă" else "roof"
            if tone and tone != "̣":
                if cap:
                    sign = -1 if tone == "̀" else 1
                    extra = 0 if first or joined or tone != "̃" or mod == "cup" else 48
                    ink += use(mod, x - sign * 113, bottom, 0.91, 1)
                    ink += use(
                        TONE[tone],
                        x + sign * (134 + extra),
                        bottom - 7,
                        0.68 if tone == "̃" else 0.84,
                        0.89,
                    )
                else:
                    ink += use(mod, x, bottom)
                    ink += use(TONE[tone], x, bottom - 171, 0.91, 0.9)
            else:
                ink += use(mod, x, bottom)
        elif tone and tone != "̣":
            ink += use(
                TONE[tone],
                x,
                bottom,
                0.59
                if narrow and tone == "̃"
                else (0.90 if first else 0.81)
                if narrow
                else 1,
                0.91 if cap else 1,
            )
        if tone == "̣":
            ink += use("diamond", 411 if plain == "y" else x, 832)
        groups.append(panel(c, width, ink))
        sides[plain] += c
    for c, plain, x, y in [
        ("Đ", "D", 10 if first else 24, 322),
        ("đ", "d", 264 if first else 245, 94 if first else 102),
    ]:
        length = 368 if plain == "D" else 304 if first else 305
        bar = f'<rect x="{x}" y="{y}" width="{length}" height="{46 + b * 24}"/>'
        groups.append(panel(c, widths[plain], use("body" + plain) + bar))
        sides[plain] += c
    groups.append(panel("̛", 237, use("horn", 22, 180)))
    groups.append(panel("̣", 200, use("diamond", 100, 832)))
    addon = "\n".join(groups)
    sheet = old.replace(
        ">\n", ">\n<defs>\n" + "\n".join(defs) + "\n</defs>\n", 1
    ).replace("</svg>", addon + "\n</svg>")
    return sheet, dict(sides)
