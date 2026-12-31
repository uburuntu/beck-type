"""Rebuild Pip Grove from the original orchard and two reviewed mark recipes."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unicodedata

from render import page

HERE = Path(__file__).resolve().parent
PIP = HERE.parent / "pip"
SAMPLE = "Āā Ēē Īī Ūū Ģģ Ķķ Ļļ Ņņ Čč Šš Žž Ąą Ęę Įį Ųų Ėė"
NAMES = "Āboli Ķirši Živilė Ūla Ērika Ļaudis Ģirts Rūta Rīga"
CHANGED = "ĀāĒēĪŪū"


def load(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    return path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build(target, binary):
    """Create an editable trial in an empty directory. Keep prior patches."""

    def run(*args, error=None):
        result = subprocess.run([binary, *args], capture_output=True)
        if error:
            require(
                result.returncode == 1 and error in json.loads(result.stderr)["error"],
                f"Expected {error} in rejected {args[0]} command",
            )
            return
        require(result.returncode == 0, result.stderr.decode())
        return json.loads(result.stdout)

    def compare(before, after, changes):
        report = run("compare", before, after, write(target / "expected.json", changes))
        require(report["matches"], report["changes"])
        return report

    project = target / "grove"
    project.mkdir()
    source = project / "art.json"
    original = (PIP / "art.json").read_bytes()
    source.write_bytes(original)
    shutil.copyfile(PIP / "OFL.txt", project / "OFL.txt")
    config = load(PIP / "project.json")
    config["family"] = "Pip Grove"
    config["required"] += SAMPLE.replace(" ", "")
    write(project / "project.json", config)
    font = project / "PipGrove.ttf"
    marks = HERE / "marks.json"
    recipe = load(marks)
    starter = run(
        "accents", project, SAMPLE + " " + unicodedata.normalize("NFD", NAMES)
    )
    require(
        starter["letters"].keys() == recipe["letters"].keys(),
        "Unexpected starter letters",
    )
    write(target / "starter.json", starter)
    first = write(target / "fine.patch", run("compose", project, marks))

    # A late edit to the foot of i must invalidate the whole proposal.
    altered = load(source)
    altered["i"][11] = "###"
    snapshot = write(source, altered).read_bytes()
    rejected = target / "stale.svg"
    run("preview", project, first, SAMPLE, rejected, error="base U+0069 changed")
    run("apply", project, first, error="base U+0069 changed")
    require(
        snapshot == source.read_bytes() and not font.exists() and not rejected.exists(),
        "A failed proposal changed project files",
    )
    recomposed = run("compose", project, marks)
    dependent = [e["after"][11] for e in recomposed["edits"] if e["target"] in "īį"]
    require(dependent == ["###", "###"], "Recomposition missed the new foot")
    source.write_bytes(original)

    def accept(patch, name, targets):
        sample = SAMPLE + " " + NAMES
        saved = source.read_bytes()
        svg = target / f"{name}.svg"
        preview = run("preview", project, patch, sample, svg)
        require(saved == source.read_bytes(), "Preview changed drawings")
        applied = run("apply", project, patch)
        require(applied["targets"] == sorted(targets), "Wrong targets")
        require(
            applied["sha256"] == preview["sha256"] == run("build", project)["sha256"],
            "Preview, apply and build differ",
        )
        proof = target / f"{name}-decomposed.svg"
        report = run("proof", font, unicodedata.normalize("NFD", sample), proof)
        require(
            not report["shaped_missing"] and not preview["sample"]["shaped_missing"],
            "Missing shaped glyph",
        )
        require(not preview["sample"]["missing_direct"], "Missing direct glyph")
        require(proof.read_bytes() == svg.read_bytes(), "Normalized drawings differ")
        export = target / f"{name}.ttf"
        shutil.copyfile(font, export)
        return export

    fine = accept(first, "fine", recipe["letters"])
    before = load(source)
    comparison = compare(
        PIP / "PipOrchard.ttf", fine, {"added": list(recipe["letters"])}
    )
    require(comparison["unchanged"] == 168, "An original letter changed")
    recipe["motifs"].update(load(HERE / "heavier.json"))
    revised = write(target / "heavier-marks.json", recipe)
    proposal = run("compose", project, revised, first)
    require("ī" in proposal["composition"]["unchanged"], "The short bar must stay thin")
    second = write(target / "heavy.patch", proposal)
    heavy = accept(second, "heavy", CHANGED)
    require(load(source)["ī"] == before["ī"], "Narrow exception changed")
    comparison = compare(fine, heavy, {"redrawn": list(CHANGED)})
    require(comparison["unchanged"] == 193, "Wrong protected count")
    run("apply", project, second, error="conflict")
    require(
        run("compose", project, revised, second)["edits"] == [], "Unstable composition"
    )
    return page(fine, heavy), comparison


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="new offline game page")
    parser.add_argument("--binary", default="glyphry")
    parser.add_argument(
        "--keep", type=Path, help="new folder for project, patches and TTFs"
    )
    args = parser.parse_args()
    if args.keep:
        args.keep.mkdir()
        html, result = build(args.keep, args.binary)
    else:
        with TemporaryDirectory() as scratch:
            html, result = build(Path(scratch), args.binary)
    with args.html.open("x", encoding="utf8") as f:
        f.write(html)
    print(json.dumps(result, ensure_ascii=False))
