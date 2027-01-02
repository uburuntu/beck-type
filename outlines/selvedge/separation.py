"""Reconstruct just the fused tilde, retaining every accepted pair and advance."""

import shutil
import sys
from pathlib import Path

from accents import make
from replay import STYLES, pairs, run, write

LETTERS = "ẪỄỖ"
WEIGHTS = [400, 475, 500, 550, 600, 625, 700]
WORDS = [
    "MẪU VẢI",
    "NHẪN",
    "LỄ HỘI",
    "NGỖNG",
    "GỖ",
    "Ễ Ẫ Ỗ",
    "Ế Ắ Ẵ Ở",
    "ƯẪ ỨẪ ỪẪ ỬẪ ỮẪ ỰẪ",
    "0123456789",
]


def trial(book, root):
    root.mkdir()
    for i, style in enumerate(STYLES):
        approved = book / "Reopened" / style
        control = root / style
        shutil.copytree(approved, control)
        old = root / f"{style}.svg"
        base = book / "Reopened-sources" / f"{style}-base.svg"
        old.write_text(make(base.read_text(), i, joined=True)[0])
        earlier = approved / "art/sheet.svg"
        patch = root / f"{style}.patch"
        report = run(
            "sketch",
            control,
            old,
            "--from",
            earlier,
            "--proof",
            root / f"{style}.html",
            "--patch",
            patch,
        )
        findings = report["outline_review"]["findings"]
        assert [item["group"] for item in findings] == list(LETTERS)
        assert all(
            item["kind"] == "fused_accent"
            and item["measurement"] == {"parts": ["roof", "wave"], "contours": 1}
            for item in findings
        )
        run("apply", control, patch)
        assert pairs(control) == pairs(approved)
    run("weights", root / "Regular", root / "Bold", root / "Cuts", "--tnum")
    expect = {"version": 1, "redrawn": list(LETTERS), "preserve_ink_bounds": True}
    plan = write(
        root / "Change.json",
        {
            "version": 2,
            "axis": "wght",
            "cases": [{"at": WEIGHTS, "expect": expect}],
        },
    )
    result = run(
        "check",
        root / "Cuts/Variable.ttf",
        book / "Reopened/Cuts/Variable.ttf",
        plan,
        "--samples",
        write(root / "Letters.json", WORDS),
        "--proof",
        root / "Separate.html",
    )
    assert all(r["actual"]["unchanged"] == 281 for r in result["locations"])
    print("Checked three redraws at seven locations and retained both pair lists")


def measure(variable):
    # Optional independent geometry run with the dependencies in qa/axis.py.
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "qa"))
    from axis import Shape

    face = hb.Font(hb.Face(variable.read_bytes()))
    with TTFont(variable) as font:
        gids = [font.getGlyphID(font.getBestCmap()[ord(c)]) for c in LETTERS]
    gaps = []
    for weight in range(400, 701):
        face.set_variations({"wght": weight})
        for glyph in gids:
            pen = Shape()
            face.draw_glyph_with_pen(glyph, pen)
            a, b = [part for part in pen.ink.geoms if part.bounds[1] > 700]
            gaps.append(a.distance(b))
    assert min(gaps) > 47 and len(gaps) == 903
    print(len(gaps), "gaps", min(gaps), max(gaps))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        trial(Path(sys.argv[1]), Path(sys.argv[2]))
    elif len(sys.argv) == 2:
        measure(Path(sys.argv[1]))
    else:
        sys.exit("separation.py BOOK CONTROL or separation.py VARIABLE.ttf")
