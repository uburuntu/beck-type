"""Check the second publication against the earlier sheet and a conventional rebuild."""

import json
import sys
from itertools import permutations, product
from pathlib import Path
from unicodedata import normalize

import uharfbuzz as hb
from accents import LABELS, forms
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from replay import run, write
from revise import instances
from verify_fork import positions

WEIGHTS = [400, 475, 500, 550, 600, 625, 700]
STYLES = ["Regular", "Medium", "Semibold", "Bold"]
TIPS = set("EFЕЁ") | {c for c in forms() if normalize("NFD", c)[0] == "E"}
assert len(TIPS) == 15


def variants():
    changed = set()
    for c in forms():
        raw = normalize("NFD", c)
        if len(raw) != 3:
            continue
        for first, last in permutations(raw[1:]):
            for stem in (raw[0] + first, normalize("NFC", raw[0] + first)):
                if stem + last != raw and normalize("NFC", stem + last) == c:
                    changed.add(stem + last)
    assert len(changed) == 116
    return sorted(changed)


def spelling(font, words):
    def shape(word, ccmp=True):
        buf = hb.Buffer()
        buf.add_str(word)
        buf.guess_segment_properties()
        buf.language = "vi"
        hb.shape(font, buf, {"ccmp": ccmp, "tnum": True})
        assert all(i.codepoint for i in buf.glyph_infos)
        return [
            (g.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
        ]

    broken = 0
    for text in words:
        actual = "T" + text + "V 27"
        expected = shape(normalize("NFC", actual))
        assert shape(actual) == expected == shape(normalize("NFD", actual)), text
        broken += shape(actual, False) != expected
    assert broken == 24
    for label in LABELS:
        assert shape(label) == shape(normalize("NFD", label))


def checked(a, b, spec, labels, unchanged, proof=None):
    extra = ["--proof", proof] if proof else []
    result = run("check", a, b, spec, "--samples", labels, *extra)
    assert result["matches"] and result["actual"]["unchanged"] == unchanged, (
        a,
        b,
        str(result)[:430],
    )
    assert not result["changed_ink_bounds"] and not result["shifted"]


def verify(base, root):
    baseline = root / "Baseline"
    restored = root / "Reopened"
    for directory in [baseline, restored]:
        instances(directory, WEIGHTS)
    with (
        TTFont(restored / "Cuts/Variable.ttf") as new,
        TTFont(base / "Reopened/Cuts/Variable.ttf") as old,
    ):
        chars = set(map(chr, new.getBestCmap()))
        original = set(map(chr, old.getBestCmap()))
    assert len(chars) == 284 and len(original) == 148 and original < chars
    expansion = write(
        root / "Expansion.json",
        {"version": 1, "added": sorted(chars - original), "preserve_ink_bounds": True},
    )
    edit = write(
        root / "Change.json",
        {"version": 1, "redrawn": sorted(TIPS), "preserve_ink_bounds": True},
    )
    same = write(root / "Same.json", {"version": 1, "preserve_ink_bounds": True})
    mixed = variants()
    lines = write(root / "Labels.json", LABELS + mixed)
    for file in [Path("Cuts") / f"{s}.ttf" for s in STYLES] + [
        Path(f"{w}.ttf") for w in WEIGHTS
    ]:
        for stage in ["Baseline", "Reopened"]:
            checked(
                base / stage / file,
                root / stage / file,
                expansion,
                base / "labels.json",
                148,
            )
        proof = root / "Letters.html" if file.name == "Bold.ttf" else None
        checked(baseline / file, restored / file, edit, lines, 269, proof)
        spelling(hb.Font(hb.Face((restored / file).read_bytes())), mixed)
        print(file, "148 earlier drawings preserved, 15 edited in the second family")

    paths = [
        baseline / "Cuts/Variable.ttf",
        restored / "Cuts/Variable.ttf",
        root / "Original.ttf",
        root / "Short.ttf",
    ]
    # Review the actual variable fonts in one operation, retaining a
    # control at the unchanged default. Compare to static instances below.
    plan = {
        "version": 2,
        "axis": "wght",
        "language": "vi",
        "features": {"tnum": 1},
        "cases": [
            {"at": [400], "expect": json.loads(same.read_bytes())},
            {"at": WEIGHTS[1:], "expect": json.loads(edit.read_bytes())},
        ],
    }
    schedule = write(root / "All.json", plan)
    multi = run(
        "check", *paths[2:], schedule, "--samples", lines, "--proof", root / "All.html"
    )
    assert multi["matches"]
    for w, result in zip(WEIGHTS, multi["locations"], strict=True):
        assert result["matches"] and result["checked"] == len(LABELS) + len(mixed)
        assert all(a["wght"]["value"] == w for a in result["settings"]["axes"])
        assert result["actual"]["unchanged"] == (284 if w == 400 else 269)
    fonts = [hb.Font(hb.Face(p.read_bytes())) for p in paths]
    for w in WEIGHTS:
        for font in fonts:
            font.set_variations({"wght": w})
            spelling(font, mixed)
        for a, b in product(chars, repeat=2):
            text = a + b
            assert len({tuple(positions(font, text)) for font in fonts}) == 1, (text, w)
        original = root / f"Original{w}.ttf"
        short = root / f"Short{w}.ttf"
        for source, target in zip(paths[2:], [original, short], strict=True):
            with TTFont(source, recalcTimestamp=False) as variable:
                instance = instantiateVariableFont(variable, {"wght": w})
                instance.save(target)
            with TTFont(target) as instance:
                end = round(492 + (w - 400) / 300 * (16 if target == original else -8))
                for c in TIPS:
                    glyph = instance["glyf"][instance.getBestCmap()[ord(c)]]
                    assert [x for x, y in glyph.coordinates if y == 363] == [end], (
                        w,
                        c,
                    )
        checked(restored / f"{w}.ttf", original, same, lines, 284)
        proof = root / "Fork.html" if w == 700 else None
        checked(
            original,
            short,
            same if w == 400 else edit,
            lines,
            284 if w == 400 else 269,
            proof,
        )
        print(w, "all 80,656 ordered pairs matched in four builds")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
