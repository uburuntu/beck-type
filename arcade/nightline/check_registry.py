"""Test the public map and try incompatible icon lists without touching a project."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from build import ROOT, TTF, glyphry, save


def check(out, work):
    project = out / "project"
    report = glyphry("icons", project)
    accepted = (out / "current" / "icons.json").read_text()
    assert report["map"] == json.loads(accepted)["map"]
    names = (
        "ticket departure change-platforms night-tram cable-car stargazing observatory "
        "teahouse greenhouse planetarium north-star moon-ferry"
    ).split()
    for i, name in enumerate(names):
        assert report["map"][name] == chr(0xE700 + i), name
    source = ROOT / "art" / "first"
    for name in ["ticket", "exit", "waypoint"]:
        shutil.copyfile(source / "ticket.svg", work / (name + ".svg"))

    sheet = work / "icons.json"
    next_code = max(map(ord, report["map"].values())) + 1
    next_slot = f"U+{next_code:04X}"
    tests = {
        "keyboard": ("ticket", "U+0041", "Ticket"),
        "emoji": ("ticket", "U+1F68B", "Ticket"),
        "occupied code": ("exit", "U+E700", "Exit"),
        "changed code": ("ticket", next_slot, "Ticket"),
        "changed label": ("ticket", "U+E700", "Pass"),
        "missing artwork": ("missing", next_slot, "Missing"),
        "duplicate name": ("waypoint", next_slot, "Waypoint"),
    }
    for case, (name, code, label) in tests.items():
        entry = json.dumps({name: {"code": code, "label": label}})[1:-1]
        if case == "duplicate name":
            entry += "," + entry
        sheet.write_text('{"icons":{' + entry + '},"cutout":"white","tabular":true}')
        result = subprocess.run(
            ["glyphry", "propose", project, "--icons", sheet], capture_output=True
        )
        assert result.returncode and json.loads(result.stderr)["error"], case
        print("Rejected", case)

    (work / "waypoint.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="880" height="800" viewBox="0 -50 880 800">'
        '<path d="M440 16 L792 350 L440 684 L88 350Z"/>'
        '<circle cx="440" cy="350" r="102" fill="white"/></svg>'
    )
    save(
        sheet,
        {
            "cutout": "white",
            "tabular": True,
            "icons": {"waypoint": {"code": next_slot, "label": "Waypoint"}},
        },
    )
    patch = work / "extra.patch"
    save(patch, glyphry("propose", project, "--icons", sheet))
    extra = glyphry("icons", project, patch)
    assert extra["map"] == {**report["map"], "waypoint": chr(next_code)}
    preview = work / "trial"
    glyphry("preview", project, patch, "--fonts", preview)
    expected = work / "expected.json"
    save(expected, {"added": [chr(next_code)]})
    assert glyphry("compare", out / TTF, preview / TTF, expected)["matches"]
    assert glyphry("icons", project) == report
    print("Previewed waypoint", next_slot, "with all earlier drawings and metrics intact")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?", default=ROOT / "delivery")
    with tempfile.TemporaryDirectory() as folder:
        check(parser.parse_args().out, Path(folder))
