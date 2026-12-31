"""Build the private Mallow Cache font and two self-contained HTML pages."""

import argparse
import base64
import json
import os
from pathlib import Path
import subprocess

SOURCE = Path(__file__).resolve().parent
ICONS = ("key", "sprout", "packet", "can", "lantern", "bee", "ribbon", "flask")
NAMES = ("Brass key", "Sprout", "Seeds", "Water can", "Lantern", "Bumblebee", "Ribbon", "Sun dew")
TEXT = "".join(chr(0xE120 + i) for i in range(len(ICONS)))
LANTERN = TEXT[4]
FONT = Path("MallowCache.ttf")


def specimen():
    header = (
        "<tr><th>Size</th>"
        + "".join(
            f"<th>{name}<code>U+{ord(char):04X}</code></th>" for name, char in zip(NAMES, TEXT)
        )
        + "</tr>"
    )
    return header + "".join(
        f'<tr style="--s:{px}px"><th>{px} px</th>'
        + "".join(f"<td>{char}</td>" for char in TEXT)
        + "</tr>"
        for px in (96, 64, 40, 24, 16)
    )


def html(out):
    def encoded(path):
        return base64.b64encode(path.read_bytes()).decode("ascii")

    fields = {
        "SPRIG": (SOURCE / "sprig.svg").read_text(),
        "GARDEN": (SOURCE / "garden.svg").read_text(),
        "TABLE": specimen(),
        "ROW": TEXT,
        "LICENSE": (out / "pocket/RIGHTS.txt").read_text().strip(),
        "CACHE": encoded(out / "pocket" / FONT),
        "EARLY": encoded(out / "before" / FONT),
    }
    assert fields["LICENSE"] == (SOURCE / "RIGHTS.txt").read_text().strip()
    for src, dst in (("game.html", "Seed-Library.html"), ("specimen.html", "Mallow-Cache.html")):
        doc = (SOURCE / src).read_text()
        for name, value in fields.items():
            doc = doc.replace("%%" + name + "%%", value)
        (out / dst).write_text(doc)


def build(out):
    out.mkdir(parents=True)

    def run(*args, save=None):
        cmd = [str(arg) for arg in args]
        proc = subprocess.run(
            [os.environ.get("GLYPHRY", "glyphry"), *cmd],
            cwd=out,
            capture_output=True,
            text=True,
        )
        if proc.returncode:
            raise SystemExit(proc.stderr or proc.stdout)
        result = json.loads(proc.stdout)
        if save:
            (out / save).write_text(proc.stdout)
        return result

    run("init", "pocket", "Mallow Cache", "--outline", "--empty")
    files = [SOURCE / "sketches" / (name + ".svg") for name in ICONS]
    run("prepare", "pocket", "ready", *files, "--unite", "--cutout", "white", save="prepared.json")
    additions = []
    for char, page in zip(TEXT, files):
        additions.extend(("--add", char, "ready/" + page.name))
    run("propose", "pocket", *additions, "--tabular", TEXT, save="first.patch")
    run("preview", "pocket", "first.patch", "--fonts", "before")
    run("apply", "pocket", "first.patch")
    first = out / "before" / FONT
    current = out / "pocket" / FONT
    assert current.read_bytes() == first.read_bytes()
    run(
        "prepare",
        "pocket",
        "change",
        SOURCE / "redraw/lantern.svg",
        "--unite",
        "--cutout",
        "white",
        save="changed.json",
    )
    run("propose", "pocket", LANTERN, "change/lantern.svg", save="second.patch")
    run("preview", "pocket", "second.patch", "--fonts", "after")
    run("preview", "pocket", "second.patch", TEXT, "proposed.svg")
    assert current.read_bytes() == first.read_bytes()
    after = out / "after" / FONT
    diff = run("compare", first, after, save="comparison.json")
    assert diff["changes"] == {"added": [], "metrics": [], "redrawn": [LANTERN], "removed": []}
    assert diff["unchanged"] == 8  # seven other icons and the space
    run("apply", "pocket", "second.patch")
    assert current.read_bytes() == after.read_bytes()
    inspection = run("inspect", current, TEXT, save="inspection.json")
    assert [g["advance"] for g in inspection["glyphs"]] == [840] * 8
    html(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="a new directory")
    if not __debug__:
        parser.error("Use a Python interpreter with assertions enabled")
    build(parser.parse_args().output.resolve())
