"""Replay a recipient's Bold correction with a single editable base for ё and ê."""

import json
import sys
from pathlib import Path
from xml.etree import ElementTree

from replay import pairs, run, write

SMALL = "M188 400L346 364Q342 273 267 273 Q196 273 188 400Z"
OPEN = "M177 406L371 370Q363 273 269 273 Q186 273 177 406Z"
LETTERS = "eеёèéẻẽẹêềếểễệ"


def linked(sheet):
    # The Russian drawing uses a narrower page and a shifted copy of e.
    # Keep the transform on both parts and leave the diamonds in place.
    root = ElementTree.fromstring(sheet)
    path = root.find('.//{*}g[@id="bodye"]/{*}path').attrib["d"]
    local = root.find('.//{*}g[@data-chars="ё"]//{*}path').attrib["d"]
    assert local.startswith(path) and local[len(path) :].count("M") == 2
    start = '<path fill-rule="nonzero" d="'
    assert sheet.count(start + local) == 1
    return sheet.replace(
        start + local, '<use href="#bodye"/>' + start + local[len(path) :]
    )


def edit(project, old, new):
    patch = run("propose", project, "--sheet", new, "--from", old)
    run("apply", project, write(new.with_suffix(".json"), patch))


def main(book, dest):
    dest.mkdir()
    a = book / "Reopened"
    b = dest / "Editable"
    run("unpack", book / "Reopened.html", b)
    bold = b / "Bold"
    before = dest / "Before.svg"
    run("redraw", bold, "--sheet", before)
    shared = dest / "Shared.svg"
    text = linked(before.read_text())
    assert text.count(SMALL) == 1
    shared.write_text(text)
    edit(bold, before, shared)
    assert (bold / "Selvedge.ttf").read_bytes() == (
        a / "Bold/Selvedge.ttf"
    ).read_bytes()
    final = dest / "Open.svg"
    final.write_text(text.replace(SMALL, OPEN))
    edit(bold, shared, final)
    kit = dest / "Revised.html"
    run("pack", b / "Regular", "--weights", bold, "--tnum", kit)
    c = dest / "Reopened"
    run("unpack", kit, c)
    for style in ("Regular", "Bold"):
        assert pairs(a / style) == pairs(c / style)
        zero = Path(style) / "art/u0030.svg"
        assert (a / zero).read_bytes() == (c / zero).read_bytes()
    assert (a / "Cuts/Regular.ttf").read_bytes() == (
        c / "Cuts/Regular.ttf"
    ).read_bytes()
    plan = json.loads((book / "All.json").read_bytes())
    plan["cases"][1]["expect"]["redrawn"] = list(LETTERS)
    report = run(
        "check",
        a / "Cuts/Variable.ttf",
        c / "Cuts/Variable.ttf",
        write(dest / "Plan.json", plan),
        "--samples",
        book / "Labels.json",
        "--proof",
        dest / "Review.html",
    )
    assert report["matches"]
    assert [s["actual"]["unchanged"] for s in report["locations"]] == [284] + [270] * 6
    print(
        "Changed one counter in 14 mappings. Regular, spacing and the independent zero survived."
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
