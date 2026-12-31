"""Try two shared T drawings before installing the one that fits both titles."""

import argparse
from base64 import b64encode
from html import escape
import json
from pathlib import Path
from shutil import copytree
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "outlines/spin"


def make_font(binary, root, proofs):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    project = copytree(SOURCE / "project", root / "type")
    labels = SOURCE / "labels.json"
    face = project / run("build", project)["file"]
    original = face.read_bytes()
    expected = root / "expected.json"
    expected.write_text('{"redrawn":["T","Т"]}', encoding="utf-8")
    more = root / "digits.json"
    more.write_text(json.dumps(["0123456789", "355000", "345000", "000000", "24"]))
    for cut in ["remix", "kick"]:
        patch = root / f"{cut}.patch"
        patch.write_text(json.dumps(run("propose", project, "TТ", SOURCE / f"{cut}.svg")))
        output = root / cut
        run("preview", project, patch, "--fonts", output)
        trial = output / face.name
        diff = run("compare", face, trial, expected)
        assert diff["unchanged"] == 19 and "line_metrics" not in diff
        check = run("compare-text", face, trial, "--samples", labels)
        assert check["advances"] == [[2700, 2700], [3400, 3400], [4200, 4200]]
        assert run("compare-text", face, trial, "--samples", more)["matches"]
        report = run(
            "clearance", project, patch, "--samples", labels, "--proof", proofs / f"{cut}.svg"
        )
        assert report["candidate_sha256"] == diff["after_sha256"]
        assert not report["protected_scores_moved"]
        risk = {
            pair["pair"]: pair["candidate"]["concern"]
            for line in report["lines"]
            for pair in line["pairs"]
            if "concern" in pair["candidate"]
        }
        if cut == "remix":
            assert risk == {"LT": "touch", "ЬТ": "touch"} and report["concerns"] == 2
        else:
            assert not risk and not report["concerns"]
            for line, pair in zip(report["lines"], ["LT", "ЬТ"]):
                p = next(p for p in line["pairs"] if p["pair"] == pair)
                assert abs(p["candidate"]["gap"] - 50) < 0.001
        assert face.read_bytes() == original
    accepted = run("apply", project, root / "kick.patch")
    assert accepted["sha256"] == run("build", project)["sha256"] == report["candidate_sha256"]
    assert face.read_bytes() == (root / "kick" / face.name).read_bytes()
    assert not run("clearance", project, "--samples", labels)["concerns"]
    return face.read_bytes(), (project / "RIGHTS.txt").read_text(encoding="utf-8")


def build(binary, proofs):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        if proofs is not None:
            proofs.mkdir()
        face, notice = make_font(binary, root, proofs or root)
    page = (HERE / "game.html.in").read_text(encoding="utf-8")
    for marker, data in [
        ("{{SPINSTAR_TTF_BASE64}}", b64encode(face).decode("ascii")),
        ("{{PRIVATE_DRAFT_NOTICE}}", escape(notice.strip())),
    ]:
        assert page.count(marker) == 1 and data
        page = page.replace(marker, data)
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="New offline game")
    parser.add_argument("--binary", default="glyphry")
    parser.add_argument("--proofs", type=Path, help="New folder for the two SVG comparisons")
    args = parser.parse_args()
    result = build(args.binary, args.proofs)
    with args.html.open("x", encoding="utf-8") as f:
        f.write(result)
