"""Compare Glyphry inspect to explicit single-face HarfBuzz runs on synthetic labels.

Run with .venv/bin/python tools/check_layout.py target/debug/glyphry
Add --dejavu /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf for Arabic and Hebrew.
"""

import argparse
from itertools import pairwise
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

import uharfbuzz as hb


def cases(root, dejavu):
    # Logical chunks, script and shaping direction. The index tuple specifies
    # visual order by hand, cross-checked against ICU 76. Never reverse text.
    inter = root / "vendor/inter/roman.ttf"
    sans = root / "vendor/ss3/roman.ttf"
    mono = root / "meridian/base.ttf"
    yield inter, [("Мира ", "Cyrl", "ltr"), ("Bọ\u0301lá", "Latn", "ltr")], (0, 1), {}
    yield inter, [("Повтор ", "Cyrl", "ltr"), ("Mā\u0301ra", "Latn", "ltr")], (0, 1), {}
    yield sans, [("Route ", "Latn", "ltr"), ("Ελλάδα", "Grek", "ltr")], (0, 1), {}
    yield sans, [("Киев ", "Cyrl", "ltr"), ("office AV", "Latn", "ltr")], (0, 1), {}
    name = [("Player ", "Latn", "ltr"), ("Љуба", "Cyrl", "ltr")]
    yield sans, name, (0, 1), {}
    yield sans, name, (0, 1), {"language": "sr", "direction": "auto"}
    yield (
        mono,
        [("Łódź ", "Latn", "ltr"), ("Αθήνα ", "Grek", "ltr"), ("Йе\u0308", "Cyrl", "ltr")],
        (0, 1, 2),
        {},
    )
    # Exercise mirroring, scoring and isolate controls without a system font.
    yield (
        inter,
        [
            ("Rank \u2067", "Latn", "ltr"),
            ("(", "Latn", "rtl"),
            ("AV", "Latn", "ltr"),
            (") ", "Latn", "rtl"),
            ("99", "Latn", "ltr"),
            ("\u2069 123", "Latn", "ltr"),
        ],
        (0, 4, 3, 2, 1, 5),
        {},
    )
    yield (
        inter,
        [
            ("(", "Latn", "rtl"),
            ("Mira", "Latn", "ltr"),
            (") ", "Latn", "rtl"),
            ("17", "Latn", "ltr"),
        ],
        (3, 2, 1, 0),
        {"direction": "rtl"},
    )
    if not dejavu:
        return
    yield dejavu, [("Киев ", "Cyrl", "ltr"), ("office AV", "Latn", "ltr")], (0, 1), {}
    yield dejavu, [("سلام ", "Arab", "rtl"), ("12:34", "Arab", "ltr")], (1, 0), {}
    yield (
        dejavu,
        [("Score ", "Latn", "ltr"), ("سلام ", "Arab", "rtl"), ("123", "Arab", "ltr")],
        (0, 2, 1),
        {},
    )
    yield (
        dejavu,
        [("Score", "Latn", "ltr"), (" سلام ", "Arab", "rtl"), ("123", "Arab", "ltr")],
        (2, 1, 0),
        {"direction": "rtl"},
    )
    yield dejavu, [("מקום ", "Hebr", "rtl"), ("A-17", "Latn", "ltr")], (1, 0), {}
    yield dejavu, [("מקום", "Hebr", "rtl"), (" A-17", "Latn", "ltr")], (0, 1), {"direction": "ltr"}
    yield (
        dejavu,
        [("נעמי (", "Hebr", "rtl"), ("123", "Hebr", "ltr"), (")", "Hebr", "rtl")],
        (2, 1, 0),
        {},
    )
    yield (
        dejavu,
        [
            ("Rank \u2067", "Latn", "ltr"),
            ("سلام ", "Arab", "rtl"),
            ("99", "Arab", "ltr"),
            ("\u2069 123", "Latn", "ltr"),
        ],
        (0, 2, 1, 3),
        {},
    )
    yield (
        dejavu,
        [
            ("שלום \u2066", "Hebr", "rtl"),
            ("AV 41", "Latn", "ltr"),
            ("\u2069 ", "Hebr", "rtl"),
            ("82", "Hebr", "ltr"),
        ],
        (3, 2, 1, 0),
        {},
    )
    # Two scripts share one odd embedding level. Shape the spans in visual order.
    yield dejavu, [("שלום ", "Hebr", "rtl"), ("سلام", "Arab", "rtl")], (1, 0), {}


