"""Vietnamese extension adapted from the independent creator’s Sorrel trial."""

import html
import re
import unicodedata as u
from itertools import product


def use(part, x=0, y=0, w=1, h=1):
    art = f'<use href="#{part}" x="{x}" y="{y}"/>'
    if (w, h) == (1, 1):
        return art
    return f'<g transform="translate({x} {y}) scale({w} {h})"><use href="#{part}" x="0" y="0"/></g>'


def path(name, d):
    return f'<g id="{name}"><path fill-rule="evenodd" d="{d}"/></g>'


def box(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/>'


traits = [
    path(
        "uhorn",
        "M0 0C88 0 105 -43 89 -122Q86 -137 103 -141L162 -150Q181 -153 184 -135C211 -18 145 67 6 68Z",
    ),
    path(
        "cup",
        "M-159 -119Q-165 -133 -147 -135L-110 -137Q-98 -139 -93 -128C-82 -103 -47 -87 -1 -87C44 -87 78 -102 92 -128Q98 -139 110 -137L148 -135Q164 -133 159 -119C142 -60 81 -31 0 -31C-83 -31 -142 -60 -159 -119Z",
    ),
    path(
        "smallwave",
        "M-126 26C-115 -24 -91 -45 -57 -45C-8 -45 21 -8 50 -8Q72 -8 81 -37Q84 -46 95 -44L118 -39Q128 -36 125 -24C115 20 89 43 54 43C16 43 -20 5 -52 5Q-72 5 -81 34Q-84 44 -95 42L-117 38Q-129 36 -126 26Z",
    ),
    path(
        "hoi",
        "M-80 -56C-63 -75 -29 -88 7 -88C58 -88 93 -66 93 -28C93 16 39 24 28 70Q24 84 9 84H-26Q-43 84 -39 68C-32 14 20 3 20 -20C20 -40 -12 -43 -51 -21Q-63 -14 -70 -25L-82 -42Q-87 -50 -80 -56Z",
    ),
    path(
        "horn",
        "M0 0C97 -2 122 -45 105 -120Q102 -135 117 -138L164 -147Q180 -151 184 -135C211 -18 145 67 6 68Z",
    ),
]
tones = ["", "\u0300", "\u0309", "\u0303", "\u0301", "\u0323"]
marks = dict(zip(tones[1:], ["grave", "hoi", "tilde", "acute", "berry"]))
centers = {
    "a": 266,
    "e": 278,
    "i": 153,
    "o": 286,
    "u": 292,
    "y": 261,
    "A": 319,
    "E": 296,
    "I": 169,
    "O": 370,
    "U": 352,
    "Y": 303,
}
lowcenter = {
    "i": 120,
    "y": 382,
    "a": 255,
    "e": 280,
    "u": 290,
    "U": 351,
    "O": 367,
    "o": 286,
}


def char(base, t):
    return u.normalize("NFC", base + t)


def upper_marks(x, capital, modifier, m, narrow, early):
    if modifier in "âêô" and m and m != "berry":
        if m == "tilde":
            if early:
                return use(
                    "circ", x, -79 if capital else 33, 1, 0.64 if capital else 0.92
                ) + use(
                    "tilde",
                    x,
                    -174 if capital else -130,
                    0.89,
                    0.63 if capital else 0.93,
                )
            if capital:
                return use("circ", x - 104, -102, 0.8, 0.84) + use(
                    "smallwave", x + 149, -127, 0.88, 1.12
                )
            return use("circ", x, 33, 1, 0.92) + use("tilde", x, -131, 0.89, 0.93)
        sign = -1 if m == "grave" else 1
        if early:
            return use(
                "circ",
                x - sign * 54,
                -108 if capital else 34,
                0.92,
                0.88 if capital else 1,
            ) + use(
                m,
                x + sign * 141,
                -154 if capital else -58,
                0.81 if capital else 0.90,
                0.73 if capital else 0.9,
            )
        dx = (169 if m == "hoi" else 168) if capital else 148
        return use(
            "circ", x - sign * 56, -104 if capital else 30, 0.92, 0.89 if capital else 1
        ) + use(
            m,
            x + sign * dx,
            (-117 if m == "hoi" else -143) if capital else -64,
            0.81 if capital else 0.86,
            0.71 if capital else 0.90,
        )
    if modifier == "ă":
        if not m or m == "berry":
            return use("breve", x, -146 if capital else 16)
        if early:
            return use(
                "breve", x, -99 if capital else 23, 1.13, 0.68 if capital else 0.94
            ) + use(
                m,
                x,
                -169 if capital else -119,
                0.76 if capital else 0.9,
                0.56 if capital else 0.90,
            )
        if capital:
            if m == "tilde":
                return use("cup", x - 122, -9, 0.78, 1.08) + use(
                    "smallwave", x + 164, -127, 0.92, 1.12
                )
            sign = -1 if m == "grave" else 1
            return use("cup", x - sign * 90, -8, 0.86, 1.08) + use(
                m, x + sign * 156, -117 if m == "hoi" else -141, 0.81, 0.71
            )
        return use("breve", x, 28, 1.19, 0.94) + use(
            m, x, -99 if m == "hoi" else -125, 0.83, 0.83 if m == "hoi" else 0.9
        )
    deco = use("circ", x, -125 if capital else 26) if modifier in "âêô" else ""
    if m and m != "berry":
        deco += use(
            m,
            x,
            -125 if capital else 26,
            (0.76 if m == "tilde" else 0.82) if narrow else 1,
            1,
        )
    return deco


def draw(source, form, t, early):
    base = u.normalize("NFD", form)[0]
    width, body = source[{"Đ": "D", "đ": "d"}.get(base, base)]
    if form == "Đ":
        return width, body + box(14, 305, 335, 79), "D"
    if form == "đ":
        return 616, body + box(278, 40, 307, 70), "d"
    m = marks.get(t)
    if base == "i" and m != "berry":
        width = 306
        body = use("leg", 106)
    x = centers[base]
    if form in "ƠơƯư":
        ox, oy, s, h = {
            "ơ": (380, 188, 1, 1),
            "Ơ": (489, 25, 1.21, 1.14),
            "ư": (449, 185, 0.84, 1.10),
            "Ư": (574, 14, 0.86, 1.20),
        }[form]
        if early:
            s = {"ư": 0.90, "Ư": 0.93}.get(form, s)
        body += use("uhorn" if form == "ư" and not early else "horn", ox, oy, s, h)
        x -= 42 if form in "Ơơ" else 18
        width += {"ơ": 27, "Ơ": 19, "ư": 66, "Ư": 58}[form]
    body += upper_marks(x, form.isupper(), form.lower(), m, base.lower() == "i", early)
    if m == "berry":
        body += use(
            "berry",
            345 if early and base == "y" else lowcenter.get(base, centers[base]),
            835,
        )
    model = base
    if m and m != "berry" or form.lower() in "âêôă":
        model = char(base, "\u0301")
    return width, body, model


vowels = "aăâeêioôơuưy"

forms = {char(v, t): (v, t) for v, t in product(vowels + vowels.upper(), tones)} | {
    "Đ": ("Đ", ""),
    "đ": ("đ", ""),
}


def chapter(old, ref, *, early=False):
    """Replay the initial positions or the accepted revision on the frozen sheet."""
    source = {}
    for letters, width, body in re.findall(
        r'<g data-chars="([^"]+)" data-width="(\d+)">(.*?)</g>\n', old
    ):
        # Sorrel uses one line per panel. Preserve its nested groups.
        for c in html.unescape(letters):
            source[c] = (int(width), body)
    assert "à" in source and "D" in source
    newletters = [c for c in forms if c not in source]
    assert len(newletters) == 102
    out = []
    aliases = {}
    for c in newletters:
        width, body, alias = draw(source, *forms[c], early)
        out.append(f'<g data-chars="{c}" data-width="{width}">{body}</g>')
        aliases[c] = alias

    kern = {}
    known = sorted(set("".join(ref)) | set(aliases) | {"⅞"})
    for a, b in product(known, repeat=2):
        if a not in aliases and b not in aliases:
            continue
        if a in "ƠỜỞỠỚỢƯỪỬỮỨỰ" and b in "TVWYXÝŸỲỶỸỴ":
            continue
        v = ref.get(aliases.get(a, a) + aliases.get(b, b))
        if early:
            if v:
                kern[a + b] = v
            continue
        if a == "ĩ" and b in "TVYÝŸỲỴỶỸ" or b == "ĩ" and a in "TfYÝŸỲỴỶỸï":
            v = 21
        if a in "ỲỴỶỸ" and b == "⅞":
            v = 16
        if a in "ƯỪỮỬỨỰ" and b == "ầ":
            v = 12
        if v:
            kern[a + b] = v
    parts = traits[3:] if early else traits
    sheet = old.replace("</defs>", "\n".join(parts) + "\n</defs>").replace(
        "</svg>", "\n".join(out) + "\n</svg>"
    )
    return sheet, kern, newletters
