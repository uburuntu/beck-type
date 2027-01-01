"""Stave. Tall cut-metal characters for a small architecture festival."""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(*args):
    result = subprocess.run(
        ["glyphry", *args], capture_output=True, text=True, check=False
    )
    if result.returncode:
        raise ValueError(result.stderr or result.stdout)
    return json.loads(result.stdout)


def master(root, bold):
    style = "Bold" if bold else "Regular"
    project = root / style
    run(
        "init",
        project,
        "Stave",
        "--outline",
        "--empty",
        "--page",
        "-220",
        "850",
        "--space",
        "190",
    )
    drawing = root / (style + "-ink")
    drawing.mkdir()
    args = []
    widths = {}

    # x increases to the right. y=0 is the cap, y=700 is the baseline.
    # Pairs are line endpoints. Four numbers are a quadratic control and end.
    def put(group, width, *paths, left=48, right=None):
        advance = width + left + (left if right is None else right)
        widths[group] = advance

        def contour(path):
            parts = []
            for j, coords in enumerate(path):
                values = [
                    round(v + (left if i % 2 == 0 else 0)) for i, v in enumerate(coords)
                ]
                parts.append(
                    ("M" if j == 0 else "Q" if len(coords) == 4 else "L")
                    + " ".join(map(str, values))
                )
            return "".join(parts) + "Z"

        ink = " ".join(map(contour, paths))
        path = drawing / f"u{ord(group):04X}.svg"
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{advance}" height="1070" viewBox="0 -220 {advance} 1070"><path fill-rule="evenodd" d="{ink}"/></svg>\n'
        )
        args.extend(["--add", group, path])

    def flip(path, w):
        return [
            tuple((w if i % 2 == 0 else 700) - v for i, v in enumerate(op))
            for op in path
        ]

    t, h, w = (130, 108, 480) if bold else (64, 56, 428)

    def box(x, y, u, v):
        return [(x, y), (u, y), (u, v), (x, v)]

    def loop(w, top=-9, bt=709):
        bend = min(188, (bt - top) * 0.45)
        cut = 116
        return [
            (0, top + cut),
            (cut, top),
            (w - bend, top),
            (w, top, w, top + bend),
            (w, bt - cut),
            (w - cut, bt),
            (bend, bt),
            (0, bt, 0, bt - bend),
        ]

    def hole(w, top=-9, bt=709):
        a, b = top + h, bt - h
        cut = 47 if bold else 75
        bend = min(188 - t * 0.76, (b - a) / 2)
        return [
            (t, a + cut),
            (t + cut, a),
            (w - t - bend, a),
            (w - t, a, w - t, a + bend),
            (w - t, b - cut),
            (w - t - cut, b),
            (t + bend, b),
            (t, b, t, b - bend),
        ]

    put("O", w, loop(w), hole(w), left=42)
    put(
        "Q",
        w,
        [
            (0, 107),
            (116, -9),
            (w - 188, -9),
            (w, -9, w, 179),
            (w, 593),
            (w - 70, 663),
            (w + 18, 785),
            (w + 18 - h, 785),
            (w - 128 - h * 0.5, 709),
            (188, 709),
            (0, 709, 0, 521),
        ],
        hole(w),
        left=42,
        right=52,
    )
    for letter in "CG":
        shelf = [(w, 232), (w - t, 232)]
        bottom = [(w - t, 470), (w, 470)]
        if letter == "G":
            bottom = [(w - t, 410), (w * 0.45, 410), (w * 0.45, 410 - h), (w, 410 - h)]
        a = loop(w)
        b = hole(w)
        put(
            letter,
            w,
            a[:4]
            + shelf
            + [
                (w - t, b[3][-1]),
                (w - t, b[2][1], *b[2]),
                b[1],
                b[0],
                (t, b[-1][-1]),
                (t, b[-2][1], *b[-2]),
                b[-3],
                b[-4],
            ]
            + bottom
            + a[4:],
            left=42,
        )
    put(
        "D",
        w,
        [(0, 0), (w - 192, 0), (w, 0, w, 192), (w, 588), (w - 112, 700), (0, 700)],
        [
            (t, h),
            (w - t - 92, h),
            (w - t, h, w - t, h + 92),
            (w - t, 700 - h - 56),
            (w - t - 56, 700 - h),
            (t, 700 - h),
        ],
    )
    bar = 316
    put(
        "H",
        w,
        [
            (0, 0),
            (t, 0),
            (t, bar - h / 2),
            (w - t, bar - h / 2),
            (w - t, 0),
            (w, 0),
            (w, 700),
            (w - t, 700),
            (w - t, bar + h / 2),
            (t, bar + h / 2),
            (t, 700),
            (0, 700),
        ],
    )
    put("I", t, box(0, 0, t, 700), left=64)
    e = w - 60
    for c in "EF":
        end = [(t, 700 - h), (e, 700 - h), (e, 700)] if c == "E" else [(t, 700)]
        put(
            c,
            e,
            [
                (0, 0),
                (e, 0),
                (e, h),
                (t, h),
                (t, bar - h / 2),
                (e - 60, bar - h / 2),
                (e - 60, bar + h / 2),
                (t, bar + h / 2),
                *end,
                (0, 700),
            ],
            right=30,
        )
    put(
        "L",
        e,
        [(0, 0), (t, 0), (t, 700 - h), (e, 700 - h), (e, 700), (0, 700)],
        right=20,
    )
    put(
        "T",
        w,
        [
            (0, 0),
            (w, 0),
            (w, h),
            (w / 2 + t / 2, h),
            (w / 2 + t / 2, 700),
            (w / 2 - t / 2, 700),
            (w / 2 - t / 2, h),
            (0, h),
        ],
        left=20,
    )
    a = loop(w)
    b = hole(w)
    floor = a[4:] + [(t, b[-1][-1]), (t, b[-2][1], *b[-2]), b[-3], b[-4]]
    put(
        "U",
        w,
        [
            (0, 0),
            (t, 0),
            (t, b[-1][-1]),
            (t, b[-2][1], *b[-2]),
            b[-3],
            b[-4],
            (w - t, 0),
            (w, 0),
            *a[4:],
        ],
    )
    put(
        "J",
        w,
        [(0, 442), (t, 442), *floor[4:], (w - t, 0), (w, 0), *a[4:]],
        left=26,
        right=48,
    )
    p = w - 8
    for c in "PR":
        leg = [(p, 700), (p - t - 6, 700), (p - t - 99, 422)] if c == "R" else []
        put(
            c,
            p,
            [
                (0, 0),
                (p - 178, 0),
                (p, 0, p, 178),
                (p, 320),
                (p - 102, 422),
                *leg,
                (t, 422),
                (t, 700),
                (0, 700),
            ],
            [
                (t, h),
                (p - t - 82, h),
                (p - t, h, p - t, h + 82),
                (p - t, 422 - h - 52),
                (p - t - 52, 422 - h),
                (t, 422 - h),
            ],
            right=32,
        )
    put(
        "B",
        w,
        [
            (0, 0),
            (w - 184, 0),
            (w - 16, 0, w - 16, 168),
            (w - 16, 253),
            (w - 95, 332),
            (w, 350, w, 480),
            (w, 592),
            (w - 108, 700),
            (0, 700),
        ],
        [
            (t, h),
            (w - t - 100, h),
            (w - t - 16, h, w - t - 16, h + 84),
            (w - t - 16, 308 - h / 2 - 45),
            (w - t - 61, 308 - h / 2),
            (t, 308 - h / 2),
        ],
        [
            (t, 308 + h / 2),
            (w - t - 85, 308 + h / 2),
            (w - t, 308 + h / 2, w - t, 393 + h / 2),
            (w - t, 700 - h - 54),
            (w - t - 54, 700 - h),
            (t, 700 - h),
        ],
    )
    # Diagonal strokes are optically heavier. Thin joins keep the crotches open.
    d = t + 8
    span = w + 46
    m = span / 2
    s = 49 if bold else 21
    apex = 540 if bold else 608
    v = [
        (0, 0),
        (d, 0),
        (m, apex),
        (span - d, 0),
        (span, 0),
        (m + s + 22, 700),
        (m - s - 22, 700),
    ]
    put("V", span, v, left=18)
    cut = 416

    def edge(y):
        return d + (m - d) * ((700 - y) / apex)

    put(
        "A",
        span,
        [
            (0, 700),
            (m - s - 22, 0),
            (m + s + 22, 0),
            (span, 700),
            (span - d, 700),
            (span - edge(cut + h), cut + h),
            (edge(cut + h), cut + h),
            (d, 700),
        ],
        [(edge(cut), cut), (m, 700 - apex), (span - edge(cut), cut)],
        left=18,
    )
    put(
        "Y",
        span,
        [
            (0, 0),
            (d, 0),
            (m, 300),
            (span - d, 0),
            (span, 0),
            (m + t / 2, 418),
            (m + t / 2, 700),
            (m - t / 2, 700),
            (m - t / 2, 418),
        ],
        left=18,
    )
    put(
        "X",
        span,
        [
            (0, 0),
            (d, 0),
            (m, 248 if bold else 280),
            (span - d, 0),
            (span, 0),
            (m + d * 0.53, 337),
            (span, 700),
            (span - d, 700),
            (m, 426 if bold else 402),
            (d, 700),
            (0, 700),
            (m - d * 0.53, 337),
        ],
        left=22,
    )
    put(
        "K",
        w,
        [
            (0, 0),
            (t, 0),
            (t, 336),
            (w - d, 0),
            (w, 0),
            (t + 124, 298),
            (w + 18, 700),
            (w + 18 - d, 700),
            (t + 52, 400),
            (t, 476),
            (t, 700),
            (0, 700),
        ],
        right=44,
    )
    put(
        "N",
        w,
        [
            (0, 0),
            (t, 0),
            (w - t * 0.84, 456 if bold else 545),
            (w - t * 0.84, 0),
            (w, 0),
            (w, 700),
            (w - t, 700),
            (t * 0.84, 244 if bold else 155),
            (t * 0.84, 700),
            (0, 700),
        ],
    )
    span = w + 180
    m = span / 2
    put(
        "M",
        span,
        [
            (0, 0),
            (t + 10, 0),
            (m, 398),
            (span - t - 10, 0),
            (span, 0),
            (span, 700),
            (span - t * 0.84, 700),
            (span - t * 0.84, 233 if bold else 176),
            (m + t * 0.29, 522),
            (m - t * 0.29, 522),
            (t * 0.84, 233 if bold else 176),
            (t * 0.84, 700),
            (0, 700),
        ],
    )
    span += 72
    m = span / 2
    put(
        "W",
        span,
        [
            (0, 0),
            (t, 0),
            (m * 0.56, 534),
            (m - t * 0.44, 88),
            (m + t * 0.44, 88),
            (m * 1.44, 534),
            (span - t, 0),
            (span, 0),
            (m * 1.46 + t * 0.59, 700),
            (m * 1.46 - t * 0.59, 700),
            (m, 306 if bold else 242),
            (m * 0.54 + t * 0.59, 700),
            (m * 0.54 - t * 0.59, 700),
        ],
        left=24,
    )
    put(
        "Z",
        w,
        [
            (0, 0),
            (w, 0),
            (w, h),
            (d, 700 - h),
            (w, 700 - h),
            (w, 700),
            (0, 700),
            (0, 700 - h),
            (w - d, h),
            (0, h),
        ],
        left=32,
    )

    # A flat diagonal through the waist, ending in two vertical cuts.
    def s_head():
        return [
            (0, 294 + h * 0.36),
            (0, 106),
            (115, -9),
            (w - 175, -9),
            (w, -9, w, 166),
            (w, 214),
            (w - t, 214),
            (w - t, h + 65),
            (w - t, h - 9, w - t - 74, h - 9),
            (t + 60, h - 9),
            (t, h + 51),
            (t, 240 - h * 0.31),
        ]

    put("S", w, s_head() + flip(s_head(), w), left=40)
    put("0", w, loop(w), hole(w), box(w / 2 - 31, 271, w / 2 + 31, 429), left=42)
    u = 194 if bold else 165
    put(
        "1",
        u,
        [
            (0, 86),
            (u - t, 0),
            (u, 0),
            (u, 700),
            (u - t, 700),
            (u - t, h + 37),
            (0, h + 99),
        ],
        left=44,
        right=60,
    )
    put(
        "2",
        w,
        [
            (0, 107),
            (116, -9),
            (w - 188, -9),
            (w, -9, w, 179),
            (w, 290),
            (t, 700 - h - 35),
            (t, 700 - h),
            (w, 700 - h),
            (w, 700),
            (0, 700),
            (0, 700 - h - 70),
            (w - t, 252),
            (w - t, 174),
            (w - t, h - 9, w - t - 100, h - 9),
            (t + 50, h - 9),
            (t, h + 41),
            (t, 221),
            (0, 221),
        ],
        left=38,
    )
    put(
        "3",
        w,
        [
            (0, 0),
            (w, 0),
            (w, h),
            (w * 0.57, 270),
            (w - 148, 270),
            (w, 270, w, 436),
            *a[4:],
            (0, 469),
            (t, 469),
            *floor[4:],
            (w - t, 470),
            (w - t, 270 + h, w - t - 85, 270 + h),
            (138, 270 + h),
            (138, 270),
            (w - t - 42, h),
            (0, h),
        ],
        left=38,
    )
    f = w + 22
    r = f - 66 - t
    put(
        "4",
        f,
        [
            (0, 445),
            (r, 0),
            (r + t, 0),
            (r + t, 445),
            (f, 445),
            (f, 445 + h),
            (r + t, 445 + h),
            (r + t, 700),
            (r, 700),
            (r, 445 + h),
            (0, 445 + h),
        ],
        [(t * 0.9, 445), (r, 148 if bold else 104), (r, 445)],
        left=32,
    )
    put(
        "5",
        w,
        [
            (0, 0),
            (w - 16, 0),
            (w - 16, h),
            (t, h),
            (t, 244),
            (w - 158, 244),
            (w, 244, w, 402),
            *a[4:],
            (0, 466),
            (t, 466),
            *floor[4:],
            (w - t, 434),
            (w - t, 244 + h, w - t - 82, 244 + h),
            (0, 244 + h),
        ],
        left=40,
    )
    six = [
        (0, 110),
        (119, -9),
        (w - 175, -9),
        (w, -9, w, 165),
        (w, 191),
        (w - t, 191),
        (w - t, h + 55),
        (w - t, h - 9, w - t - 64, h - 9),
        (t + 50, h - 9),
        (t, h + 41),
        (t, 295),
        (t + 48, 247),
        (w - 155, 247),
        (w, 247, w, 402),
        *a[4:],
    ]
    gap = [
        (t, 247 + h + 49),
        (t + 49, 247 + h),
        (w - t - 83, 247 + h),
        (w - t, 247 + h, w - t, 330 + h),
        *b[4:],
    ]
    put("6", w, six, gap, left=42)
    put("9", w, flip(six, w), flip(gap, w), left=42)
    put(
        "7",
        w,
        [(0, 0), (w, 0), (w, h), (t + 44, 700), (44, 700), (w - t, h), (0, h)],
        left=28,
    )
    put(
        "8",
        w,
        [
            (0, 107),
            (116, -9),
            (w - 188, -9),
            (w, -9, w, 179),
            (w, 252),
            (w - 86, 338),
            (w, 360, w, 466),
            *a[4:],
            (0, 442),
            (86, 356),
            (0, 334, 0, 226),
        ],
        hole(w, -9, 397 if bold else 378),
        hole(w, 290 if bold else 322, 709),
        left=42,
    )
    dot = 118 if bold else 83
    put(".", dot, box(0, 700 - dot, dot, 700), left=55)
    put(":", dot, box(0, 258 - dot, dot, 258), box(0, 600 - dot, dot, 600), left=77)
    put("-", 288, box(0, 358 - h / 2, 288, 358 + h / 2), left=50)
    put(
        "/",
        323,
        [(0, 780), (335, -40), (335 + d, -40), (d, 780)],
        left=24,
        right=d + 34,
    )
    put("́", 180, [(0, 700), (80, 596), (180, 596), (72, 700)], left=10)
    adj = {
        "AV": -22,
        "VA": -22,
        "TA": -25,
        "AT": -25,
        "LT": -23,
        "LY": -23,
        "LA": 12,
        "PA": -18,
        "YA": -22,
        "AY": -22,
        "VO": -12,
        "OV": -12,
        "FA": -19,
        "RT": -11,
        "WA": -9,
        "AW": -9,
    }
    if not bold:
        adj = {k: round(v * 1.35) for k, v in adj.items()}
    # Test the all-pairs optical report against actual poster copy.
    adj.update(
        {
            "KS": -42,
            "TO": -24 if bold else -46,
            "ST": -24 if bold else -37,
            "XI": -25,
            "IA": -22,
            "WI": -22,
            "WO": -16,
            "OW": -16,
        }
    )
    kern = drawing / "pairs.json"
    kern.write_text(json.dumps(adj))
    patch = drawing / "draw.patch"
    patch.write_text(json.dumps(run("propose", project, *args, "--kern", kern)))
    rules = drawing / "seats.json"
    rules.write_text(
        json.dumps(
            [
                {
                    "mark": "́",
                    "anchor": [100, 0],
                    "on": c,
                    "at": [widths[c] // 2, 765 if bold else 750],
                }
                for c in "HQ"
            ]
        )
    )
    group = drawing / "group.patch"
    group.write_text(json.dumps(run("attach", project, rules, "--review", patch)))
    run("apply", project, group)
    return project


def draw(root):
    root.mkdir()
    a, b = [master(root, bold) for bold in [False, True]]
    out = root / "Cuts"
    return run("weights", a, b, out, "--samples", HERE / "poster.json", "--tnum")


if __name__ == "__main__":
    import sys

    print(draw(Path(sys.argv[1])))
