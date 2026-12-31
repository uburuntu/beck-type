"""Rebuild the standalone game and optical proof. Standard library only."""

from base64 import b64encode
from hashlib import sha256
from html import escape
import argparse
import os
import subprocess
import json
from pathlib import Path


def load(file):
    return Path(file).read_text(encoding="utf-8")


def render(template, output, **values):
    html = load(template)
    for key, val in values.items():
        tag = "{{" + key + "}}"
        if tag not in html:
            raise ValueError(f"Missing placeholder {tag} in {template}")
        html = html.replace(tag, val)
    Path(output).write_text(html, encoding="utf-8")


def get_font(root, index, notice):
    inventory = json.loads(load(index))
    ttf = Path(root, "Nightline.ttf").read_bytes()
    if sha256(ttf).hexdigest() != inventory["sha256"]:
        raise ValueError(f"Refresh {index} with glyphry icons to match the TTF")
    if load(root + "/RIGHTS.txt") != notice:
        raise ValueError("The rights notice differs between copies")
    return b64encode(ttf).decode(), inventory["map"]


def proof(font, icons, notice):
    before, old = get_font("original", "proof/before.json", notice)
    sizes = (16, 20, 24, 32, 48, 96)

    def label(key):
        return key.replace("-", " ").capitalize()

    def badge(key, size, original=False):
        symbol = (old if original else icons)[key]
        face = "First" if original else "Last"
        return f'<span style="font:{size}px {face}" aria-label="{label(key)}">{symbol}</span>'

    def row(name, stage, first=False):
        cells = "".join(badge(name, size, first) for size in sizes)
        return f"<div><strong>{label(name)}<br><small>{stage}</small></strong>{cells}</div>"

    grid = "<div><strong>Symbol</strong>" + "".join(f"<b>{s} px</b>" for s in sizes) + "</div>"
    grid += (
        row("planetarium", "BEFORE", True)
        + row("planetarium", "AFTER")
        + row("harbor-light", "NEW")
    )
    ticket = ["teahouse", "planetarium", "harbor-light", "moon-ferry"]
    render(
        ROOT / "src/proof.html",
        "proof/comparison.html",
        BEFORE=before,
        FONT=font,
        NOTICE=escape(notice),
        GRID=grid,
        TICKET=badge("departure", 16).join(badge(key, 16) for key in ticket),
        SET="".join(badge(key, 36) for key in sorted(icons, key=icons.get)),
        ICONS=json.dumps(icons, sort_keys=True),
    )


def render_game(notice, trial):
    root, index = ("trial", "proof/trial.json") if trial else ("project", "proof/after.json")
    font, icons = get_font(root, index, notice)
    render(
        ROOT / "src/play.html",
        "Last-Ferry.html",
        FONT=font,
        NOTICE=escape(notice),
        ICONS=json.dumps(icons, sort_keys=True),
        ART=load(ROOT / "src/harbor.svg"),
        GAME=load(ROOT / "src/game.js"),
        TRIPS=load(ROOT / "src/routes.json"),
        SCENERY=load(ROOT / "src/scenery.js"),
        STYLE=load(ROOT / "src/style.css"),
    )
    if not trial:
        proof(font, icons, notice)


ROOT = Path(__file__).resolve().parent


def glyphry(*args, save=None):
    out = subprocess.check_output(["glyphry", *args])
    if save:
        Path(save).write_bytes(out)
    return json.loads(out)


def same(first, second):
    if Path(first).read_bytes() != Path(second).read_bytes():
        raise ValueError(f"Mismatch between {first} and {second}")


def replay(handoff):
    Path("proof").mkdir()
    glyphry("unpack", handoff, "original")
    incoming = glyphry("unpack", handoff, "project")
    before = glyphry("icons", "original", save="proof/before.json")
    assert before["sha256"] == incoming["sha256"] and incoming["icons"] == 12
    same(ROOT / "RIGHTS.txt", "project/RIGHTS.txt")
    same("original/RIGHTS.txt", "project/RIGHTS.txt")
    notice = load(ROOT / "RIGHTS.txt")
    Path("RIGHTS.txt").write_text(notice)
    edits = ROOT / "edits"
    patch = "trip.patch"
    glyphry("propose", "project", "--icons", edits / "list.json", save=patch)
    trial = glyphry(
        "icons", "project", patch, "--proof", "proof/trial.html", save="proof/trial.json"
    )
    glyphry("preview", "project", patch, "--fonts", "trial")
    same("trial/RIGHTS.txt", "RIGHTS.txt")
    names = trial["map"]
    assert before["map"].items() <= names.items() and len(names) == 13
    changes = glyphry(
        "compare", "original/Nightline.ttf", "trial/Nightline.ttf", save="proof/changes.json"
    )
    planet = names["planetarium"]
    assert changes["changes"] == dict(
        added=[names["harbor-light"]], redrawn=[planet], metrics=[planet], removed=[]
    )
    assert changes["metric_details"][planet] == {
        "advance": [880, 880],
        "left_side_bearing": [25, 18],
    }
    assert changes["unchanged"] == 12
    render_game(notice, True)
    proposed = Path("Last-Ferry.html").read_bytes()
    glyphry("apply", "project", patch)
    glyphry("build", "project")
    same("trial/Nightline.ttf", "project/Nightline.ttf")
    after = glyphry("icons", "project", save="proof/after.json")
    assert trial["sha256"] == after["sha256"] and names == after["map"]
    render_game(notice, False)
    assert Path("Last-Ferry.html").read_bytes() == proposed
    # Hand back a second single file. Reopen it by name, including the
    # original cutout color, curved edges and private-use assignments.
    glyphry("pack", "project", "Ferry.html")
    glyphry("unpack", "Ferry.html", "return")
    same("project/Nightline.ttf", "return/Nightline.ttf")
    same("project/RIGHTS.txt", "return/RIGHTS.txt")
    assert glyphry("icons", "return") == after
    for key in ("planetarium", "harbor-light"):
        filename = key + ".svg"
        glyphry("redraw", "return", "@" + key, filename)
        same(filename, edits / filename)
    print("All 13 icon names, both handoffs and the game verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path, help="Nightline HTML or JSON from glyphry pack")
    parser.add_argument("output", type=Path, help="New output directory")
    args = parser.parse_args()
    source = args.handoff.resolve()
    args.output.mkdir()
    os.chdir(args.output)
    replay(source)
