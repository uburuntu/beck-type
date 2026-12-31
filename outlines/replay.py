"""Replay the two outline studies with real CLI proposals, then check the TTFs."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def replay(binary, working, proofs, name, scene, text, edits):
    def call(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    trial = HERE / name
    work = working / name
    project = work / "fonts"
    shutil.copytree(trial / "fonts", project)
    first = call("build", project)
    font = project / first["file"]
    exports = [work / "0.ttf"]
    shutil.copyfile(font, exports[0])

    def snapshot():
        return {f: f.read_bytes() for f in project.rglob("*") if f.is_file()}

    def check(condition, reason):
        if not condition:
            raise SystemExit(f"{name}: {reason}")

    art = json.loads((project / "outline.json").read_bytes())["drawings"]
    for step, (group, source) in enumerate(edits, 1):
        before = snapshot()
        patch = work / f"{step}.patch"
        patch.write_text(json.dumps(call("propose", project, group, trial / source)))
        pending = call("preview", project, patch, text, proofs / f"{name}-{step}.svg")
        check(before == snapshot(), "preview wrote to the project")
        sample = pending.pop("sample")
        check(
            sample["sha256"] == pending["sha256"] and not sample["shaped_missing"],
            "incomplete sample",
        )
        applied = call("apply", project, patch)
        check(applied == pending, "apply differs from preview")
        check(sha256(font.read_bytes()).hexdigest() == applied["sha256"], "wrong font")
        after = snapshot()
        before[project / "art" / art[group]] = (trial / source).read_bytes()
        before[font] = font.read_bytes()
        check(after == before, "changed a protected source")
        revision = work / f"{step}.ttf"
        shutil.copyfile(font, revision)
        expected = work / "expect.json"
        expected.write_text(json.dumps({"redrawn": list(group)}))
        diff = call("compare", exports[-1], revision, expected)
        check(diff["matches"] and diff["unchanged"] == pending["protected"], "unexpected edit")
        check(call("build", project)["sha256"] == pending["sha256"], "rebuild changed")
        exports.append(revision)

    subprocess.run([sys.executable, "-I", trial / "check.py", *exports], check=True)
    subprocess.run(
        [sys.executable, "-I", trial / f"{scene}.py", font, proofs / f"{scene}.svg"],
        check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=HERE.parent / "target/debug/glyphry")
    parser.add_argument("--proofs", type=Path, help="keep the review SVGs in a new directory")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        working = Path(tmp)
        proofs = args.proofs or working / "proofs"
        proofs.mkdir()
        replay(
            args.binary,
            working,
            proofs,
            "foamline",
            "postcard",
            "TIDE / ПРИЛИВ 01–09",
            [("0", "wave.svg")],
        )
        replay(
            args.binary,
            working,
            proofs,
            "orbit",
            "shop",
            "ORBIT / ОРБИТА ◆ 1050.80",
            [("OО", "split.svg"), ("0", "diamond.svg")],
        )
