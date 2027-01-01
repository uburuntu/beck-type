"""Replay the two reviewed printings of Thistlewax and pack the guest book."""

import argparse
import json
import os
import subprocess
from pathlib import Path
from unicodedata import normalize

from illustrate import illustrate
from letters import guests, sheet

HERE = Path(__file__).resolve().parent
FONT = "Thistlewax.ttf"
GUESTS = [normalize("NFC", name + " " + town) for name, town, _ in guests]
LABELS = GUESTS + [
    "Mothlight Fair",
    "MOTHLIGHT FAIR",
    "0971",
    "Zoë",
    "Nguyệt",
    "Μαΐα",
    "Thistlewax",
]


def glyphry(*args, save=None):
    data = subprocess.check_output([os.environ.get("GLYPHRY", "glyphry"), *args])
    if save:
        save.write_bytes(data)
    return json.loads(data)


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def preflight(project, master, report):
    board = glyphry(
        "board",
        project,
        master,
        "--cutout",
        "white",
        "--proof",
        report.with_suffix(".html"),
        save=report,
    )
    assert [board[k] for k in ("top", "bottom", "baseline", "cap", "space")] == [
        -320,
        970,
        700,
        700,
        240,
    ]
    outside = [p["group"] for p in board["panels"] if p["outside"]]
    assert not outside, f"See {report} for overflow on {outside}"
    print(f"{len(board['panels'])} panels fit. See {report.with_suffix('.html')}", flush=True)


def start(project, art, log):
    glyphry(
        "init",
        project,
        "Thistlewax",
        "--outline",
        "--empty",
        "--page",
        "-320",
        "970",
        "--ascent",
        "1030",
        "--space",
        "240",
    )
    assert (project / "RIGHTS.txt").read_bytes() == (HERE / "RIGHTS.txt").read_bytes()
    write_json(art / "samples.json", LABELS)
    write_json(art / "nfc.json", GUESTS)
    write_json(art / "nfd.json", [normalize("NFD", text) for text in GUESTS])
    first = art / "first.svg"
    sheet(first)
    preflight(project, first, log / "board.json")
    patch = log / "first.patch"
    glyphry(
        "propose",
        project,
        "--sheet",
        first,
        "--cutout",
        "white",
        "--tabular",
        "0123456789",
        "--kern",
        HERE / "pairs.json",
        save=patch,
    )
    glyphry("preview", project, patch, "--fonts", log / "round", save=log / "first.json")


def change(project, art, log):
    glyphry("apply", project, log / "first.patch", save=log / "first-applied.json")
    assert (project / FONT).read_bytes() == (log / "round" / FONT).read_bytes()
    accepted = art / "accepted.svg"
    glyphry("redraw", project, "--sheet", accepted)
    assert accepted.read_bytes() == (art / "first.svg").read_bytes()

    changed = art / "changed.svg"
    sheet(changed, stars=True)
    preflight(project, changed, log / "stars-board.json")
    patch = log / "second.patch"
    glyphry("propose", project, "--sheet", changed, "--from", accepted, save=patch)
    glyphry("preview", project, patch, "--fonts", log / "stars", save=log / "second.json")
    glyphry(
        "sheet",
        project,
        patch,
        "--samples",
        art / "samples.json",
        "--proof",
        log / "overlay.html",
        save=log / "overlay.json",
    )


def check_revision(project, art, log):
    before, after = log / "round" / FONT, log / "stars" / FONT
    diff = glyphry("compare", before, after, HERE / "expected.json", save=log / "drawings.json")
    assert diff["matches"]
    for char, values in diff["metric_details"].items():
        assert values["advance"][0] == values["advance"][1], char
    for samples in ["samples", "nfd"]:
        report = glyphry(
            "compare-text",
            before,
            after,
            "--samples",
            art / f"{samples}.json",
            save=log / f"{samples}-position.json",
        )
        assert report["matches"]
    gaps = glyphry(
        "clearance",
        project,
        log / "second.patch",
        "--samples",
        art / "samples.json",
        "--proof",
        log / "clearance.svg",
        save=log / "clearance.json",
    )
    assert not gaps["concerns"]
    print(
        f"{len(diff['changes']['redrawn'])} redrawn, {diff['unchanged']} unchanged. Advances match.",
        flush=True,
    )


