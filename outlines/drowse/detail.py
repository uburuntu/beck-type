"""Test the low-resolution eyelid warning against independent FreeType images."""

import io
import json
import shutil
import sys
from pathlib import Path

import freetype as ft
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from replay import call, drawings

SIZES = [16, 24, 32, 48]
TEXT = ["MOTH AT NOON", "КОМНАТА 18", "МАТЧ 08:45", "HOT OAT", "ТИХО ТАМ"]


def raster(face, character, size, phase):
    face.set_pixel_sizes(0, size)
    face.set_transform(ft.Matrix(65536, 0, 0, 65536), ft.Vector(16 * phase, 0))
    face.load_char(
        character, ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP
    )
    g = face.glyph
    bitmap = g.bitmap
    data = bitmap.buffer
    return {
        (g.bitmap_left + x, y - g.bitmap_top): data[y * bitmap.pitch + x]
        for y in range(bitmap.rows)
        for x in range(bitmap.width)
    }


def without(path, c, number):
    # Rebuild a control TTF without exactly one white cut. In FreeType the
    # pixel difference isolates that eye, including in a fractional origin.
    with TTFont(path) as f:
        name = f.getBestCmap()[ord(c)]
        outlines = f["glyf"]
        pen = RecordingPen()
        outlines[name].draw(pen, outlines)
        rebuilt = TTGlyphPen(None)
        index = 0
        for op, args in pen.value:
            if op == "moveTo":
                index += 1
            if index != number:
                getattr(rebuilt, op)(*args)
        outlines[name] = rebuilt.glyph()
        stream = io.BytesIO()
        f.save(stream)
        return ft.Face.from_bytes(stream.getvalue())


def compare(path, report, *, variable=None, coordinate=None):
    # Controls always come from the matching static master. Removing a
    # contour from a variable glyph would invalidate its point deltas.
    full = ft.Face(str(variable or path))
    if variable:
        full.set_var_design_coords([coordinate])
    results = {}
    for size in SIZES:
        results[size] = {"glyphry": 0, "freetype": 0, "different": 0, "total": 0}
    for row in report["rows"]:
        c = row["group"][0]
        eyes = [
            d for d in row["details"] if d["kind"] == "counter" and d["area"] < 6000
        ]
        assert len(eyes) == 2, (c, eyes)
        for eye in eyes:
            control = without(path, c, eye["contour"])
            for size in SIZES:
                for phase in range(4):
                    a = raster(full, c, size, phase)
                    b = raster(control, c, size, phase)
                    peak = max(b[xy] - a.get(xy, 0) for xy in b)
                    misses = eye["sizes"][str(size)]["pixels"][phase] == 0
                    r = results[size]
                    r["glyphry"] += misses
                    r["freetype"] += peak < 128
                    r["different"] += misses != (peak < 128)
                    r["total"] += 1
    return results


def replay(src, root):
    root.mkdir()
    work = root / "work"
    shutil.copytree(src, work)
    old = work / "art/sheet.svg"
    font = work / "Drowse.ttf"
    before = drawings(font)
    args = ["--letters", "AHMOT", "--sizes", ",".join(map(str, SIZES))]
    initial = call("detail", work, *args, "--proof", root / "before.png")
    counts = compare(font, initial)
    print("before", counts, flush=True)
    svg = root / "deeper.svg"
    svg.write_text(
        old.read_text().replace(
            "M-58 -6Q-39 13 -20 -6 M20 -6Q39 13 58 -6",
            "M-62 -6Q-46 13 -30 -6 M30 -6Q46 13 62 -6",
        )
    )
    short = root / "short.json"
    short.write_text(json.dumps(TEXT[:2]))
    sweep = root / "sweep"
    result = call(
        "sweep",
        work,
        sweep,
        "--sheet",
        svg,
        "--from",
        old,
        "--part",
        "nap",
        "--attribute",
        "stroke-width",
        "--values",
        "20,25,32,38,44,50",
        "--samples",
        short,
        "--sizes",
        "24,64",
    )
    assert result["available"] == 5
    choices = result["choices"]
    assert [
        row["missed_after"]["24"] for row in choices if row["status"] == "candidate"
    ] == [30, 16, 2, 0, 0]
    assert (
        choices[4]["status"] == "rejected" and choices[4]["issues"][0]["group"] == "MМ"
    )
    assert not (sweep / "04.json").exists()
    assert not (sweep / "04.svg").exists()
    patch = sweep / choices[5]["patch"]
    assert (sweep / "05.svg").read_text() == svg.read_text().replace(
        'stroke-width="20"', 'stroke-width="44"'
    )
    result = call(
        "detail", work, "--review", patch, *args, "--proof", root / "after.png"
    )
    samples = root / "words.json"
    samples.write_text(json.dumps(TEXT))
    call(
        "sketch",
        work,
        "--review",
        patch,
        "--samples",
        samples,
        "--sizes",
        "24,48,92",
        "--hide",
        "nap",
        "--proof",
        root / "reading.png",
    )
    assert drawings(font) == before
    assert (
        call("apply", work, patch)["sha256"] == result["sha256"] == choices[5]["sha256"]
    )
    assert "conflict" in call("apply", work, sweep / "06.json", status=1)["error"]
    after = drawings(font)
    assert set(before) == set(after)
    assert all(before[c][0] == after[c][0] for c in before)
    assert {c for c in before if before[c] != after[c]} == set("AHMOTАНМОТ")
    revised = compare(font, result)
    print("after", revised)
    (root / "measure.json").write_text(
        json.dumps({"before": counts, "after": revised}, indent=2)
    )
    for engine in ["glyphry", "freetype"]:
        assert revised[24][engine] < counts[24][engine]
        assert revised[48][engine] == 0
    print("FreeType", ft.version())


if __name__ == "__main__":
    replay(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
    )
