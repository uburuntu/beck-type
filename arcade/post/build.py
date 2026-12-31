"""Compile the editable Sprigpost family and bundle Pine Post as one offline HTML file."""

import argparse
import base64
import json
import shutil
import subprocess
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def fonts(binary):
    """Compile only source files. Use this build's stylesheet and both named exports."""
    with TemporaryDirectory() as scratch:
        project = Path(scratch)
        for name in ("project.json", "family.json", "RIGHTS.txt"):
            shutil.copyfile(HERE / "fonts" / name, project / name)
        result = json.loads(subprocess.check_output([binary, "build", project]))
        directory = project / result["directory"]
        css = (directory / "family.css").read_text(encoding="utf-8")
        for style in ("Regular", "Bold"):
            filename = result["styles"][style]["file"]
            url = "./" + filename
            if filename != f"Sprigpost-{style}.ttf" or css.count(url) != 1:
                raise ValueError(f"Missing Sprigpost {style} in the family export")
            data = base64.b64encode((directory / filename).read_bytes()).decode("ascii")
            css = css.replace(url, "data:font/ttf;base64," + data)
        notice = (directory / result["notice"]).read_text(encoding="utf-8").strip()
        return css, notice


def build(binary):
    document = (HERE / "page.html.in").read_text(encoding="utf-8")
    css, notice = fonts(binary)
    document = document.replace("@FONTS@", css).replace("@NOTICE@", escape(notice))
    for marker, source in (("STYLE", "game.css"), ("FOREST", "forest.js"), ("SCRIPT", "game.js")):
        document = document.replace("@" + marker + "@", (HERE / source).read_text(encoding="utf-8"))
    return document


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="New offline game page")
    parser.add_argument("--binary", default="glyphry")
    args = parser.parse_args()
    page = build(args.binary)
    with args.html.open("x", encoding="utf-8") as output:
        output.write(page)