def check_spellings(project, art, log):
    lines = {}
    for form in ("nfc", "nfd"):
        report = glyphry(
            "clearance",
            project,
            "--samples",
            art / f"{form}.json",
            save=log / f"{form}-clearance.json",
        )
        assert not report["concerns"] and len(report["lines"]) == len(GUESTS)
        lines[form] = report["lines"]
    assert lines["nfc"] == lines["nfd"], (
        "Different pair positions or contour gaps after decomposition"
    )

    # Inspect the original input too. Byte ranges differ even when the shaping is identical.
    for i, text in enumerate(GUESTS):
        runs = []
        for form in ("NFC", "NFD"):
            label = normalize(form, text)
            report = glyphry(
                "inspect", project / FONT, label, save=log / f"{i}-{form.lower()}.json"
            )
            assert not report["shaped_missing"] and not report["unrendered"], label
            runs.append([(g["id"], g["x"], g["y_offset"], g["advance"]) for g in report["glyphs"]])
        assert runs[0] == runs[1], text
    for form in ("NFC", "NFD"):
        report = glyphry(
            "inspect",
            project / FONT,
            normalize(form, "Māra"),
            save=log / f"unsupported-{form.lower()}.json",
        )
        assert report["shaped_missing"] and any(g["id"] == 0 for g in report["glyphs"])
    positions = []
    for raw in ("K", "K", "e\u0341", "e\u200d"):
        report = glyphry("inspect", project / FONT, raw)
        glyphs = report["glyphs"]
        positions.append([(g["id"], g["x"], g["y_offset"], g["advance"]) for g in glyphs])
        assert report["shaped_missing"] == (raw == "e\u0341"), raw
    assert positions[0] == positions[1] and len(positions[0]) == 1
    print(f"{len(GUESTS)} guest and town pairs match in NFC and NFD. Māra needs a new drawing.")


def finish(project, art, log):
    check_revision(project, art, log)
    glyphry("apply", project, log / "second.patch", save=log / "second-applied.json")
    candidate = (log / "stars" / FONT).read_bytes()
    assert (project / FONT).read_bytes() == candidate
    glyphry("build", project, save=log / "rebuild.json")
    assert (project / FONT).read_bytes() == candidate
    assert (project / "art" / "sheet.svg").read_bytes() == (art / "changed.svg").read_bytes()
    check_spellings(project, art, log)
    glyphry(
        "proof",
        project / FONT,
        normalize("NFD", GUESTS[0]),
        log / "shaped.svg",
        save=log / "shaped.json",
    )
    specimen = glyphry(
        "sheet",
        project,
        "--samples",
        art / "samples.json",
        "--proof",
        log / "specimen.html",
        save=log / "specimen.json",
    )
    forms = specimen["forms"]
    assert forms["K"] == "K" and "e\u0341" not in forms and "e\u200d" not in forms
    return specimen


def replay(root, stage):
    project, art, log = root / "type", root / "sources", root / "review"
    if stage in ("all", "start"):
        root.mkdir(parents=True)
        art.mkdir()
        log.mkdir()
        start(project, art, log)
    if stage in ("all", "change"):
        change(project, art, log)
    if stage in ("all", "finish"):
        specimen = finish(project, art, log)
    if stage == "illustrate":
        specimen = glyphry("sheet", project)
    if stage in ("all", "finish", "illustrate"):
        illustrate(root, specimen)
        print("Open", root / "index.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="New directory for the replay")
    parser.add_argument(
        "stage",
        nargs="?",
        choices=["all", "start", "change", "finish", "illustrate"],
        default="all",
    )
    args = parser.parse_args()
    replay(args.directory, args.stage)
