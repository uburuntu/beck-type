"""Build both cuts of Berry Rally and embed a complete offline game."""

import argparse
import base64
import html
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def build(binary):
    with TemporaryDirectory() as scratch:
        project = Path(scratch)
        for name in ("project.json", "family.json", "RIGHTS.txt"):
            shutil.copyfile(HERE / "fonts" / name, project / name)
        result = subprocess.run([binary, "build", project], stdout=subprocess.PIPE, check=True)
        report = json.loads(result.stdout)
        export = project / report["directory"]
        css = (export / "family.css").read_text(encoding="utf8")
        for style in ("Regular", "Italic"):
            name = report["styles"][style]["file"]
            data = base64.b64encode((export / name).read_bytes()).decode("ascii")
            source = f'url("./{name}")'
            if css.count(source) != 1:
                raise ValueError(f"Expected one CSS source for {name}")
            css = css.replace(source, f'url("data:font/ttf;base64,{data}")')
        notice = (export / report["notice"]).read_text(encoding="utf8")
    template = (HERE / "game.html").read_text(encoding="utf8")
    page = template.replace("/* family.css */", css).replace("{{rights}}", html.escape(notice))
    for name in ("scene.js", "race.js"):
        script = (HERE / name).read_text(encoding="utf8")
        page = page.replace(f'<script src="{name}"></script>', f"<script>\n{script}</script>")
    return page, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="new offline game page")
    parser.add_argument("--binary", default="glyphry", help="path to the Glyphry CLI")
    args = parser.parse_args()
    page, report = build(args.binary)
    with args.html.open("x", encoding="utf8") as output:
        output.write(page)
    print(json.dumps({"html": str(args.html), "styles": report["styles"]}, ensure_ascii=False))
