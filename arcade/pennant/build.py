"""Build the offline Pennant Bay poster from an edited Glyphry family."""

import argparse
import base64
import html
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def build(binary, project):
    with TemporaryDirectory() as scratch:
        copy = Path(scratch)
        for name in ("family.json", "project.json", "RIGHTS.txt"):
            shutil.copyfile(project / name, copy / name)
        report = json.loads(subprocess.check_output([binary, "build", copy]))
        if report["family"] != "Pennant Bay":
            raise ValueError("Expected the Pennant Bay family")
        export = copy / report["directory"]
        css = (export / "family.css").read_text(encoding="utf8")
        for style in ("Regular", "Bold", "Italic", "BoldItalic"):
            font = export / report["styles"][style]["file"]
            source = f'url("./{font.name}")'
            if css.count(source) != 1:
                raise ValueError(f"Expected one CSS source for {font.name}")
            data = base64.b64encode(font.read_bytes()).decode("ascii")
            css = css.replace(source, f'url("data:font/ttf;base64,{data}")')
        notice = (export / report["notice"]).read_text(encoding="utf8")

    page = (HERE / "poster.html.in").read_text(encoding="utf8")
    return page.replace("/* family.css */", css).replace("{{rights}}", html.escape(notice))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default="glyphry", help="path to the Glyphry CLI")
    parser.add_argument("--project", required=True, type=Path, help="Pennant Bay family directory")
    parser.add_argument("html", type=Path, help="new offline poster page")
    args = parser.parse_args()
    if args.html.exists():
        parser.error(f"Choose a new file. {args.html} already exists.")
    page = build(args.binary, args.project)
    with args.html.open("x", encoding="utf8", newline="\n") as output:
        output.write(page)
    print(args.html)
