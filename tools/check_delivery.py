"""Compare shipped WOFF2 shaping to the source across the preserved design space.

Run with .venv/bin/python tools/check_delivery.py target/debug/glyphry
Add --browser [PYTHON] to check the same kits with Playwright and Chromium.
"""

import argparse
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import decompress
import uharfbuzz as hb


KEEP = ["tnum", "zero", "cv11"]
RANGES = [[32, 126], [160, 255], [768, 879], [1024, 1279]]
CASES = [
    ("Inter", "vendor/inter/roman.ttf", "100 900", {"layout": "code", "keep_features": KEEP}),
    ("Control", "vendor/inter/roman.ttf", "100 900", {"layout": "code"}),
    ("Inconsolata", "vendor/inconsolata/Inconsolata[wdth,wght].ttf", "200 900", {}),
    ("JetBrains", "meridian/base.ttf", "100 800", {}),
    ("Plex", "vendor/plexmono/IBMPlexMono-Bold.ttf", "700", {}),
]


def locations(source):
    # Include crossed extremes, intermediate instances and the source default.
    axes = source["fvar"].axes if "fvar" in source else []
    choices = []
    for a in axes:
        mid = (a.minValue + a.maxValue) / 2
        choices.append(sorted({a.minValue, a.defaultValue, mid, a.maxValue}))
    for values in product(*choices):
        yield {a.axisTag: v for a, v in zip(axes, values, strict=True)}


def shape(font, text, language="en", **features):
    buf = hb.Buffer()
    buf.add_utf8(text.encode())
    buf.language = language
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    run = []
    for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
        assert g.codepoint, (text, g.cluster)
        # Subsetting can renumber glyphs. Compare their paths and placements.
        pen = RecordingPen()
        font.draw_glyph_with_pen(g.codepoint, pen)
        run.append((g.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset, pen.value))
    return run


def samples(family):
    yield "AV To P\u0308 07:49 -> !=", "en", {}
    yield "São Luz Sa\u0303o Luz", "pt", {}
    yield "O0 1Il", "en", {"zero": 1}
    if family != "Inconsolata":
        yield "Ли\u0301повая Ёлки Е\u0308лки", "ru", {}
    if family == "Inter":
        yield "0123456789", "en", {"tnum": 1}
        yield "a ã a\u0303", "pt", {"cv11": 1}
        yield "Oak 07:49", "en", dict.fromkeys(KEEP, 1)


def check_runs(family, source, delivered, location, runs):
    for font in (source, delivered):
        font.set_variations(location)
    for text, lang, features in runs:
        expected = shape(source, text, lang, **features)
        actual = shape(delivered, text, lang, **features)
        assert actual == expected, (family, location, text, features)

    if family in ("Inter", "Control"):
        # The plain code profile retains zero. Only the requested extras
        # should restore tabular numbers and the single-storey a.
        kept = family == "Inter"
        for char, tag, changes in [("0", "zero", True), ("a", "cv11", kept)]:
            plain = shape(delivered, char)[0][-1]
            alternate = shape(delivered, char, **{tag: 1})[0][-1]
            assert (plain != alternate) == changes, (family, location, tag)
        for options in ({}, {"tnum": 1}):
            widths = {p[1] for p in shape(delivered, "0123456789", **options)}
            assert (len(widths) == 1) == (kept and bool(options)), (family, location, widths)


def check(binary, root, tmp, full, family, path, weight, options):
    data = (root / path).read_bytes()
    notice = (root / path).with_name("OFL.txt").read_bytes()
    (tmp / "base.ttf").write_bytes(data)
    (tmp / "OFL.txt").write_bytes(notice)
    runs = list(samples(family))
    text = " ".join(text for text, _, _ in runs)
    recipe = {
        "family": family,
        "source_sha256": sha256(data).hexdigest(),
        "notice_sha256": sha256(notice).hexdigest(),
        "ranges": RANGES if full else [[32, 126]],
        "include": text,
        "required": text,
        "variations": "preserve",
        **options,
    }
    config = tmp / "recipe.json"
    config.write_text(json.dumps(recipe))
    kit = tmp / family
    # Glyphry runs python3 -I. Use this interpreter's environment for the encoder.
    env = dict(os.environ, PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"])
    report = json.loads(subprocess.check_output([binary, "web", config, kit], env=env))
    css = (kit / "font.css").read_text()
    assert f"font-weight: {weight};" in css, css
    if family == "Inconsolata":
        assert "font-stretch: 50% 200%;" in css, css
    assert "font-feature-settings" not in css and "font-variation-settings" not in css
    if "layout" in recipe:
        expected = {"zero", *recipe.get("keep_features", [])}
        assert set(report["features"]) & set(KEEP) == expected, report

    sfnt = BytesIO()
    decompress(kit / "font.woff2", sfnt)
    source = hb.Font(hb.Face(data))
    delivered = hb.Font(hb.Face(sfnt.getvalue()))
    count = 0
    with TTFont(BytesIO(data)) as face, TTFont(kit / "font.woff2") as web:
        axes = face["fvar"].axes if "fvar" in face else []
        assert report["variations"] == "preserve"
        assert report["axes"] == {
            a.axisTag: dict(
                min=a.minValue, default=a.defaultValue, max=a.maxValue, hidden=bool(a.flags & 1)
            )
            for a in axes
        }
        for key in ("fvar", "avar"):
            if key in face:
                assert web.getTableData(key) == face.getTableData(key)
        for location in locations(face):
            check_runs(family, source, delivered, location, runs)
            count += len(runs)
    if family == "Inter":
        # This design has tnum, but the subset without any digits must lose it.
        missing = tmp / "dropped"
        config.write_text(
            json.dumps(
                dict(recipe, ranges=[[65, 70]], include="", required="A", keep_features=["tnum"])
            )
        )
        failed = subprocess.run([binary, "web", config, missing], env=env, capture_output=True)
        assert failed.returncode == 1 and not failed.stdout and not missing.exists()
        assert "lost feature tnum" in json.loads(failed.stderr)["error"]
    print(f"{family}: {report['bytes']:,} bytes, {count} matching runs", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument(
        "--full", action="store_true", help="expand Latin, marks and Cyrillic ranges"
    )
    parser.add_argument(
        "--browser",
        nargs="?",
        const="python3",
        metavar="PYTHON",
        help="also check CSS in Chromium with Playwright (default python3 on PATH)",
    )
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        for case in CASES:
            check(args.binary.resolve(), args.root, Path(directory), args.full, *case)
        if args.browser:
            script = Path(__file__).with_name("check_delivery_browser.py")
            subprocess.run([args.browser, script, directory], check=True)


if __name__ == "__main__":
    main()
