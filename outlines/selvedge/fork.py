"""Shorten the point in the bolder sizes in an independent Designspace fork."""

import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

from ufoLib2 import Font


def shorten(path):
    with Font.open(path, lazy=False) as font:
        changed = set()
        for g in font:
            if g.unicode is None:
                continue
            letter = chr(g.unicode)
            if unicodedata.normalize("NFD", letter)[0] not in "EFЕ":
                continue
            changed.add(letter)
            points = [
                p for c in g.contours for p in c.points if (p.x, p.y) == (508, 363)
            ]
            assert len(points) == 1 and points[0].type == "line"
            points[0].x -= 24
        assert set("EFЕЁ") <= changed
        assert len(changed) in (4, 15)
        font.save(path, overwrite=True)


def fork(root):
    src = root / "Reopened/Cuts/Sources"
    dest = root / "Independent"
    shutil.copytree(src, dest)
    for stage in ["Original", "Short"]:
        if stage == "Short":
            shorten(dest / "Bold.ufo")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "fontmake",
                "-m",
                dest / "Family.designspace",
                "-o",
                "variable",
                "--output-path",
                root / f"{stage}.ttf",
            ],
            check=True,
        )


if __name__ == "__main__":
    fork(Path(sys.argv[1]).resolve())
