"""Build a standalone Sugar Lamp sign, optionally replaying the Studio revision."""

import argparse
import base64
import html
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SAMPLE = "SUGAR LAMP ☕ САХАРНЫЙ ФОНАРЬ"


def revise(run, project, first):
    patch = project / "family.patch"
    proposal = run("propose", project, HERE / "revision.json")
    patch.write_text(json.dumps(proposal, ensure_ascii=False), encoding="utf8")
    preview = run("preview", project, patch, SAMPLE, project / "review.svg")
    for style, face in preview["styles"].items():
        if face.pop("sample")["shaped_missing"]:
            raise ValueError(f"{style} cannot draw the review text")
    applied = run("apply", project, patch)
    if applied != preview:
        raise ValueError("Preview and apply disagree")

    rebuilt = run("build", project)
    if rebuilt["directory"] != applied["directory"]:
        raise ValueError("Rebuilding changed the export")
    for style, face in rebuilt["styles"].items():
        old = project / first["directory"] / first["styles"][style]["file"]
        new = project / rebuilt["directory"] / face["file"]
        diff = run("compare", old, new)
        targets = ["A", "А", "☕"] if style == "Regular" else ["A", "А"]
        if diff["changes"] != {"redrawn": targets, "added": [], "removed": [], "metrics": []}:
            raise ValueError(f"Unexpected changes in {style}: {diff['changes']}")
        if diff["after_sha256"] != applied["styles"][style]["sha256"]:
            raise ValueError(f"{style} differs from the reviewed font")
    return rebuilt


def build(binary, revised=False):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    with TemporaryDirectory() as scratch:
        project = Path(scratch)
        for name in ("family.json", "project.json", "RIGHTS.txt"):
            shutil.copyfile(HERE / "fonts" / name, project / name)
        report = run("build", project)
        if revised:
            report = revise(run, project, report)
        export = project / report["directory"]
        css = (export / "family.css").read_text(encoding="utf8")
        for style in ("Regular", "Bold", "Italic", "BoldItalic"):
            font = export / report["styles"][style]["file"]
            source = f'url("./{font.name}")'
            if css.count(source) != 1:
                raise ValueError(f"Expected one CSS source for {font.name}")
            data = base64.b64encode(font.read_bytes()).decode("ascii")
            css = css.replace(source, f'url("data:font/ttf;base64,{data}")')
        notice = (export / report["notice"]).read_text(encoding="utf8")

    page = (HERE / "sign.html.in").read_text(encoding="utf8")
    page = page.replace("{{rights}}", html.escape(notice)).replace("/* family.css */", css)
    for name in ("sign.css", "art.js"):
        page = page.replace(f"/* {name} */", (HERE / name).read_text(encoding="utf8"))
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="new offline sign page")
    parser.add_argument("--binary", default="glyphry", help="path to the Glyphry CLI")
    parser.add_argument("--revised", action="store_true", help="apply and check the second edition")
    args = parser.parse_args()
    if args.html.exists():
        parser.error(f"Choose a new file. {args.html} already exists.")
    page = build(args.binary, args.revised)
    with args.html.open("x", encoding="utf8", newline="\n") as output:
        output.write(page)
    if args.revised:
        print("Preview, apply and rebuild agreed. Nine redraws, no changed metrics.")
    print(args.html)
