"""Compare a separately rebuilt Designspace with the returned variable."""

import sys
from itertools import product
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from replay import run, write
from revise import compare


def positions(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    assert all(g.codepoint for g in buf.glyph_infos)
    return [(p.x_advance, p.x_offset, p.y_offset) for p in buf.glyph_positions]


def main(root):
    paths = [
        root / "Reopened/Cuts/Variable.ttf",
        root / "Original.ttf",
        root / "Short.ttf",
    ]
    fonts = [hb.Font(hb.Face(p.read_bytes())) for p in paths]
    with TTFont(paths[0]) as source:
        chars = list(map(chr, source.getBestCmap()))
    assert len(chars) == 148
    labels = root / "labels.json"
    unchanged = write(root / "unchanged.json", {"version": 1})
    for w in [400, 475, 500, 550, 600, 625, 700]:
        for f in fonts:
            f.set_variations({"wght": w})
        for a, b in product(chars, repeat=2):
            reference, opened, edited = [positions(f, a + b) for f in fonts]
            assert reference == opened == edited, (w, a, b, reference, opened, edited)
        old = root / f"Original{w}.ttf"
        new = root / f"Short{w}.ttf"
        for path, target in zip(paths[1:], [old, new], strict=True):
            with TTFont(path, recalcTimestamp=False) as design:
                instance = instantiateVariableFont(design, {"wght": w})
                instance.save(target)
            with TTFont(target) as instance:
                end = 492 + (w - 400) / 300 * (16 if target == old else -8)
                for c in "EFЕЁ":
                    glyph = instance["glyf"][instance.getBestCmap()[ord(c)]]
                    assert [x for x, y in glyph.coordinates if y == 363] == [round(end)]
        expected = run(
            "check", root / f"Reopened/{w}.ttf", old, unchanged, "--samples", labels
        )
        assert expected["matches"] and expected["actual"]["unchanged"] == 148
        if w == 400:
            assert run("check", old, new, unchanged, "--samples", labels)["matches"]
        else:
            proof = root / "Fork.html" if w == 700 else None
            compare(old, new, labels, proof)
        print(w, "all ordered pairs and four tip positions verified", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
