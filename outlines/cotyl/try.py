"""Bundle the two synthetic revisions for a private visit without installing Glyphry."""

import base64
import json
import sys
from hashlib import sha256
from pathlib import Path

from fontTools.ttLib import TTFont
from replay import HERE, ORIGINAL, REVISED


def encode(file):
    return base64.b64encode(file.read_bytes()).decode("ascii")


def build(root):
    template = (HERE / "try.html").read_text()
    plan = json.loads((HERE / "revision.json").read_bytes())
    fonts = []
    for cut, kit, expected in [
        ("Initial", "Handoff", ORIGINAL),
        ("Recipient", "Revised", REVISED),
    ]:
        path = root / cut / "Cotyl.ttf"
        assert sha256(path.read_bytes()).hexdigest() == expected
        with TTFont(path) as tt:
            chars = list(tt.getBestCmap())
        fonts.append(
            {
                "kit": encode(root / (kit + ".html")),
                "characters": chars,
                "sha256": expected,
            }
        )
        template = template.replace("@" + cut + "@", encode(path))
    for name in ("Moon", "Ember", "grain"):
        template = template.replace(
            "@" + name + "@", encode(HERE / "packet" / (name + ".svg"))
        )
    data = {"cuts": fonts, "redrawn": [ord(c) for c in plan["redrawn"]]}
    template = template.replace("@DATA@", json.dumps(data, separators=(",", ":")))
    (root / "Try.html").write_text(template)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
