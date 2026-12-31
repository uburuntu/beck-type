"""Follow the two slashed-zero edits in a static JetBrains Mono Regular."""

import argparse
import json
import subprocess
from pathlib import Path

from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

MERIDIAN = Path(__file__).resolve().parents[1]
SAMPLE = "O0О 0123456789 ∞"
# Replace only the dot. The two enclosing contours come from the artist's
# reopened SVG at each visit, including fractional quadratic joins.
SLASHES = (
    "M211,755 L317,523 Q333,487 369,503 Q405,519 389,555 L283,787 Q267,823 231,807 Q195,791 211,755 Z",
    "M218,739 L308,541 Q324,505 360,521 Q396,537 380,573 L290,771 Q274,807 238,791 Q202,775 218,739 Z",
)


def zero(tt):
    glyphs = tt.getGlyphSet()
    pen = RecordingPen()
    glyphs[tt.getBestCmap()[ord("0")]].draw(pen)
    contours = []
    for op, points in pen.value:
        if op == "moveTo":
            contours.append([])
        if op == "qCurveTo":
            contours[-1].extend(("quad", *pair) for pair in decomposeQuadraticSegment(points))
        else:
            contours[-1].append((op, *points))
    return contours


def run(*args):
    return json.loads(subprocess.check_output(["glyphry", *args]))


def replay(out):
    out.mkdir()
    source = out / "Regular.ttf"
    with TTFont(MERIDIAN / "base.ttf", recalcTimestamp=False) as original:
        pin = instantiateVariableFont(original, {"wght": 400})
        pin.recalcTimestamp = False
        pin.save(source)
    notice = MERIDIAN / "OFL.txt"
    (out / "OFL.txt").write_bytes(notice.read_bytes())
    project = out / "June"
    run("init", project, "June Port", "--from", source, notice)
    font = project / "JunePort.ttf"
    run("build", project)
    baseline = out / "baseline.ttf"
    baseline.write_bytes(font.read_bytes())
    opened = out / "zero.svg"
    run("redraw", project, "0", opened)
    run("redraw", project, "∞", out / "infinity.svg")
    expected = out / "expected.json"
    expected.write_text('{"redrawn":["0"]}')
    initial = TTFont(baseline)
    body = zero(initial)[:2]
    assert (
        sum(
            op == "quad" and any(v % 1 for v in points[-1])
            for contour in body
            for op, *points in contour
        )
        == 10
    )

    for i, slash in enumerate(SLASHES, 1):
        outside, dot = opened.read_text().rsplit(" M", 1)
        assert dot.startswith("300,710" if i == 1 else "211,755")
        artwork = out / f"slash-{i}.svg"
        artwork.write_text(outside + " " + slash + '"/>\n</svg>\n')
        patch = out / f"edit-{i}.json"
        patch.write_text(json.dumps(run("propose", project, "0", artwork)))
        run("preview", project, patch, SAMPLE, out / f"proof-{i}.svg")
        trial = out / f"candidate-{i}"
        report = run("preview", project, patch, "--fonts", trial)
        candidate = trial / report["file"]
        assert run("compare", baseline, candidate, expected)["unchanged"] == 1362
        assert run("compare-text", baseline, candidate, SAMPLE)["matches"]
        assert run("apply", project, patch)["sha256"] == report["sha256"]
        opened = out / f"reopened-{i}.svg"
        run("redraw", project, "0", opened)
        assert opened.read_bytes() == artwork.read_bytes()
        run("build", project)
        assert candidate.read_bytes() == font.read_bytes()
        assert (trial / "OFL.txt").read_bytes() == notice.read_bytes()
        with TTFont(font) as result:
            assert zero(result)[:2] == body
            assert len(result["hmtx"].metrics) == 1743
            for table in ("hmtx", "cmap", "GSUB", "GPOS", "GDEF"):
                assert initial.reader[table] == result.reader[table]
        print(f"Pass {i} preserved two contours, ten half-unit joins and all 1,743 metrics.")
    initial.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    replay(parser.parse_args().out)
