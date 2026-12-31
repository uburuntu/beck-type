"""Compare Glyphry inspection and SVG drawings with HarfBuzz and FontTools.

Run with .venv/bin/python tools/check_opentype.py target/debug/glyphry
"""

import argparse
from itertools import pairwise
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
import uharfbuzz as hb

from check_layout import check_paths


def cases(root):
    inter = root / "vendor/inter/roman.ttf"
    mono = root / "meridian/base.ttf"
    sans = root / "vendor/ss3/roman.ttf"
    wide = root / "vendor/inconsolata/Inconsolata[wdth,wght].ttf"
    # Same pair and attached mark, with kerning on and off. Reverse axis order.
    yield inter, "AV Ā\u0301 10", {"opsz": 20.5, "wght": 637.25}, {"tnum": 1}, None
    yield inter, "AV Ā\u0301 10", {"wght": 637.25, "opsz": 20.5}, {"tnum": 1, "kern": 0}, None
    yield inter, "Tó G\u0303 14", {"wght": 100, "opsz": 32}, {"cv01": 1, "cv02": 1}, None
    yield wide, "P\u0308 012", {"wdth": 80.125, "wght": 625.5}, {"zero": 1}, None
    yield mono, "FM 90.0 != -> <=>", {"wght": 600}, {"zero": 1}, None
    yield mono, "FM 90.0 != -> <=>", {"wght": 600}, {"zero": 0, "calt": 0}, None
    yield mono, "M01", {"wght": 650.75}, {"aalt": 2}, None
    yield sans, "Љуба 17", {"wght": 637.25}, {"onum": 1}, "sr"
    yield sans, "office 90", {"wght": 900}, {"liga": 0, "onum": 1}, None


def commands(d):
    pen = RecordingPen()
    parse_path(d, pen)
    return pen.value


def check_drawing(node, glyph, x, y):
    assert node.get("transform") == f"translate({x} {y})"
    # Expand implicit quadratic points, components and contour closures on both sides.
    pen = SVGPathPen(glyph.glyphSet)
    glyph.draw(pen)
    actual, expected = commands(node.attrib["d"]), commands(pen.getCommands())
    for (op, pts), (want, refs) in zip(actual, expected, strict=True):
        assert op == want, (glyph.name, op, want)
        for point, ref in zip(pts, refs, strict=True):
            # Small F2DOT14 quantization differences between the engines are benign.
            assert max(abs(a - b) for a, b in zip(point, ref)) < 0.03, (glyph.name, point, ref)


def check_settings(face, font, report, axes, features):
    declared = {
        f.FeatureTag
        for table in ("GSUB", "GPOS")
        for f in face[table].table.FeatureList.FeatureRecord
    }
    assert set(report["available_features"]) == declared
    assert report["features"] == features
    assert set(report["axes"]) == {a.axisTag for a in face["fvar"].axes}
    for axis, norm in zip(face["fvar"].axes, font.get_var_coords_normalized(), strict=True):
        a = report["axes"][axis.axisTag]
        assert (a["min"], a["default"], a["max"]) == (
            axis.minValue,
            axis.defaultValue,
            axis.maxValue,
        )
        assert a["value"] == axes.get(axis.axisTag, axis.defaultValue)
        assert a["hidden"] == bool(axis.flags & 1)
        assert a["normalized"] == norm * 16384, (axis.axisTag, a, norm)


def proof(binary, path, text, flags):
    with TemporaryDirectory() as directory:
        dest = Path(directory) / "proof.svg"
        out = subprocess.check_output([binary, "proof", path, text, dest, *flags])
        return json.loads(out), ET.parse(dest)


def check(binary, path, text, axes, features, language):
    flags = []
    for kind, values in (("--axis", axes), ("--feature", features)):
        for tag, value in values.items():
            flags.extend([kind, f"{tag}={value}"])
    if language:
        flags.extend(["--language", language])
    report = json.loads(subprocess.check_output([binary, "inspect", path, text, *flags]))
    rendered, svg = proof(binary, path, text, flags)
    assert rendered == report and not svg.findall(".//{*}rect[@stroke]")
    check_paths(binary, path, text, flags, report, svg)
    nodes = svg.findall(".//{*}path")
    assert not report["shaped_missing"] and not report["unrendered"]
    assert report["language"] == language
    font = hb.Font(hb.Face(path.read_bytes()))
    font.set_variations(axes)
    buf = hb.Buffer()
    buf.add_utf8(text.encode())
    buf.guess_segment_properties()
    if language:
        buf.language = language
    hb.shape(font, buf, features)
    starts = sorted({g.cluster for g in buf.glyph_infos})
    ends = dict(pairwise([*starts, len(text.encode())]))
    fields = ("id", "byte", "byte_end", "advance", "x_offset", "y_offset", "x")
    with TTFont(path) as face:
        check_settings(face, font, report, axes, features)
        # JetBrains Mono inserts unencoded SPC placeholders before the operator.
        blanks = [
            i for i, g in enumerate(buf.glyph_infos) if face.getGlyphName(g.codepoint) == "SPC"
        ]
        assert report.get("covered_blanks", []) == blanks, (text, report)
        drawing = face.getGlyphSet(location=axes)
        pen_x = 0
        for g, p, row, node in zip(
            buf.glyph_infos, buf.glyph_positions, report["glyphs"], nodes, strict=True
        ):
            x, y = pen_x + p.x_offset, p.y_offset
            expected = (g.codepoint, g.cluster, ends[g.cluster], p.x_advance, p.x_offset, y, x)
            actual = tuple(row[k] for k in fields)
            assert actual == expected, (text, flags, actual, expected)
            check_drawing(node, drawing[face.getGlyphName(g.codepoint)], x, y)
            box = font.get_glyph_extents(g.codepoint)
            if box and box.height:
                left, top = x + box.x_bearing, y + box.y_bearing
                ink = (left, top + box.height, left + box.width, top)
                # HarfBuzz rounds, ttf-parser truncates interpolated bounds.
                assert all(abs(a - b) <= 1 for a, b in zip(row["ink"], ink, strict=True)), row
            else:
                assert not row.get("ink"), row
            pen_x += p.x_advance


