"""Exercise a private second edit and prove it reaches only the lantern cell."""

import json
from pathlib import Path
from shutil import copy2
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from PIL import Image, ImageChops

GAME = Path(__file__).resolve().parent
HEART = (
    "M420 551 C380 513 262 434 262 345 C262 263 359 244 420 321 "
    "C481 244 578 263 578 345 C578 434 460 513 420 551Z"
)


def glyphry(*args):
    return run(["glyphry", *args], check=True, stdout=PIPE).stdout


def capture(target):
    run(
        [
            "godot",
            "--path",
            target,
            "--audio-driver",
            "Dummy",
            "--",
            "--check",
            "--proof",
            "--only-first",
        ],
        check=True,
    )
    with Image.open(target / "proof" / "satchel.png") as img:
        return img.convert("RGB")


def redraw(accepted, tmp):
    # All ink is edited on the exported page in the temporary directory.
    before = json.loads(glyphry("icons", accepted))
    if before != json.loads((GAME / "fonts/icons.json").read_bytes()):
        sys.exit("Stage the same accepted project first.")
    original = capture(GAME)
    page = tmp / "lantern.svg"
    glyphry("redraw", accepted, "@lantern", page)
    tree = ElementTree.parse(page)
    (cutout,) = tree.findall(".//*[@fill='white']")
    cutout.set("d", HEART)
    ElementTree.register_namespace("", "http://www.w3.org/2000/svg")
    tree.write(page, encoding="utf-8")
    patch = tmp / "heart.patch"
    patch.write_bytes(glyphry("propose", accepted, "@lantern", page))
    font_dir = tmp / "fonts"
    glyphry("preview", accepted, patch, "--fonts", font_dir)
    after = json.loads(glyphry("icons", accepted, patch))
    if before["map"] != after["map"] or before["sha256"] == after["sha256"]:
        sys.exit("Expected a different font and identical name bindings.")
    (font_dir / "icons.json").write_text(json.dumps(after))
    for item in ("PortPicnic.ttf", "PortPicnic-OFL.txt"):
        copy2(GAME / "fonts" / item, font_dir)
    for item in ("game.gd", "bay.gd", "check.gd", "main.tscn", "project.godot"):
        copy2(GAME / item, tmp)
    (tmp / "proof").mkdir()
    revised = capture(tmp)
    changed = ImageChops.difference(original, revised)
    bounds = changed.getbbox()
    if not bounds or not (
        550 <= bounds[0] < bounds[2] <= 593 and 218 <= bounds[1] < bounds[3] <= 258
    ):
        sys.exit(f"Expected visible change only inside lantern, got {bounds}")
    crop = changed.crop(bounds)
    print(
        sum(any(crop.getpixel((x, y))) for x in range(crop.width) for y in range(crop.height)),
        "pixels changed at",
        bounds,
    )
    copy2(tmp / "proof/satchel.png", GAME / "proof/heart.png")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 redraw.py MALLOW_PROJECT")
    with TemporaryDirectory(dir=GAME) as temp:
        redraw(Path(sys.argv[1]).resolve(), Path(temp))
