"""Run with ufoLib2 + fontmake in a separate environment."""

import shutil
import subprocess
import sys
from pathlib import Path

from ufoLib2 import Font

root = Path(sys.argv[1]).resolve()
dest = root / "Independent"
shutil.copytree(root / "Cuts/Sources", dest)
for cut in ["reopened", "edited"]:
    if cut == "edited":
        # The lower-right tail of Bold Q should descend 28 units further.
        path = dest / "Bold.ufo"
        with Font.open(path, lazy=False) as font:
            glyph = next(g for g in font if g.unicode == ord("Q"))
            tail = [p for p in glyph.contours[0].points if p.y == -85]
            assert len(tail) == 2
            for point in tail:
                point.y -= 28
            font.save(path, overwrite=True)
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
            root / f"{cut}.ttf",
        ],
        check=True,
    )
