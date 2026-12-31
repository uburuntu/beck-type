"""Try the leaf zero in the whole puzzle before accepting the edit."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build import FONT, HERE, build


def snapshot(folder):
    return {f.relative_to(folder): f.read_bytes() for f in folder.rglob("*") if f.is_file()}


def labels():
    for prefix in ["", "MOVES ", "ХОДЫ "]:
        for n in range(100):
            yield f"{prefix}{n:02d}"
    for language in ["LEVEL", "УРОВЕНЬ"]:
        for n in range(1, 7):
            yield f"{language} {n:02d}"
    yield from "SNAIL MAIL ПОЧТА УЛИТКИ LEVELS УРОВНИ EN RU UNDO RESET HINT NEXT REPLAY НАЗАД СБРОС СОВЕТ ДАЛЬШЕ СНОВА".split()
    yield from [
        "TURN THE TILES TO",
        "DELIVER THE MAIL!",
        "ПОВЕРНИ ПЛИТКИ И",
        "ДОСТАВЬ ПИСЬМО!",
        "DELIVERED!",
        "ДОСТАВЛЕНО!",
        "ALL MAIL DELIVERED!",
        "ПОЧТА ДОСТАВЛЕНА!",
    ]


def trial(binary, root):
    def call(*args, error=None, stdin=None):
        result = subprocess.run([binary, *args], input=stdin, capture_output=True)
        if error is not None:
            assert result.returncode == 1 and not result.stdout
            assert error in json.loads(result.stderr)["error"]
            return
        assert result.returncode == 0, result.stderr or result.stdout
        return json.loads(result.stdout)

    kit = root / "project"
    shutil.copytree(FONT, kit)
    old = kit / call("build", kit)["file"]
    before = snapshot(kit)
    patch = root / "leaf.patch"
    patch.write_text(json.dumps(call("propose", kit, "0", HERE / "leaf.svg")))
    folder = root / "pending"
    args = ("preview", kit, patch, "--fonts")
    pending = call(*args, folder)
    assert pending["targets"] == ["0"] and pending["protected"] == 116
    assert pending["notice"] == "RIGHTS.txt"
    new = folder / pending["file"]
    assert set(folder.iterdir()) == {folder / "RIGHTS.txt", new}
    assert (folder / "RIGHTS.txt").read_bytes() == before[Path("RIGHTS.txt")]
    assert snapshot(kit) == before
    saved = snapshot(folder)
    call(*args, folder, error="new preview directory")
    assert snapshot(folder) == saved

    diff = call("compare", old, new)
    assert diff["unchanged"] == 116 and diff["changes"] == {
        "added": [],
        "removed": [],
        "redrawn": ["0"],
        "metrics": [],
    }
    check = call(
        "compare-text", old, new, "--samples", "-", stdin=json.dumps(list(labels())).encode()
    )
    assert check["matches"] and check["checked"] == 338
    data = new.read_bytes()
    assert sha256(data).hexdigest() == pending["sha256"]
    page = build(data)
    approved = call("apply", kit, patch)
    assert approved["sha256"] == pending["sha256"]
    assert old.read_bytes() == data and build(old.read_bytes()) == page
    assert snapshot(folder) == saved
    call(*args, root / "stale", error="conflict")
    assert not (root / "stale").exists()
    print(
        "Revised 0, preserved 116 characters and all 338 label layouts. Candidate and approved games match."
    )
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=HERE.parents[1] / "target/debug/glyphry")
    parser.add_argument("--html", type=Path, help="save the game rendered from the pending edit")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        result = trial(args.binary, Path(tmp))
    if args.html:
        with args.html.open("x", encoding="utf-8") as output:
            output.write(result)
