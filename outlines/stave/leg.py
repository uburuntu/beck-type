"""Open the inner join of Stave Bold R and test the change at reading size."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

from check import ink, opened
from corner import publication_layout, proof, rebuild_ufo, verify
from draw import HERE, run
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont


JOIN_X, JOIN_Y = 291, 422
KERN_WORDS = ["ORDER", "ROAD", "CORRIDOR", "RIVER DOOR", "ROOFTOP", "ARCADE"]


def revise(base, folder, delta):
    folder.mkdir()
    for style in ("Regular", "Bold"):
        shutil.copytree(base / style, folder / style)
    project = folder / "Bold"
    original = folder / "original.svg"
    revised = folder / "leg.svg"
    run("redraw", project, "R", original)
    text = original.read_text()
    before = f"L{JOIN_X} {JOIN_Y}L178 422"
    after = f"L{JOIN_X + delta} {JOIN_Y}L178 422"
    assert text.count(before) == 1
    revised.write_text(text.replace(before, after))
    patch = folder / "leg.json"
    patch.write_text(json.dumps(run("propose", project, "R", revised)))
    assert run("apply", project, patch)["targets"] == ["R"]
    samples = folder / "words.json"
    samples.write_text(json.dumps(KERN_WORDS))
    run("weights", folder / "Regular", project, folder / "Cuts", "--samples", samples, "--tnum")
    assert verify(base, folder, letter="R") == 42


def leg_thickness(path, weight):
    """Read the leg and stem intersections below the bowl in the exported font."""
    font = opened(path, weight)
    pen = ink(font, font.get_nominal_glyph(ord("R")))
    result = []
    for height in (250, 140):
        crossings = []
        for op, args in pen:
            if op == "moveTo":
                first = last = args[0]
                continue
            point = first if op == "closePath" else args[-1]
            x, y = last
            a, b = point
            if (y <= height < b) or (b <= height < y):
                assert op in ("lineTo", "closePath"), (args, weight, height)
                crossings.append(x + (height - y) * (a - x) / (b - y))
            last = point
        assert len(crossings) == 4, crossings
        crossings.sort()
        result.append(round(crossings[-1] - crossings[-2], 2))
    return result


def conventional(base, folder, python, delta):
    sources = folder / "Independent"
    shutil.copytree(base / "Cuts/Sources", sources)
    path = sources / "Bold.ufo/glyphs/u00052.glif"
    glyph = ET.parse(path)
    points = [p for p in glyph.findall("./outline/contour/point") if p.get("x") == str(JOIN_X) and p.get("y") == str(700 - JOIN_Y)]
    assert len(points) == 1
    points[0].set("x", str(JOIN_X + delta))
    glyph.write(path, encoding="UTF-8", xml_declaration=True)
    rebuilt = folder / "Revised.ttf"
    rebuild_ufo(python, sources, rebuilt)
    native = folder / "B/Cuts/Variable.ttf"
    assert verify(base, folder, letter="R", after=rebuilt) == 42
    with TTFont(rebuilt) as other, TTFont(native) as expected:
        for weight in (400, 475, 500, 550, 600, 625, 700):
            paths = []
            for font in (other, expected):
                glyphs = font.getGlyphSet(location={"wght": weight})
                pen = RecordingPen()
                glyphs[font.getBestCmap()[ord("R")]].draw(pen)
                paths.append(pen.value)
            assert paths[0] == paths[1], weight


def trial(base, folder, python):
    variants = {"A": base}
    for label, delta in [("B", 18), ("C", 34)]:
        target = folder / label
        revise(base, target, delta)
        variants[label] = target
    conventional(base, folder, python, 18)
    readings = {}
    for label, version in variants.items():
        path = version / "Cuts/Variable.ttf"
        readings[label] = {w: leg_thickness(path, w) for w in range(400, 701, 50)}
    assert readings["A"][400] == readings["B"][400] == readings["C"][400]
    assert all(a > b > c for a, b, c in zip(readings["A"][700], readings["B"][700], readings["C"][700]))
    proof(folder, [(label, version / "Cuts") for label, version in variants.items()],
          title="R and P", headline="R P", line="ORDER ROAD", small="CORRIDOR")
    for project in (base, folder / "B"):
        subprocess.run([sys.executable, HERE / "print_test.py", project], check=True)
    assert publication_layout(base / "Stave.pdf") == publication_layout(folder / "B/Stave.pdf")
    for label, name in (("B", "Moderate"), ("C", "Open")):
        project = variants[label]
        kit = folder / (name + ".html")
        packed = run("pack", project / "Regular", "--weights", project / "Bold", "--tnum", kit)
        reopened = folder / (name + "-reopened")
        assert run("unpack", kit, reopened)["sha256"] == packed["sha256"]
        for file in packed["sha256"]:
            assert (project / "Cuts" / file).read_bytes() == (reopened / "Cuts" / file).read_bytes()
    (folder / "measurements.json").write_text(json.dumps(readings, indent=2) + "\n")
    print(json.dumps(readings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="fresh Stave project produced by draw.py")
    parser.add_argument("directory", type=Path, help="new directory for the private replay")
    parser.add_argument("fontmake_python", type=Path, help="Python with the pinned fontmake dependencies")
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir()
    trial(args.base.resolve(), root, args.fontmake_python.absolute())
