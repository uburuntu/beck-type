"""Optional independent SVG editor round trip. Uses Inkscape 1.4."""

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from replay import HERE, run

SVG = "{http://www.w3.org/2000/svg}"


def edit(root):
    project = root / "editor"
    original = run("unpack", root / "Shoal.html", project)
    before = root / "editor-base.svg"
    run("redraw", project, "--sheet", before)
    grid = root / "editor-grid.svg"
    plain = root / "editor-plain.svg"
    moved = root / "editor-moved.svg"
    board = run("board", project, "--sheet", grid)
    subprocess.run(["inkscape", grid, "--export-plain-svg", "-o", plain], check=True)
    assert run("board", project, plain)["panels"] == board["panels"]
    checked = run(
        "sketch",
        project,
        plain,
        "--from",
        before,
        "--strict",
        "--proof",
        root / "editor-plain.png",
    )
    assert checked["candidate_sha256"] == original["sha256"]

    # The editor supplies the id. Move the actual path inside the panel.
    stem = ET.parse(plain).find(f".//{SVG}g[@data-chars='HН']//{SVG}path")
    assert stem is not None and stem.attrib["id"]
    subprocess.run(
        [
            "inkscape",
            plain,
            f"--actions=select-by-id:{stem.attrib['id']};transform-translate:1,0",
            "--export-plain-svg",
            "-o",
            moved,
        ],
        check=True,
    )
    patch = root / "editor.patch"
    run(
        "sketch",
        project,
        moved,
        "--from",
        before,
        "--strict",
        "--proof",
        root / "editor-moved.png",
        "--samples",
        HERE / "change.json",
        "--patch",
        patch,
    )
    assert run("apply", project, patch)["protected"] == 148
    assert (project / "art/u0030.svg").read_bytes() == (
        HERE / "diamond.svg"
    ).read_bytes()
    run("build", project)
    diff = run("compare", root / "manual/Shoal.ttf", project / "Shoal.ttf")
    assert diff["changes"] == {
        "added": [],
        "removed": [],
        "redrawn": ["H", "Н"],
        "metrics": ["H", "Н"],
    }
    assert diff["metric_details"] == {
        ch: {"advance": [546, 546], "left_side_bearing": [54, 62]} for ch in "HН"
    }
    print(
        "Plain SVG round trip held all 150 mappings. Moving one path changed only H and Н."
    )


if __name__ == "__main__":
    edit(Path(sys.argv[1]))
