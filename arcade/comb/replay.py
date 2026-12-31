"""Rebuild both Comb Club editions and optionally pack the offline sign."""

import argparse
import base64
import html
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BEE = "\ue071"
SIGN = "РОЙ / SWARM " + BEE
# Original TTFs from the creator's first and revised exports.
REFERENCE = {
    "Regular": (
        "9b40602974917b1126e6b5dcfcc54cd5ac64278f2ce090447bc6d309d67a4c6f",
        "4dc621b1a9e2e908f0f0aa6deabcd8a2dfb3c9114147d23440a24a770fdfc558",
    ),
    "Bold": (
        "52fece6a828cf93bc4e88616f12fd314501191d8b77ae712a6ebf9cffee37692",
        "9e11e163a13470e0fc29a6a73fb32817837a4516440e95faf8fbdc415439ff07",
    ),
    "Italic": (
        "314cce7e4e6fdcc8c07f5ceba226f718846660ee9821035fcabdbdcad9fc9820",
        "2d9e22c49e34ecc715f8d7f7b275446dadc14586b8d83d618a503854d265a7df",
    ),
}


def embed(project, report):
    export = project / report["directory"]
    css = (export / "family.css").read_text(encoding="utf8")
    for face in report["styles"].values():
        font = export / face["file"]
        url = f'url("./{font.name}")'
        if css.count(url) != 1:
            raise ValueError(f"Expected one CSS source for {font.name}")
        data = base64.b64encode(font.read_bytes()).decode("ascii")
        css = css.replace(url, f'url("data:font/ttf;base64,{data}")')
    return css


def replay(binary, work, sign):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    project = work / "fonts"
    source = project / "family.json"
    run("init", project, "Comb Club", "--styles", "Regular,Bold,Italic")
    for name in ("project.json", "RIGHTS.txt"):
        shutil.copyfile(HERE / "fonts" / name, project / name)
    blank = json.loads(source.read_bytes())
    blank["Italic"]["match_advances"] = "Regular"
    source.write_text(json.dumps(blank, indent=2), encoding="utf8")

    def step(name):
        original = source.read_bytes()
        patch = work / f"{name}.patch"
        proposal = run("derive", project, HERE / "cuts.json", HERE / f"{name}.json")
        patch.write_text(json.dumps(proposal, indent=2, ensure_ascii=False), encoding="utf8")
        proof = run("preview", project, patch, SIGN, work / f"{name}.svg")
        assert source.read_bytes() == original
        assert not (project / proof["directory"]).exists()
        for face in proof["styles"].values():
            sample = face.pop("sample")
            assert not sample["shaped_missing"] and face["mappings"] == 13
        applied = run("apply", project, patch)
        assert applied == proof
        rebuilt = run("build", project)
        assert rebuilt["directory"] == applied["directory"]
        for style, face in rebuilt["styles"].items():
            assert face["sha256"] == applied["styles"][style]["sha256"]
        return applied

    first = step("seeds")
    assert first["derivation"]["Bold"]["local"] == "W"
    before = json.loads(source.read_bytes())
    revised = step("wing")
    after = json.loads(source.read_bytes())
    assert after == json.loads((HERE / "fonts/family.json").read_bytes())
    for style, digests in REFERENCE.items():
        old = before[style]["art"]
        new = after[style]["art"]
        assert {key for key in new if old[key] != new[key]} == {BEE}
        assert new[BEE][4:] == old[BEE][4:]
        assert new["Р"] == "P" and new["О"] == "O"
        face = revised["styles"][style]
        assert face["targets"] == [BEE] and face["protected"] == 12
        paths = [project / r["directory"] / r["styles"][style]["file"] for r in (first, revised)]
        diff = run("compare", *paths)
        assert (diff["before_sha256"], diff["after_sha256"]) == digests, style
        assert diff["changes"] == dict(redrawn=[BEE], added=[], removed=[], metrics=[])
        assert diff["unchanged"] == 12

    print("Matched six TTFs. Only U+E071 changed in each style. All metrics held.")
    if sign:
        css = embed(project, first).replace('"Comb Club"', '"First"') + embed(project, revised)
        notice = project / revised["directory"] / revised["notice"]
        page = (HERE / "sign.html.in").read_text(encoding="utf8")
        page = page.replace("/* family.css */", css)
        with sign.open("x", encoding="utf8", newline="\n") as out:
            out.write(page.replace("{{rights}}", html.escape(notice.read_text(encoding="utf8"))))
        print(sign)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=HERE.parents[1] / "target/debug/glyphry")
    parser.add_argument("--keep", type=Path, help="new directory for the project and proofs")
    parser.add_argument("--sign", type=Path, help="new offline HTML file")
    args = parser.parse_args()
    if args.sign and args.sign.exists():
        parser.error(f"{args.sign} already exists. Choose a new file.")
    if args.keep:
        args.keep.mkdir()
        replay(args.binary, args.keep, args.sign)
    else:
        with TemporaryDirectory() as tmp:
            replay(args.binary, Path(tmp), args.sign)
