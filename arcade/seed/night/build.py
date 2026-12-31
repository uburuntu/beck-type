"""Adopt the eight Seed Library sketches, then deliver a named two-icon edit."""

import argparse
import base64
import hashlib
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

SOURCE = Path(__file__).resolve().parent
SEED = SOURCE.parent
FONT = "MallowCache.ttf"


def sheets(out):
    # A sheet travels with its own sibling SVGs. Keep the first edition's
    # approved lantern, which replaced the one in the sketches directory.
    for stage, sheet in (("day", "day.json"), ("night", "list.json")):
        folder = out / stage
        folder.mkdir()
        shutil.copyfile(SOURCE / sheet, folder / "list.json")
        for name in json.loads((folder / "list.json").read_text())["icons"]:
            source = SOURCE
            if stage == "day":
                source = SEED / ("redraw" if name == "lantern" else "sketches")
            shutil.copyfile(source / f"{name}.svg", folder / f"{name}.svg")


def pages(out, report, text):
    def encoded(path):
        return base64.b64encode(path.read_bytes()).decode("ascii")

    chars = report["map"]
    labels = {item["name"]: item["label"] for item in report["icons"]}
    header = "".join(
        f'<th>{html.escape(item["label"])}<code>{item["code"]}</code></th>'
        for item in report["icons"]
    )
    cells = "".join(f"<td>{char}</td>" for char in text)
    table = f"<tr><th>Size</th>{header}</tr>" + "".join(
        f'<tr style="--s:{size}px"><th>{size} px</th>{cells}</tr>'
        for size in (96, 64, 40, 24, 16)
    )
    fields = {
        "SPRIG": (SEED / "sprig.svg").read_text(),
        "GARDEN": (SEED / "garden.svg").read_text(),
        "LICENSE": (out / "pocket/RIGHTS.txt").read_text().strip(),
        "CACHE": encoded(out / "pocket" / FONT),
        "EARLY": encoded(out / "first/pocket" / FONT),
        "MAP": json.dumps(chars),
        "LABELS": json.dumps(labels).replace("<", "\\u003c"),
        "TABLE": table,
        "ROW": text,
        "KEY": chars["key"],
        "MUSHROOM": chars["mushroom"],
    }
    for src, dst in (("game.html", "Seed-Library.html"), ("specimen.html", "Mallow-Cache.html")):
        page = (SOURCE / src).read_text()
        for key, value in fields.items():
            page = page.replace(f"%%{key}%%", value)
        (out / dst).write_text(page)


def build(out):
    out.mkdir(parents=True)
    subprocess.run([sys.executable, "-B", SEED / "build.py", out / "first"], check=True)
    first = out / "first/pocket"
    pocket = out / "pocket"
    shutil.copytree(first, pocket)
    sheets(out)

    def run(*args, save=None):
        result = subprocess.run(
            [os.environ.get("GLYPHRY", "glyphry"), *args], cwd=out, text=True, capture_output=True
        )
        if result.returncode:
            raise SystemExit(result.stderr or result.stdout)
        if save:
            (out / save).write_text(result.stdout)
        return json.loads(result.stdout)

    original = (first / FONT).read_bytes()
    current = pocket / FONT
    for stage in ("day", "night"):
        patch = f"{stage}.patch"
        run("propose", "pocket", "--icons", f"{stage}/list.json", save=patch)
        review = run(
            "icons", "pocket", patch, "--proof", f"{stage}.html", save=f"{stage}-review.json"
        )
        run("preview", "pocket", patch, "--fonts", f"{stage}-trial")
        trial = out / f"{stage}-trial" / FONT
        assert current.read_bytes() == original
        assert hashlib.sha256(trial.read_bytes()).hexdigest() == review["sha256"]
        edits = {i["name"]: i["change"] for i in review["icons"] if "change" in i}
        if stage == "day":
            assert len(edits) == 8 and set(edits.values()) == {"source"}
            assert trial.read_bytes() == original
        else:
            assert edits == {"key": "redrawn", "mushroom": "added"}
            chars = review["map"]
            diff = run("compare", current, trial, save="comparison.json")
            assert diff["changes"] == {
                "added": [chars["mushroom"]],
                "redrawn": [chars["key"]],
                "removed": [],
                "metrics": [],
            }, diff
            assert diff["unchanged"] == 8  # seven icons and the space
        run("apply", "pocket", patch)
        assert current.read_bytes() == trial.read_bytes()

    # The game uses the accepted names and labels. It doesn't allocate codes.
    report = run("icons", "pocket", save="icons.json")
    assert report["sha256"] == hashlib.sha256(current.read_bytes()).hexdigest()
    assert len(report["icons"]) == 9
    config = json.loads((pocket / "project.json").read_text())
    text = "".join(report["map"][item["name"]] for item in report["icons"])
    assert config["draft"] and config["tabular"] == text and config["required"] == " " + text
    for icon in report["icons"]:
        assert icon["advance"] == 840
        name = icon["name"]
        source = out / ("night" if name in ("key", "mushroom") else "day") / f"{name}.svg"
        assert (pocket / "art" / icon["file"]).read_bytes() == source.read_bytes()
    run("redraw", "pocket", "@key", "reopened.svg")
    assert (out / "reopened.svg").read_bytes() == (SOURCE / "key.svg").read_bytes()
    assert (pocket / "RIGHTS.txt").read_bytes() == (first / "RIGHTS.txt").read_bytes()
    pages(out, report, text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="a new directory")
    if not __debug__:
        parser.error("Use a Python interpreter with assertions enabled")
    build(parser.parse_args().output.resolve())
