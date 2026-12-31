#!/usr/bin/env python3
"""Build one portable HTML document from this source tree and a Glyphry project."""

import argparse
import base64
import html
from pathlib import Path
from source.art import art

ROOT = Path(__file__).resolve().parent / "source"


def build(project, out):
    font = (project / "SplishSplash.ttf").read_bytes()
    notice = (project / "RIGHTS.txt").read_text(encoding="utf-8")
    if notice.strip() != (ROOT.parent / "RIGHTS.txt").read_text(encoding="utf-8").strip():
        raise ValueError("Use the Splish Splash project with its original RIGHTS.txt.")

    def read(path):
        return (ROOT / path).read_text(encoding="utf-8")

    replacements = {
        "STYLES": read("style.css"),
        "ART": art,
        "FONT": base64.b64encode(font).decode("ascii"),
        "SCRIPT": "\n".join(read(f + ".js") for f in ("physics", "levels", "game")),
        "NOTICE": html.escape(notice),
    }
    source = read("game.html")
    for name, value in replacements.items():
        marker = "{{" + name + "}}"
        if source.count(marker) != 1:
            raise ValueError(marker)
        source = source.replace(marker, value)
    with out.open("x", encoding="utf-8", newline="\n") as file:
        file.write(source)
    print(f"Built {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_dir", type=Path)
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    build(args.project_dir, args.html)
