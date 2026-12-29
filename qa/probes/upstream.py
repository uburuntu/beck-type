"""Read three digest-pinned upstream fixtures in memory on explicit request."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tomllib
from zipfile import ZipFile

import uharfbuzz as hb

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from qa.probes import wire
from toolkit.diff import diff_fonts
from toolkit.fonts import shape
from toolkit.outputs import Outputs

SOURCES = {
    "iosevka": (
        "https://raw.githubusercontent.com/be5invis/Iosevka/"
        "4595c245ef9920be395831573e848cc36ec47b6a/params/ligation-set.toml",
        "8032609485549bce1d7b24fa4af4a6e0d1a8d5ecd64ff0bad81218a2736bf298",
    ),
    "fira": (
        "https://raw.githubusercontent.com/tonsky/FiraCode/"
        "5374c782344b36eaf1dda39247f9140bc653aa98/extras/showcases.txt",
        "785df89cf95f41f6cb454824301d568a712509ddf2b263b3e4324c2b8df37b7a",
    ),
    "markdown": (
        "https://krzyzanowskim.com/notosans-markdown/NotoSans-Markdown-1.4.0.zip",
        "5f0c4083a61c3b7e0c6dd059ce7b8b88077af948b260f3f0635e3ca882552074",
    ),
}


def fetch(key):
    url, expected = SOURCES[key]
    raw = subprocess.check_output([
        "curl", "--disable", "--fail", "--silent", "--show-error", "--location",
        "--proto", "=https", "--proto-redir", "=https", "--max-time", "60", url,
    ])
    digest = sha256(raw).hexdigest()
    if digest != expected:
        raise ValueError(f"{key} digest mismatch. Expected {expected}, got {digest}")
    return raw


def samples():
    groups = tomllib.loads(fetch("iosevka").decode())["simple"]
    iosevka = {s for group in groups.values() for s in group.get("samples", []) if s}
    fira = set(fetch("fira").decode().partition("# Context-aware alignment")[0].split())
    tokens = sorted(iosevka | fira)
    sizes = (len(groups), len(iosevka), len(fira), len(tokens))
    if sizes != (69, 152, 146, 221):
        raise ValueError(f"Unexpected operator corpus sizes {sizes}")
    return tokens


def check_operators():
    tokens = samples()
    runs = {}
    for path, width in wire.builds():
        data = path.read_bytes()
        # Check exact substitutions and require the two known changes.
        wire.verify(data, path.stem, width, tokens)
        runs[path.stem] = compare(data, path.stem, tokens, ("ss06",), ["-->", "<-->"])
    for style in wire.STYLES:
        path = wire.DIST / f"BeckSignal-{style}.ttf"
        runs[path.stem] = compare(path.read_bytes(), path.stem, tokens, ("ss07", "ss08", "ss09"), [])
    return {"tokens": len(tokens), "pairs": len(tokens) * len(runs), "changes": runs}


def compare(data, name, tokens, tags, expected):
    font = hb.Font(hb.Face(data))
    changed = []
    for token in tokens:
        off = shape(font, token, dict.fromkeys(tags, False))
        on = shape(font, token, dict.fromkeys(tags, True))
        if any(not glyph[0] for glyph in off + on):
            raise ValueError(f"{name} missing glyph in {token!r}")
        if [glyph[1:] for glyph in off] != [glyph[1:] for glyph in on]:
            raise ValueError(f"{name} moved glyphs in {token!r}")
        if off != on:
            changed.append(token)
    if changed != expected:
        raise ValueError(f"{name} expected changes {expected}, got {changed}")
    return changed


def check_markdown():
    with ZipFile(BytesIO(fetch("markdown"))) as archive:
        for notice in ("OFL.txt", "ATTRIBUTION.txt"):
            if not archive.read(notice).strip():
                raise ValueError(f"Empty {notice}")
        raw = archive.read("NotoSans-Markdown.ttf")
    out = Outputs(".")
    diff_fonts(raw, raw, out, text="**text**\nA-->B", feature="calt")
    lines = json.loads(out.files[Path("diff.json")])["lines"]
    results = []
    for line in lines:
        clusters = line["clusters"]
        results.append({
            "text": line["text"],
            "before": sum(len(c["before"]) for c in clusters),
            "after": sum(len(c["after"]) for c in clusters),
            "spans": [[c["start"], c["end"]] for c in clusters if c["changes"]],
        })
    if results != [
        {"text": "**text**", "before": 8, "after": 6,
         "spans": [[0, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 8]]},
        {"text": "A-->B", "before": 5, "after": 5, "spans": []},
    ]:
        raise ValueError(f"Changed Markdown shaping or cluster grouping: {results}")
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", required=True,
                        help="Download the upstream fixtures using curl")
    parser.add_argument("--only", choices=("operators", "markdown"))
    args = parser.parse_args(argv)
    checks = {"operators": check_operators, "markdown": check_markdown}
    print(json.dumps({key: check() for key, check in checks.items() if args.only in (None, key)}))


if __name__ == "__main__":
    main()
