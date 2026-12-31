"""Compare the grouped originals and hand-prepared Orbit Ticket at both stages."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile, copytree
import subprocess
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent / "fonts"
STROKES = {"u0418.svg", "u25C6.svg"}


class Ink(BasePen):
    """Compare every directed segment regardless of the contour starting point.

    BasePen expands implied quadratic midpoints. Ignore repeated line points
    and include the closing edge even when it was implicit.
    """

    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.contours = []

    def _moveTo(self, p):
        self.first = p
        self.edges = []

    def _lineTo(self, p):
        if p != self._getCurrentPoint():
            self.edges.append((self._getCurrentPoint(), p))

    def _qCurveToOne(self, c, p):
        self.edges.append((self._getCurrentPoint(), c, p))

    def _closePath(self):
        self._lineTo(self.first)
        n = self.edges
        self.contours.append(min(n[i:] + n[:i] for i in range(len(n))))


def mapped(path):
    with TTFont(path) as font:
        glyphs = font.getGlyphSet()
        data = {}
        for c, name in font.getBestCmap().items():
            glyph = glyphs[name]
            pen = Ink(glyphs)
            glyph.draw(pen)
            data[chr(c)] = glyph.width, glyph.lsb, sorted(pen.contours)
        return data


def replay(cli, temp, inkscape):
    def call(*args):
        return json.loads(subprocess.check_output([cli, *args]))

    def prepare(project, group, dest, expand=False):
        inputs = sorted((HERE / group).glob("*.svg"))
        if not inkscape:
            # Use the illustrator's prepared copies for two live strokes.
            inputs = [PROJECT / "art" / f.name if f.name in STROKES else f for f in inputs]
        report = call("prepare", project, dest, *inputs, *(["--inkscape"] if expand else []))
        for path in inputs:
            record = report["files"][path.name]
            if (
                record["source_sha256"] != sha256(path.read_bytes()).hexdigest()
                or record["sha256"] != sha256((dest / path.name).read_bytes()).hexdigest()
                or record["expanded_strokes"] != (expand and path.name in STROKES)
            ):
                raise SystemExit(f"Preparation report mismatch for {path.name}")

    hand = temp / "hand"
    copytree(PROJECT, hand)
    auto = temp / "auto"
    auto.mkdir()
    for name in ["RIGHTS.txt", "project.json", "outline.json"]:
        copyfile(PROJECT / name, auto / name)
    prepare(auto, "originals", auto / "art", inkscape)
    changes = temp / "updates"
    prepare(auto, "updates", changes)

    def compare():
        def build(folder):
            return mapped(folder / call("build", folder)["file"])

        a, b = build(hand), build(auto)
        if len(a) != 25 or a != b:
            diff = [c for c in set(a) | set(b) if a.get(c) != b.get(c)]
            raise SystemExit(f"Unexpected shapes or metrics in {diff}")

    compare()
    for project, letter, zero in [
        (hand, HERE.parent / "split.svg", HERE.parent / "diamond.svg"),
        (auto, changes / "u004F.svg", changes / "u0030.svg"),
    ]:
        patch = temp / f"{project.name}.patch"
        patch.write_text(json.dumps(call("propose", project, "OО", letter, "0", zero)))
        after = call("apply", project, patch)
        if after["protected"] != 22 or after["targets"] != ["0", "O", "О"]:
            raise SystemExit("Unexpected change set")
    compare()
    print("All 25 mappings agree on advances, bearings and directed segments in both exports.")
    print(
        "Expanded both live strokes with Inkscape."
        if inkscape
        else "Used hand-prepared copies for И and ◆."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=HERE.parents[2] / "target/debug/glyphry")
    parser.add_argument(
        "--inkscape", action="store_true", help="expand both original strokes using local Inkscape"
    )
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        replay(args.binary, Path(tmp), args.inkscape)
