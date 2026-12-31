"""Build both visits to Fathom Flora and package the revised Rescue Signal game."""

import argparse
import json
import shutil
import subprocess
import sys
from base64 import b64encode
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PORT = HERE.parent / "port"


def make(binary, root):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    def accept(character, edit):
        patch = root / (edit + ".json")
        drawing = HERE / "edits" / (edit + ".svg")
        patch.write_text(json.dumps(run("propose", project, character, drawing)))
        preview = root / edit
        run("preview", project, patch, "--fonts", preview)
        run("apply", project, patch)
        if font.read_bytes() != (preview / font.name).read_bytes():
            raise ValueError(f"{edit} changed after review")

    project = root / "sub"
    font = project / "FathomFlora.ttf"
    run("init", project, "Fathom Flora", "--from", PORT / "PortPicnic.ttf", PORT / "OFL.txt")
    run("build", project)
    shutil.copyfile(font, root / "before.ttf")
    accept("0", "lantern")

    # The first kit is a complete game, including the artist's lantern drawing.
    src = root / "page"
    first = root / "first"
    src.mkdir()
    shutil.copyfile(font, src / "base.ttf")
    for name in (
        "recipe.json",
        "OFL.txt",
        "CREDITS.txt",
        "reef.css",
        "index.html",
        "dive.js",
        "beacon.svg",
        "edits/lantern.svg",
    ):
        (src / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(HERE / name, src / name)
    subprocess.run([sys.executable, HERE / "scene.py", src], check=True)
    report = run("web", src / "recipe.json", first)
    if len(report["features"]) != 14 or report["mappings"] != 576:
        raise ValueError("The first kit lost features or coverage")

    # Bring the next approved drawing and an extra source asset into the
    # working copy. Keep the first kit untouched for visual comparison.
    accept("7", "hook")
    working = root / "working"
    shutil.copytree(first, working)
    shutil.copyfile(HERE / "edits/hook.svg", working / "edits/hook.svg")
    recipe = working / "recipe.json"
    choices = json.loads(recipe.read_bytes())
    choices["preview_files"].append("edits/hook.svg")
    recipe.write_text(json.dumps(choices, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    final = root / "rescue"
    result = run("web-update", recipe, project, "7", final)
    if result["working_copy"] != {
        "recipe_edited": True,
        "preview_added": ["edits/hook.svg"],
        "preview_edited": [],
    }:
        raise ValueError("Unexpected changes to the page")
    kit = result["kit"]
    if kit["features"] != report["features"] or not kit["within_budget"]:
        raise ValueError("Check the delivered features and budget")
    for file in [*choices["preview_files"], "font.css", "OFL.txt"]:
        if (working / file).read_bytes() != (final / file).read_bytes():
            raise ValueError(f"{file} did not survive the update")
    for kind, file in (("ttf", "base.ttf"), ("woff2", "font.woff2")):
        review = result[kind]
        if review["unchanged"] != 575 or review["changes"]["redrawn"] != ["7"]:
            raise ValueError(f"Unexpected {kind} change")
        samples = run("compare-text", first / file, final / file, "--samples", HERE / "labels.json")
        if not samples["matches"]:
            raise ValueError(f"Positioning changed in the {kind} labels")
        result[kind]["samples"] = samples["checked"]
    (root / "review.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"{kit['mappings']} mappings, {len(kit['features'])} features, {kit['bytes']} WOFF2 bytes. "
        f"Both formats matched {result['woff2']['samples']} label placements."
    )
    return final


def standalone(kit):
    """Inline this game's explicit resources, including the credits and complete notice."""

    def read(name):
        return (kit / name).read_text(encoding="utf-8")

    def url(name, mime="image/svg+xml"):
        return "data:" + mime + ";base64," + b64encode((kit / name).read_bytes()).decode("ascii")

    page = read("index.html")
    for file in ("font.css", "reef.css"):
        page = page.replace(
            f'<link rel="stylesheet" href="./{file}">', "<style>\n" + read(file) + "</style>"
        )
    page = page.replace("url('font.woff2')", "url('" + url("font.woff2", "font/woff2") + "')")
    for file in ("garden.svg", "pilots.svg", "beacon.svg"):
        page = page.replace("./" + file, url(file))
    page = page.replace(
        '<script src="./dive.js"></script>', "<script>\n" + read("dive.js") + "</script>"
    )
    for name in ("CREDITS.txt", "OFL.txt"):
        page = page.replace(f'<a href="{name}">{name}</a>', escape(read(name)))
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument(
        "--keep", type=Path, help="New directory for the editable project, both kits and comparison"
    )
    parser.add_argument("--binary", default="glyphry")
    args = parser.parse_args()
    if args.html.exists():
        parser.error("Choose a new HTML filename")
    if args.keep:
        args.keep.mkdir()
        game = standalone(make(args.binary, args.keep))
    else:
        with TemporaryDirectory() as tmp:
            game = standalone(make(args.binary, Path(tmp)))
    with args.html.open("xb") as output:
        output.write(game.encode("utf-8"))
