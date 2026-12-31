"""Build the editable Knotbit font and embed a complete offline puzzle."""

import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "source"
FONT = HERE.parents[1] / "outlines/knotbit/fonts"


def compile_font(binary):
    with TemporaryDirectory() as tmp:
        project = Path(tmp) / "fonts"
        shutil.copytree(FONT, project)
        result = json.loads(subprocess.check_output([binary, "build", project]))
        data = (project / result["file"]).read_bytes()
        if sha256(data).hexdigest() != result["sha256"]:
            raise SystemExit("Font differs from the build report")
        return data


def build(data):
    html = (SOURCE / "index.html").read_text(encoding="utf-8")
    for name in ["game.js", "style.css", "symbols.svg", "meadow.svg", "garden.svg", "postie.svg"]:
        path = SOURCE / name
        key = path.stem if path.suffix == ".svg" else path.suffix[1:]
        html = html.replace("%%" + key.upper() + "%%", path.read_text(encoding="utf-8"))
    return html.replace("%%FONT%%", b64encode(data).decode("ascii"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="new offline game page")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--binary", default="glyphry", help="path to the Glyphry CLI")
    group.add_argument("--font", type=Path, help="use a prebuilt Knotbit TTF")
    args = parser.parse_args()
    data = args.font.read_bytes() if args.font else compile_font(args.binary)
    page = build(data)
    with args.html.open("x", encoding="utf-8") as output:
        output.write(page)
    print(json.dumps({"html": str(args.html), "font_sha256": sha256(data).hexdigest()}))
