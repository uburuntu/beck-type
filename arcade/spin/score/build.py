"""Compare five score fonts, detaching and refining 0 in a temporary Spin Star copy."""

import argparse
import json
import subprocess
from base64 import b64encode
from html import escape
from pathlib import Path
from shutil import copyfile, copytree
from tempfile import TemporaryDirectory

from artwork import mascot, pixel_art

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / "outlines/spin"


def make_fonts(binary, root):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    def proposal(name, *edits):
        patch = root / f"{name}.json"
        patch.write_bytes(subprocess.check_output([binary, "propose", project, *edits]))
        return patch

    # Start with the game's accepted T, then give the dot on ! two clipped corners.
    project = copytree(SOURCE / "project", root / "type")
    run("build", project)
    run("apply", project, proposal("kick", "TТ", SOURCE / "kick.svg"))
    art = project / "art"
    outline = project / "outline.json"
    groups = json.loads(outline.read_bytes())["drawings"]
    copyfile(HERE / "bang.svg", art / groups["!"])
    face = project / run("build", project)["file"]
    original = copyfile(face, root / "original.ttf")
    protected = {p: p.read_bytes() for p in art.glob("*.svg")}
    notice = (project / "RIGHTS.txt").read_bytes()
    fonts = {"Original": original.read_bytes()}

    chars = json.loads((project / "project.json").read_bytes())["required"]
    assert len(chars) == len(set(chars)) == 21
    pairs = root / "pairs.json"
    pairs.write_text(json.dumps([a + b for a in chars for b in chars]), encoding="utf-8")
    labels = SOURCE / "labels.json"
    for name, label in [
        ("dot", "Dot"),
        ("bolt", "Bolt"),
        ("slash", "Slash"),
        ("fine", "Fine slash"),
    ]:
        # Only Slash is accepted from the three competing proposals. Refine it in place.
        target = ["0"] if name == "fine" else ["--detach", "0"]
        before = face.read_bytes(), outline.read_bytes()
        patch = proposal(name, *target, HERE / f"{name}.svg")
        preview = root / name
        trial = run("preview", project, patch, "--fonts", preview)
        candidate = preview / trial["file"]
        assert (preview / trial["notice"]).read_bytes() == notice
        diff = run("compare", original, candidate)
        assert diff["changes"] == {"added": [], "removed": [], "redrawn": ["0"], "metrics": []}
        assert diff["unchanged"] == 20 and "line_metrics" not in diff
        layout = run("compare-text", original, candidate, "--samples", pairs)
        assert layout["matches"] and layout["checked"] == 441
        check = run("compare-text", original, candidate, "--samples", labels)
        assert check["matches"] and check["advances"] == [[2700, 2700], [3400, 3400], [4200, 4200]]
        fit = run("clearance", project, patch, "--samples", labels)
        assert not fit["concerns"] and not fit["protected_scores_moved"]
        assert fit["candidate_sha256"] == trial["sha256"] == diff["after_sha256"]
        assert before == (face.read_bytes(), outline.read_bytes())
        fonts[label] = candidate.read_bytes()
        if name in ("slash", "fine"):
            accepted = run("apply", project, patch)
            assert accepted["sha256"] == trial["sha256"] and face.read_bytes() == fonts[label]
            rebuilt = run("build", project)
            assert rebuilt["sha256"] == trial["sha256"]
            assert face.read_bytes() == fonts[label]
            current = json.loads(outline.read_bytes())["drawings"]
            assert current["OО"] == groups["OО0"] and current["TТ"] == groups["TТ"]
            assert (art / current["0"]).read_bytes() == (HERE / f"{name}.svg").read_bytes()
            assert all(path.read_bytes() == data for path, data in protected.items())
    return fonts, notice.decode("utf-8")


def render(fonts, notice):
    styles, buttons = [], []
    for i, (label, data) in enumerate(fonts.items()):
        src = b64encode(data).decode("ascii")
        styles.append(
            f'@font-face{{font-family:spin{i};src:url(data:font/ttf;base64,{src}) format("truetype")}}'
        )
        active = str(label == "Fine slash").lower()
        buttons.append(
            f'<button type="button" aria-pressed="{active}">'
            f'<span style="font-family:spin{i}" aria-hidden="true">0</span>{label}</button>'
        )
    page = (HERE / "card.html.in").read_text(encoding="utf-8")
    for marker, data in [
        ("{{FONTFACES}}", "\n".join(styles)),
        ("{{BUTTONS}}", "\n".join(buttons)),
        ("{{CITY}}", pixel_art()),
        ("{{CATSPRITE}}", mascot()),
        ("{{NOTICE}}", escape(notice.strip())),
    ]:
        assert page.count(marker) == 1 and data
        page = page.replace(marker, data)
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="New offline score card")
    parser.add_argument("--binary", default="glyphry")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        page = render(*make_fonts(args.binary, Path(tmp)))
    with args.html.open("x", encoding="utf-8") as f:
        f.write(page)
