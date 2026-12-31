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
    hand = Path(tmp) / "hand.ttf"
    shutil.copyfile(font, hand)
    result = run("apply", project, patch)
    expected_edits = Path(tmp) / "allow.json"
    expected_edits.write_text('{"redrawn":["0"]}')
    assert run("compare", hand, font, expected_edits)["matches"]
    damaged = Path(tmp) / "damaged.ttf"
    with TTFont(font) as broken:
        a = broken.getBestCmap()[ord("A")]
        width, bearing = broken["hmtx"][a]
        broken["hmtx"][a] = width + 1, bearing
        for table in broken["cmap"].tables:
            table.cmap.pop(ord("Щ"), None)
        broken.save(damaged)
    rejection = subprocess.run([args.binary.resolve(), "compare", hand, damaged, expected_edits],
                               capture_output=True)
    assert rejection.returncode == 1
    damage = json.loads(rejection.stdout)
    assert not damage["matches"] and damage["changes"] == {
        "added": [], "removed": ["Щ"], "redrawn": ["0"], "metrics": ["A"]
    }
    assert run("compare", font, ROOT / "pip/PipOrchard.ttf")["changes"]["redrawn"] == ["!", "0"]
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

    # Detect a dependency edit rather than silently changing a Cyrillic neighbor.
    art = json.loads(source.read_text())
    linked = next(k for k, v in art.items() if v == "O")
    drawing = project / "local.json"
    drawing.write_text(json.dumps(art["O"]))
    alias_patch = run("propose", project, linked, drawing)
    donor = art["O"]
    donor[3] = "#" + donor[3][1:]
    drawing.write_text(json.dumps(donor))
    patch.write_text(json.dumps(run("propose", project, "O", drawing)))
    run("apply", project, patch, error="linked")
    assert good == (source.read_bytes(), font.read_bytes())
    source.write_text(json.dumps(art))
    patch.write_text(json.dumps(alias_patch))
    run("apply", project, patch, error="conflict")

    # Exercise a blank project, conditional creation, duplicate rejection and proof.
    blank = Path(tmp) / "new"
    run("init", blank, "Beacon")
    run("init", blank, "Beacon", error="new directory")
    drawing.write_text(json.dumps(art["0"]))
    patch.write_text(json.dumps(run("propose", blank, "0", drawing)))
    run("apply", blank, patch)
    run("apply", blank, patch, error="conflict")
    svg = blank / "sample.svg"
    run("proof", blank / "Beacon.ttf", "0X", svg)
    assert "#fa583e" in svg.read_text()
    run("proof", blank / "Beacon.ttf", "0X", svg, error="new SVG")
    (blank / "art.json").write_text('{"0":"1","0":"2"}')
    run("build", blank, error="unique")
    jetty = Path(tmp) / "jetty"
    shutil.copytree(ROOT / "jetty", jetty, ignore=shutil.ignore_patterns("*.ttf", "*.svg"))
    run("build", jetty)
    timer = jetty / "JettySignal.ttf"
    assert timer.read_bytes() == (ROOT / "jetty" / timer.name).read_bytes()
    proof = jetty / "jetty.svg"
    run("proof", timer, "01:23 45:67 89:00", proof)
    assert proof.read_bytes() == (ROOT / "jetty" / proof.name).read_bytes()

    shout = Path(tmp) / "shout"
    shutil.copytree(ROOT / "shout", shout)
    saved = (shout / "Shout.ttf").read_bytes()
    run("build", shout)
    assert saved == (shout / "Shout.ttf").read_bytes()
    assert run("compare", shout / "before.ttf", shout / "Shout.ttf", shout / "expected.json")["matches"]
    run("apply", shout, shout / "G.patch", error="conflict")
    lines = subprocess.check_output([args.binary.resolve(), "show", shout, "GO! ДА!"]).decode()
    assert len(lines.splitlines()) == 8 and "█" in lines