def hidden_control(binary, mono):
    # The fvar HIDDEN_AXIS bit must survive inspection and explicit selection.
    with TemporaryDirectory() as directory:
        path = Path(directory) / "hidden.ttf"
        with TTFont(mono, recalcTimestamp=False) as face:
            face["fvar"].axes[0].flags |= 1
            face.save(path)
        check(binary, path, "FM 0", {"wght": 600}, {"zero": 1}, None)


def blank_controls(binary, mono):
    # Both corruptions keep the same empty leading glyph as a valid arrow.
    # One maps it directly. The other removes the overhanging substitution.
    flags = ["--axis", "wght=600"]
    arrow, _ = proof(binary, mono, "->", flags)
    assert arrow["covered_blanks"] == [0] and not arrow["unrendered"]
    with TemporaryDirectory() as directory:
        for direct in (True, False):
            path = Path(directory) / "edited.ttf"
            with TTFont(mono, recalcTimestamp=False) as face:
                if direct:
                    for table in face["cmap"].tables:
                        if table.isUnicode():
                            table.cmap[0xE000] = "SPC"
                else:
                    for lookup in face["GSUB"].table.LookupList.Lookup:
                        for table in lookup.SubTable:
                            if (
                                getattr(table, "mapping", {}).get("greater")
                                == "hyphen_greater.liga"
                            ):
                                table.mapping["greater"] = "zero.zero"
                face.save(path)
            report, svg = proof(binary, path, "->", flags)
            assert report["unrendered"] == [0] and not report.get("covered_blanks")
            assert report["glyphs"][0] == arrow["glyphs"][0]
            assert (report["glyphs"] == arrow["glyphs"]) == direct
            assert [r.get("stroke") for r in svg.findall(".//{*}rect[@stroke]")] == ["#ed8810"]


def sweep(binary, root):
    """Compare complete shaped runs across intermediate and extreme coordinates."""
    from string import ascii_letters, digits

    letters = ascii_letters + digits + "AVATAR To Ta Va Wo Ty WA VA XY K̇ Ā́ P̈"
    matrix = [
        (
            "vendor/inter/roman.ttf",
            letters,
            [
                dict(wght=w, opsz=o)
                for w in [500, 600, 625.5, 637.25, 650, 700, 712.5, 750, 777, 800]
                for o in (14, 20.5, 23, 28, 32)
            ],
        ),
        ("meridian/base.ttf", "FM 90.0 -> != >= Ā́ ọ́ Ź", [dict(wght=w) for w in range(100, 801, 5)]),
        ("vendor/ss3/roman.ttf", letters, [dict(wght=w) for w in range(200, 901, 5)]),
        (
            "vendor/inconsolata/Inconsolata[wdth,wght].ttf",
            "AVATAR 019",
            [dict(wght=625.5, wdth=50 + i / 8) for i in range(0, 1201, 5)],
        ),
    ]
    labels = glyphs = 0
    for relative, text, instances in matrix:
        path = root / relative
        font = hb.Font(hb.Face(path.read_bytes()))
        with TTFont(path) as source:
            tags = [axis.axisTag for axis in source["fvar"].axes]
        for location in instances:
            args = [binary, "inspect", path, text]
            for key, value in location.items():
                args.extend(["--axis", f"{key}={value}"])
            report = json.loads(subprocess.check_output(args))
            font.set_variations(location)
            coords = font.get_var_coords_normalized()
            for tag, norm in zip(tags, coords, strict=True):
                assert report["axes"][tag]["normalized"] == norm * 16384, (relative, location, tag)
            buf = hb.Buffer()
            buf.add_utf8(text.encode())
            buf.guess_segment_properties()
            hb.shape(font, buf)
            for g, p, r in zip(buf.glyph_infos, buf.glyph_positions, report["glyphs"], strict=True):
                actual = tuple(r[t] for t in ("id", "byte", "advance", "x_offset", "y_offset"))
                expected = (g.codepoint, g.cluster, p.x_advance, p.x_offset, p.y_offset)
                assert actual == expected, (relative, location, actual, expected)
                glyphs += 1
            labels += 1
        print(f"{path.parent.name}: {len(instances)} selections", flush=True)
    print(f"{labels} selections and {glyphs:,} glyphs matched.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--sweep", action="store_true", help="also compare 573 selections")
    args = parser.parse_args()
    for n, case in enumerate(cases(args.root), 1):
        check(args.binary.resolve(), *case)
    if args.sweep:
        sweep(args.binary.resolve(), args.root)
    hidden_control(args.binary.resolve(), args.root / "meridian/base.ttf")
    blank_controls(args.binary.resolve(), args.root / "meridian/base.ttf")
    print(
        f"Matched HarfBuzz {hb.version_string()} and FontTools on {n} OpenType proofs and three controls"
    )


if __name__ == "__main__":
    main()
