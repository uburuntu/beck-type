"""Embed the two Splish Splash builds in a private offline proof."""

import argparse
from base64 import b64encode
from html import escape
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent


def render(template, project, notice):
    font = (project / "SplishSplash.ttf").read_bytes()
    uri = "data:font/ttf;base64," + b64encode(font).decode("ascii")
    source = (HERE / template).read_text(encoding="utf-8")
    return source.replace("{{FONT}}", uri).replace("{{NOTICE}}", escape(notice))


def proof(root):
    first, final = root / "first", root / "final"
    notice = (final / "RIGHTS.txt").read_text(encoding="utf-8").strip()
    if not notice:
        raise ValueError("Empty draft rights notice")
    svg = render("art.svg.in", final, notice)
    ElementTree.fromstring(svg)
    html = render("label.html.in", first, notice).replace("{{ART}}", svg)
    outputs = {root / "label.svg": svg, root / "label.html": html}
    for path in outputs:
        if path.exists():
            raise FileExistsError(f"Already exists: {path}")
    for path, content in outputs.items():
        with path.open("x", encoding="utf-8", newline="\n") as output:
            output.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Directory containing first/ and final/")
    proof(parser.parse_args().root)
