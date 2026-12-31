"""Rebuild and revise clean copies with the CLI. Run after cargo build --locked."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--binary", type=Path, default=ROOT.parent / "target/debug/glyphry")
parser.add_argument("--save", action="store_true", help="refresh the revised proof font")
args = parser.parse_args()


def run(*command, error=None):
    result = subprocess.run([args.binary.resolve(), *command], capture_output=True)
    if error:
        assert result.returncode == 1 and error in json.loads(result.stderr)["error"], result
        return
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def drawings(path):
    font = TTFont(path)
    glyphs = font.getGlyphSet()
    values = {}
    for cp, name in font.getBestCmap().items():
        pen = RecordingPen()
        glyphs[name].draw(pen)
        values[chr(cp)] = (font["hmtx"][name], pen.value)
    return values


with TemporaryDirectory() as tmp:
    for kind in ("port", "pip"):
        project = Path(tmp) / kind
        shutil.copytree(ROOT / kind, project, ignore=shutil.ignore_patterns("P*.ttf", "revised.ttf"))
        report = run("build", project)
        font = project / report["file"]
        assert font.read_bytes() == (ROOT / kind / font.name).read_bytes()
        for name in ["Алёна", "Але\u0308на", "Олег и Паша", "Ёжик", "Jules"]:
            assert not run("inspect", font, name)["shaped_missing"]
        assert run("inspect", font, "Әлия")["shaped_missing"]
        print(kind, report)
        notice = project / "OFL.txt"
        notice.rename(project / "hidden")
        run("build", project, error="OFL.txt")
        assert font.read_bytes() == (ROOT / kind / font.name).read_bytes()
        (project / "hidden").rename(notice)

    patch = project / "zero.patch"
    patch.write_text(json.dumps(run("propose", project, "0", project / "alt.json")))
    source = project / "art.json"
    art = json.loads(source.read_text())
    art["!"][10:12] = [".##", ".##"]
    source.write_text(json.dumps(art))
    run("build", project)
    baseline = drawings(font)
    assert baseline["!"] != drawings(ROOT / "pip" / font.name)["!"]
    result = run("apply", project, patch)
    revised = drawings(font)
    assert baseline.keys() == revised.keys()
    assert [k for k in baseline if baseline[k] != revised[k]] == ["0"]
    assert baseline["0"][0] == revised["0"][0]
    good = source.read_bytes(), font.read_bytes()
    run("apply", project, patch, error="conflict")
    assert good == (source.read_bytes(), font.read_bytes())
    assert run("build", project)["sha256"] == result["sha256"]
    assert good[1] == font.read_bytes()
    expected = ROOT / "pip/revised.ttf"
    if args.save:
        expected.write_bytes(good[1])
    assert good[1] == expected.read_bytes()
    print("revised", result)
