"""Revisit the receipt and game with a redesigned 1, without overwriting the first kit."""

import argparse
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def star(path):
    from fontTools.ttLib import TTFont

    font = TTFont(path)
    glyf = font["glyf"]
    pts, ends, flags = glyf[font.getBestCmap()[49]].getCoordinates(glyf)
    assert len(ends) == 2
    return list(pts[ends[0] + 1 :]), list(flags[ends[0] + 1 :])


def replay(kit, out, binary):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    out.mkdir()
    baseline = kit / "Toovo"
    project = shutil.copytree(baseline, out / "Toovo")
    original = baseline / "Toovo.ttf"
    drawing = HERE / "summit.svg"
    labels = HERE / "samples.json"
    run("redraw", project, "1", out / "lift.svg")
    patch = out / "summit.patch"
    patch.write_text(json.dumps(run("propose", project, "1", drawing)), encoding="utf-8")
    run("preview", project, patch, "--fonts", out / "preview")
    preview = out / "preview" / "Toovo.ttf"
    difference = run("compare", original, preview)
    assert difference["changes"] == dict(added=[], removed=[], redrawn=["1"], metrics=[])
    spacing = run("compare-text", original, preview, "--samples", labels)
    assert spacing["matches"] and spacing["checked"] == 36
    assert run("clearance", project, patch, "--samples", labels)["concerns"] == 0
    assert (out / "lift.svg").read_text().split(" Z", 1)[1] == drawing.read_text().split(" Z", 1)[1]
    assert star(original) == star(preview)
    render(kit, out, original, preview)
    run("apply", project, patch)
    assert (project / "Toovo.ttf").read_bytes() == preview.read_bytes()
    print("Only 1 changed. The star and 36 shaped labels are intact.")


def render(kit, out, original, candidate):
    def encoded(path):
        return base64.b64encode(Path(path).read_bytes()).decode()

    old = encoded(original)
    new = encoded(candidate)
    game = (kit / "Register.html").read_text(encoding="utf-8")
    assert game.count(old) == 1 and game.count("function type(n)") == 1
    (out / "register-summit.html").write_text(game.replace(old, new))
    # Both pages use the exact font file under review.
    cafe = (kit / "Moon-Cafe.html").read_text(encoding="utf-8")
    assert cafe.count(old) == 1
    (out / "Moon-Cafe.html").write_text(cafe.replace(old, new), encoding="utf-8")
    css = (HERE / "proof.css").read_text(encoding="utf-8").replace("@AFTER@", new)
    hero = (HERE / "proof-header.html").read_text(encoding="utf-8")
    rows = [
        (16, "1717171717 1111111111 0101010101", "17:17 11:11 71:17 01:01"),
        (24, "1717171717 1100717110", "17:17 11:11 01:01"),
        (36, "0710710710 111", "17:17 11:11 01:01"),
        (64, "0711 1710", "17:17 11:11"),
    ]

    def pair(text, cssclass, size):
        return f'<div class="pair {cssclass}" style="--px:{size}px"><span class="old">{text}</span><small>{size} px</small><span class="new">{text}</span></div>'

    for k, i in (("paperInk", 1), ("lightInk", 2)):
        hero = hero.replace("@" + k + "@", "\n".join(pair(row[i], k, row[0]) for row in rows))
    proof = (
        game.replace("Night shift · Toovo Moon Café", "Summit · A new 1 for Moon Café")
        .replace("</style>", css + "</style>")
        .replace("<body>", '<body data-face="new" data-size="native">' + hero)
        .replace('<main class="scene">', '<main id="game" class="scene">')
        .replace(
            "Private type trial &nbsp; · &nbsp; Register 64 px &nbsp; · &nbsp; Receipt 36 px",
            "Private type trial &nbsp; · &nbsp; Moon Café",
        )
        .replace("</body>", (HERE / "controls.html").read_text(encoding="utf-8") + "</body>")
    )
    (out / "proof.html").write_text(proof)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", default="glyphry")
    parser.add_argument("--browser", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires assertions. Run without -O.")
    replay(args.kit, args.output, args.binary)
    if args.browser:
        subprocess.run([sys.executable, HERE / "check.py", args.output], check=True)
