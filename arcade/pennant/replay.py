"""Build Pennant Bay from a space, retouch three letters and revisit six donors."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from build import build

HERE = Path(__file__).resolve().parent
SAMPLE = "KITE CUP / КУБОК ВЕТРА 10:30"
# Reference TTFs from a separate, hand-assembled version of this family.
REFERENCE = {
    "Regular": "b82f0752b970634ab3caea6b63a08f4d76112c39ce779e721a867d68461619ac",
    "Bold": "0e6b4dd4676cdab3172d470d766c0bc25e002c2898a32994b5ca278f19bd022a",
    "Italic": "303ec1e176fc99d065b03f182dd1a0c315a2770a62917207212d1f1325aa15e3",
    "BoldItalic": "e8e0acf661440a9f243991cbedef2311a26b99d9ca7d6037bd895d49a80c09b1",
}
REDRAW = {
    "Regular": "ACEFKTАЕКСТ",
    "Bold": "CEFTЕСТ",
    "Italic": "ACEFTАСТ",
    "BoldItalic": "CEFTЕСТ",
}


def replay(binary, root):
    project = shutil.copytree(HERE / "source", root / "family")
    source = project / "family.json"

    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    def font(report, style):
        return project / report["directory"] / report["styles"][style]["file"]

    def step(name):
        original = source.read_bytes()
        patch = root / f"{name}.patch"
        proposal = run("derive", project, HERE / "cuts.json", HERE / f"{name}.json")
        patch.write_text(json.dumps(proposal, ensure_ascii=False, indent=2), encoding="utf8")
        proof = run("preview", project, patch, SAMPLE, root / f"{name}.svg")
        assert source.read_bytes() == original
        assert not (project / proof["directory"]).exists()
        for face in proof["styles"].values():
            assert not face.pop("sample")["shaped_missing"] and face["mappings"] == 77
        accepted = run("apply", project, patch)
        assert proof == accepted
        return accepted

    initial = step("draw")
    assert len(initial["derivation"]["Bold"]["derived"]) == 52
    assert initial["derivation"]["Bold"]["local"] == "0AKMNWИЙФШЩЫЮ"
    assert [initial["styles"][s]["protected"] for s in REFERENCE] == [1] * 4

    retouched = step("refine")
    assert retouched["styles"]["Italic"]["targets"] == list("KЕК")
    assert retouched["styles"]["BoldItalic"]["targets"] == ["I"]
    before = json.loads(source.read_bytes())
    revised = step("revise")
    after = json.loads(source.read_bytes())
    assert revised["derivation"]["Bold"]["preserved"] == "AKАК"
    assert revised["derivation"]["Italic"]["preserved"] == "KЕК"
    assert after["Bold"]["spacing"] == before["Bold"]["spacing"] == {"I": [7, 0]}
    assert after["Italic"]["art"]["К"] == "K"
    assert isinstance(after["Italic"]["art"]["Е"], list)
    rebuilt = run("build", project)
    assert rebuilt["directory"] == revised["directory"]
    repertoire = json.loads((project / "project.json").read_bytes())["required"]
    for style, targets in REDRAW.items():
        item = revised["styles"][style]
        assert item["targets"] == sorted(targets) and item["protected"] == 77 - len(targets)
        face = font(revised, style)
        diff = run("compare", font(retouched, style), face)
        assert diff["changes"] == dict(redrawn=sorted(targets), added=[], removed=[], metrics=[])
        assert item["sha256"] == rebuilt["styles"][style]["sha256"] == REFERENCE[style]
        assert not run("inspect", face, repertoire)["shaped_missing"]
        for key, rows in before[style]["art"].items():
            if key not in targets or isinstance(rows, str):
                assert rows == after[style]["art"][key]

    print(
        "Matched all four reference fonts. 11 upright redraws, 22 related redraws, no metric changes."
    )
    return project


def generate(args, root):
    project = replay(args.binary, root)
    if args.poster:
        html = build(args.binary, project)
        with args.poster.open("x", encoding="utf8", newline="\n") as out:
            out.write(html)
        print(args.poster)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=HERE.parents[1] / "target/debug/glyphry")
    parser.add_argument("--keep", type=Path, help="new directory for editable fonts and proofs")
    parser.add_argument("--poster", type=Path, help="new HTML file for the finished poster")
    args = parser.parse_args()
    if args.poster and args.poster.exists():
        parser.error(f"{args.poster} already exists. Choose a new file.")
    if args.keep:
        args.keep.mkdir()
        generate(args, args.keep)
    else:
        with TemporaryDirectory() as scratch:
            generate(args, Path(scratch))