def reference(path, runs, visual, options):
    font = hb.Font(hb.Face(path.read_bytes()))
    parts = [part.encode() for part, _, _ in runs]
    text = b"".join(parts)
    if sorted(visual) != list(range(len(parts))):
        raise ValueError("Invalid visual order")
    expected = []
    pen = 0
    for i in visual:
        buf = hb.Buffer()
        # Supply context and absolute UTF-8 clusters, even for reordered runs.
        start = sum(map(len, parts[:i]))
        buf.add_utf8(text, start, len(parts[i]))
        buf.script, buf.direction = runs[i][1:]
        if "language" in options:
            buf.language = options["language"]
        hb.shape(font, buf)
        # Logical neighbors define cluster ends. Visual neighbors may be earlier,
        # share a cluster, or even come from a different embedding level.
        infos = buf.glyph_infos
        starts = sorted({g.cluster for g in infos})
        ends = dict(pairwise([*starts, start + len(parts[i])]))
        for g, p in zip(infos, buf.glyph_positions, strict=True):
            expected.append(
                (
                    g.codepoint,
                    g.cluster,
                    ends[g.cluster],
                    p.x_advance,
                    p.x_offset,
                    p.y_offset,
                    pen + p.x_offset,
                )
            )
            pen += p.x_advance
    return text.decode(), expected


def proof(binary, path, text, flags, directory):
    svg = directory / "label.svg"
    data = json.loads(subprocess.check_output([binary, "proof", path, text, svg, *flags]))
    return data, ET.parse(svg)


def check_paths(binary, path, text, flags, report, svg):
    drawing = json.loads(subprocess.check_output([binary, "paths", path, text, *flags]))
    paths = drawing.pop("paths")
    assert drawing == report
    assert paths.keys() == {str(g["id"]) for g in report["glyphs"]}
    for g, element in zip(report["glyphs"], svg.iterfind(".//{*}path"), strict=True):
        d = paths[str(g["id"])]
        assert (d is None) == (not g.get("ink"))
        assert (d or "") == element.get("d")


def check_ink_and_ranges(label, report, font, paths):
    # Check the actual origin in the SVG, not just the placement in JSON.
    transforms = [path.attrib["transform"] for path in paths.iterfind(".//{*}path")]
    assert transforms == [f"translate({g['x']} {g['y_offset']})" for g in report["glyphs"]]
    ranges = sorted(run["bytes"] for run in report["runs"])
    assert ranges[0][0] == 0 and ranges[-1][1] == len(label.encode())
    assert all(left[1] == right[0] for left, right in pairwise(ranges))
    current = 0
    for run in report["runs"]:
        assert run["direction"] == ("ltr", "rtl")[run["level"] % 2]
        left, right = run["bytes"]
        assert left in report["grapheme_bytes"] and right in report["grapheme_bytes"]
        start, end = run["glyphs"]
        assert current == start
        current = end
        for g in report["glyphs"][start:end]:
            assert left <= g["byte"] < g["byte_end"] <= right
            box = font.get_glyph_extents(g["id"])
            if box and box.height:
                x = g["x"] + box.x_bearing
                y = g["y_offset"] + box.y_bearing
                assert g["ink"] == [x, y + box.height, x + box.width, y], (label, g)
    assert current == len(report["glyphs"])


def blank_outline_control(binary, root):
    # Simulate a visible glyph whose cmap entry and advance survive while
    # its outline is unavailable. Spaces and joiners must remain quiet.
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        path = folder / "empty.ttf"
        with TTFont(root / "arcade/pip/revised.ttf", recalcTimestamp=False) as face:
            face["glyf"][face.getBestCmap()[ord("A")]] = Glyph()
            face.save(path)
        report, svg = proof(binary, path, "A \u200d", [], folder)
        assert not report["shaped_missing"] and report["unrendered"] == [0], report
        bad = subprocess.run([binary, "paths", path, "A \u200d"], capture_output=True)
        assert bad.returncode == 1 and not bad.stdout and "outlines" in json.loads(bad.stderr)["error"]
        assert [r.get("stroke") for r in svg.iterfind(".//{*}rect[@stroke]")] == ["#ed8810"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--dejavu", type=Path)
    args = parser.parse_args()
    fields = ("id", "byte", "byte_end", "advance", "x_offset", "y_offset", "x")
    for n, case in enumerate(cases(args.root, args.dejavu), 1):
        path, _, _, options = case
        text, expected = reference(*case)
        flags = [word for key, value in options.items() for word in ("--" + key, value)]
        report = json.loads(
            subprocess.check_output([args.binary.resolve(), "inspect", path, text, *flags])
        )
        with TemporaryDirectory() as directory:
            rendered, svg = proof(args.binary.resolve(), path, text, flags, Path(directory))
            assert rendered == report and not report["unrendered"]
            check_paths(args.binary.resolve(), path, text, flags, report, svg)
            check_ink_and_ranges(text, report, hb.Font(hb.Face(path.read_bytes())), svg)
        actual = [tuple(g[key] for key in fields) for g in report["glyphs"]]
        if expected != actual or report["shaped_missing"] or any(g[0] == 0 for g in expected):
            raise AssertionError(f"{path} {text!r} {flags}\nHarfBuzz {expected}\nGlyphry {actual}")
    blank_outline_control(args.binary.resolve(), args.root)
    print(f"Matched HarfBuzz {hb.version_string()} on {n} synthetic labels")


if __name__ == "__main__":
    main()
