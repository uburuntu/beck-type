"""Compare independent stroke expansion with corresponding offsets on one open curve."""

import argparse
import json
from math import dist, hypot
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont


SKELETON = ((105, 360), (400, 350), (110, 660), (325, 640))
SUBDIVISIONS = 8
DRAFT = Path(__file__).with_name("join-controls.svg")
NINE = ET.parse(DRAFT).find(".//{*}g[@data-char='9']/{*}path").attrib["d"]


def offset(t, radius):
    u = 1 - t
    a, b, c, d = SKELETON
    x, y = (u**3 * p + 3 * u*u*t * q + 3 * u*t*t * r + t**3 * s for p, q, r, s in zip(a, b, c, d))
    vx, vy = (3 * (u*u*(q-p) + 2*u*t*(r-q) + t*t*(s-r)) for p, q, r, s in zip(a, b, c, d))
    speed = hypot(vx, vy)
    return x - radius * vy / speed, y + radius * vx / speed


def fitted_path(width):
    def coords(p):
        return f"{p[0]:.8f} {p[1]:.8f}"

    n = SUBDIVISIONS
    result = []
    for start, steps, radius in [("M", range(2*n + 1), width / 2), ("L", range(2*n, -1, -1), -width / 2)]:
        points = [offset(i / (2*n), radius) for i in steps]
        result.append(start + coords(points[0]))
        for i in range(n):
            a, middle, b = points[2*i:2*i+3]
            control = tuple(2*m - (p + q)/2 for p, m, q in zip(a, middle, b))
            result.append("Q" + coords(control) + " " + coords(b))
    return '<path d="' + " ".join(result) + ' Z"/>'


def draw(width, fitted=False, static=True, arc=True):
    def stroke(path):
        return (f'<path fill="none" stroke="black" stroke-width="{width}" '
                f'stroke-linecap="butt" stroke-linejoin="round" d="{path}"/>')

    start, *rest = SKELETON
    j = "M%d %d C" % start + " ".join("%d %d" % point for point in rest)
    parts = {
        "I": stroke("M215 355V630"),
        "J": fitted_path(width) if fitted else stroke(j),
    }
    if arc:
        parts["C"] = stroke("M100 500 A125 125 0 0 1 350 500")
    if static:
        parts["9"] = stroke(NINE)
    return ('<svg xmlns="http://www.w3.org/2000/svg">' +
            "".join(f'<g data-char="{c}" data-width="450">{body}</g>' for c, body in parts.items()) +
            '</svg>')


def recording(font, char, weight=None):
    glyphs = font.getGlyphSet(location={"wght": weight} if weight is not None else None)
    pen = RecordingPen()
    glyphs[font.getBestCmap()[ord(char)]].draw(pen)
    return pen.value


def sample(record, steps):
    from fontTools.pens.basePen import BasePen

    class Trace(BasePen):
        def __init__(self):
            super().__init__(None)
            self.points = []
        def _moveTo(self, p):
            self.points.append(p)
        def _lineTo(self, b):
            a = self._getCurrentPoint()
            self.points.extend(tuple(x + (y - x)*i/steps for x, y in zip(a, b)) for i in range(1, steps+1))
        def _qCurveToOne(self, b, c):
            a = self._getCurrentPoint()
            for i in range(1, steps+1):
                t = i/steps
                u = 1 - t
                self.points.append(tuple(u*u*x + 2*t*u*y + t*t*z for x, y, z in zip(a, b, c)))
        def _closePath(self):
            self._lineTo(self.points[0])

    trace = Trace()
    for method, args in record:
        getattr(trace, method)(*args)
    return trace.points


def travel(a, b):
    def directed(p, q):
        return max(min(dist(x, y) for y in q) for x in p)
    return max(directed(a, b), directed(b, a))


def area(points):
    edges = [(a, b) for a, b in zip(points, points[1:]) if a != b]

    def side(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])

    for i, (a, b) in enumerate(edges):
        for c, d in edges[i+2:]:
            assert not (side(a, b, c)*side(a, b, d) < 0 and side(c, d, a)*side(c, d, b) < 0)
    return abs(sum(a[0]*b[1] - a[1]*b[0] for a, b in edges)) / 2


def trial(root):
    def run(*args, status=0):
        result = subprocess.run(["glyphry", *args], cwd=root, text=True, capture_output=True)
        assert result.returncode == status, (args, result.stdout[:600], result.stderr)
        return json.loads(result.stdout or result.stderr)

    def build(project, sheet):
        assert run("sketch", project, sheet, "--proof", project + ".png", "--patch", project + ".json")["complete"]
        run("apply", project, project + ".json")

    names = ["light", "heavy"]
    for name, width in zip(names, [38, 58]):
        for suffix, fitted, static, arc in [
            ("", False, True, True), ("-matched", True, True, True),
            ("-arc", True, False, True), ("-axis", True, False, False),
        ]:
            (root / (name + suffix + ".svg")).write_text(draw(width, fitted, static, arc))
        for project in (name, name + "-arc", name + "-axis"):
            run("init", project, "Two Pens", "--outline", "--empty")
            build(project, project + ".svg")

    def diagnose(suffix, status):
        a, b = (name + suffix + ".svg" for name in names)
        return run("masters", "light", "--sheets", a, b, "--proof", f"masters{suffix}.html", status=status)

    original = diagnose("", 1)
    assert {(i["character"], i["stage"]) for i in original["issues"]} == {("9", "structure"), ("J", "structure")}
    matched = diagnose("-matched", 1)
    assert [(i["character"], i["message"]) for i in matched["issues"]] == [("9", "1 vs 2 contours")]
    diagnose("-arc", 0)
    rejected = run("weights", "light-arc", "heavy-arc", "arc-family", status=1)
    assert "wght 700: C U+0043 did not interpolate" in rejected["error"], rejected
    diagnose("-axis", 0)
    run("weights", "light-axis", "heavy-axis", "family")
    checked = []
    with TTFont(root / "family/Variable.ttf") as variable:
        for name, at in zip(names, [400, 700]):
            with TTFont(root / name / "TwoPens.ttf") as independent, TTFont(root / (name + "-axis") / "TwoPens.ttf") as staged:
                assert all(ord(c) not in variable.getBestCmap() for c in "9C")
                for c in "IJ":
                    assert recording(variable, c, at) == recording(staged, c)
                assert recording(staged, "I") == recording(independent, "I")
                before = recording(independent, "J")
                after = recording(staged, "J")
                delta = travel(sample(before, 80), sample(after, 80))
                assert delta < 1, (name, delta)
                counts = [len(f["glyf"][f.getBestCmap()[ord("J")]].coordinates) for f in (independent, staged)]
                checked.append({"weight": at, "expanded_points": counts[0],
                                "matched_points": counts[1], "sampled_offset": round(delta, 3)})
        areas = [area(sample(recording(variable, "J", w), 8)) for w in range(400, 701, 25)]
        assert all(a < b for a, b in zip(areas, areas[1:])), areas
    return {"endpoints": checked, "sampled_weights": len(areas), "static_only": "9C"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory for the private replay")
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir()
    print(json.dumps(trial(root)))
