#!/usr/bin/env python3
"""Embed a supplied Puffin Pocket TTF and its original notice in an offline game."""

import argparse
import base64
import html
from pathlib import Path


def build(font, rights, out):
    source = Path(__file__).resolve().parent
    raw = font.read_bytes()
    if raw[:4] != bytes.fromhex("00010000"):
        raise ValueError("Expected a TrueType .ttf file")
    notice = rights.read_bytes()
    if not notice.strip():
        raise ValueError("A nonempty rights notice is required")
    page = (source / "page.html").read_text(encoding="utf8")
    for tag, filename in (
        ("STYLE", "style.css"),
        ("MIRI", "miri.svg"),
        ("ART", "art.js"),
        ("GAME", "game.js"),
    ):
        page = page.replace(f"@@{tag}@@", (source / filename).read_text(encoding="utf8"))
    page = page.replace("@@FONT@@", base64.b64encode(raw).decode("ascii"))
    page = page.replace("@@RIGHTS@@", html.escape(notice.decode("utf8")))
    out.mkdir(exist_ok=True, parents=True)
    (out / "index.html").write_bytes(page.encode("utf8"))
    if (out / "RIGHTS.txt").resolve() != rights.resolve():
        (out / "RIGHTS.txt").write_bytes(notice)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("font", "rights", "out"):
        cli.add_argument(name, type=Path)
    opts = cli.parse_args()
    build(opts.font, opts.rights, opts.out)
