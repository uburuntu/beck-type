"""Exercise compare-text against controlled changes in temporary font copies."""

import argparse
import json
from pathlib import Path
from shutil import copytree
import subprocess
from tempfile import TemporaryDirectory

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
TITLE = "TIDE / ПРИЛИВ"


def run(cli, work):
    def call(*args):
        return json.loads(subprocess.check_output([cli, *args]))

    def compare(a, b, text, *options, match=False):
        proc = subprocess.run([cli, "compare-text", a, b, text, *options], capture_output=True)
        assert proc.returncode == (0 if match else 1) and not proc.stderr, proc.stderr
        report = json.loads(proc.stdout)
        assert report["matches"] == match and report["checked"] == 1
        return report

    project = work / "poster"
    copytree(ROOT / "outlines/foamline/fonts", project)
    first = project / call("build", project)["file"]
    plain = work / "plain.ttf"
    with TTFont(first) as face:
        del face["GPOS"]
        face.save(plain)
    assert call("compare", first, plain)["unchanged"] == 23
    lost = compare(first, plain, TITLE)
    assert lost["advances"] == [[7636, 7690]]
    shifts = lost["changes"][0]["differences"]["changes"]
    assert [b - a for a, b in (d["advance"] for d in shifts)] == [10, 15, 10, 10, 9]
    assert [d["bytes"] for d in shifts] == [[0, 1], [7, 9], [11, 13], [13, 15], [15, 17]]
    assert not compare(first, plain, "0123456789", match=True)["changes"]

    def feature(name, code):
        path = work / f"{name}.ttf"
        with TTFont(plain) as face:
            tag = {c: face.getBestCmap()[ord(c)] for c in "TID"}
            addOpenTypeFeaturesFromString(
                face, "languagesystem DFLT dflt; languagesystem latn dflt; " + code.format(**tag)
            )
            face.save(path)
        return path

    balanced = feature(
        "balanced", "feature kern {{ pos {T} <0 0 10 0>; pos {I} <0 0 -10 0>; }} kern;"
    )
    balance = compare(plain, balanced, "TIDE")
    assert len(set(balance["advances"][0])) == 1
    moves = balance["changes"][0]["differences"]["changes"]
    assert [d["visual_index"] for d in moves] == [0, 1]
    assert [b - a for a, b in (d["advance"] for d in moves)] == [10, -10]
    shifted = feature("shifted", "feature kern {{ pos {T} <32 -19 0 0>; }} kern;")
    offset = compare(plain, shifted, "TIDE")["changes"][0]["differences"]["changes"]
    assert (
        len(offset) == 1 and offset[0]["x_offset"] == [0, 32] and offset[0]["y_offset"] == [0, -19]
    )
    compare(balanced, shifted, "TIDE", "--feature", "kern=0", match=True)

    ligature = feature("together", "feature liga {{ sub {T} {I} by {D}; }} liga;")
    clusters = compare(plain, ligature, "TIDE")["changes"][0]
    assert clusters["glyph_count"] == [4, 3]
    assert clusters["differences"] == {
        "kind": "different_clusters",
        "visual_index": 0,
        "bytes": [[0, 1], [0, 2]],
    }

    packed = work / "packed.woff2"
    with TTFont(first) as face:
        face.reorderGlyphs([face.getGlyphOrder()[0], *reversed(face.getGlyphOrder()[1:])])
        face.flavor = "woff2"
        face.save(packed)
    ids = lambda p: [g["id"] for g in call("inspect", p, TITLE)["glyphs"]]
    assert ids(first) != ids(packed)
    compare(first, packed, TITLE, match=True)

    shallower = work / "line.ttf"
    with TTFont(first) as face:
        face["OS/2"].sTypoDescender += 20
        face.save(shallower)
    line = compare(first, shallower, TITLE)
    assert not line["changes"] and [m["descent"] for m in line["line_metrics"]] == [-175, -155]
    assert call("compare", first, shallower)["line_metrics"] == line["line_metrics"]
    inter = ROOT / "vendor/inter/roman.ttf"
    proof = compare(
        inter,
        inter,
        "МАРА 012",
        "--axis",
        "wght=637.25",
        "--feature",
        "tnum=1",
        "--language",
        "ru",
        match=True,
    )
    assert proof["axes"][0]["wght"]["value"] == 637.25 and proof["features"] == {"tnum": 1}
    print(
        "Checked spacing loss, balanced changes, offsets, ligatures, reordered WOFF2, line metrics and variable settings."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        run(args.binary, Path(tmp))
