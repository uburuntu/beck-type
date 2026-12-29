"""Check digest-pinned upstream fixtures on explicit request."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
from zipfile import ZipFile

import uharfbuzz as hb

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from qa.probes import wire
from toolkit.diff import diff_fonts
from toolkit.fonts import ROOT, shape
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


GOOGLE_FONTS = "https://raw.githubusercontent.com/google/fonts/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/"
CANDIDATES = {
    "firacode/FiraCode%5Bwght%5D.ttf":
        "9335b082b3c7850d98a64b584f3417f65355f3471278bb5eeb8c6c0e8657aeeb",
    "cascadiacode/CascadiaCode%5Bwght%5D.ttf":
        "30f2e14a5c389b346b1fce110c4ddcf0dc5ce8265faf5eca2ab7323f49dba590",
    "jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf":
        "48715a42ec242c21e9f02692891e147d022299a52e48d5e413e1a942193ffeda",
    "sourcecodepro/SourceCodePro%5Bwght%5D.ttf":
        "b400fc584e10aff25d0e775ce181b4fc1c5ea1b5dc37b81aeb2084375b945790",
    "martianmono/MartianMono%5Bwdth%2Cwght%5D.ttf":
        "c3467843ec1c2574b05fbcfd7147c7bfbcf63ddca8fc2bcb9d117f1bfb1b22e7",
    "robotomono/RobotoMono%5Bwght%5D.ttf":
        "66a80e79d17e4c7cabd162e2916578a4cc08fd19eef6e2a643305eae9c567b2b",
    "googlesanscode/GoogleSansCode%5Bwght%5D.ttf":
        "c9649573afcd966f61096b1e9c3c3115e7b54315ca2adf9839c6f8b17d5f8e1f",
    "spacemono/SpaceMono-Regular.ttf":
        "95837e182baeeada83368f7748db28357f0a1b75c6b84ff7065b5edf933c8e18",
}
SOURCES.update({key: (GOOGLE_FONTS + key, digest) for key, digest in CANDIDATES.items()})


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
        # Check both the changed tokens and their exact shaped outputs.
        wire.verify(data, path.stem, width, tokens)
        runs[path.stem] = compare(data, path.stem, tokens, ("ss06",), [
            "--->", "-->", "<--", "<---", "<---->", "<--->", "<-->",
            "<==", "<===", "<====>", "<===>", "<==>", "===>", "==>",
        ])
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


def check_sources():
    paths = [ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf",
             ROOT / "vendor/inconsolata/Inconsolata[wdth,wght].ttf"]
    output = ROOT / "dist/compatibility/survey"
    with TemporaryDirectory() as temp:
        for key in CANDIDATES:
            path = Path(temp) / (key.split("/")[0] + ".ttf")
            path.write_bytes(fetch(key))
            paths.append(path)
        report = json.loads(subprocess.check_output([
            sys.executable, ROOT / "becktype.py", "compatibility", *paths, "--out", output,
        ]))
    return verify_sources(report["sources"])


def verify_sources(sources):
    # Pin the *reason* for each conflict. A collision in one font can mask
    # a regression in how we detect a change in default shaping.
    expected = {
        "IBM Plex Mono": {},
        "Inconsolata": {},
        "Fira Code": {"wayline.arrows": "both", "signal.bars": "both", "signal.sparks": "tag"},
        "Cascadia Code": {"wayline.arrows": "substitution", "signal.bars": "substitution"},
        "JetBrains Mono": {"wayline.arrows": "substitution", "signal.bars": "substitution"},
        "Source Code Pro": {"wayline.arrows": "tag", "signal.bars": "tag"},
        "Martian Mono": {},
        "Roboto Mono": {},
        "Google Sans Code": {},
        "Space Mono": {},
    }
    if len(sources) != len(expected) or {s["family"] for s in sources} != expected.keys():
        raise ValueError("Unexpected source roster")
    for source in sources:
        name = source["family"]
        features = source["features"]
        for key in ("wayline.arrows", "signal.bars", "signal.sparks", "signal.status"):
            f = features[key]
            reason = expected[name].get(key)
            want = ("conflict" if reason else "clear", reason in ("tag", "both"),
                    reason in ("substitution", "both"))
            got = (f["status"], bool(f["occupied"]), bool(f["substitutions"]))
            if got != want:
                raise ValueError(f"{name} {key}: expected (status, occupied, substitutions) {want}, got {got}")
        arrows = features["wayline.arrows"]
        if name == "Inconsolata" and set(arrows["dlig_changes"]) != {"-->", "---->", "<-->"}:
            raise ValueError("Inconsolata: expected all three arrows to change with dlig")
    return expected


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", required=True,
                        help="Download the upstream fixtures using curl")
    parser.add_argument("--only", choices=("operators", "markdown", "sources"))
    args = parser.parse_args(argv)
    checks = {"operators": check_operators, "markdown": check_markdown, "sources": check_sources}
    print(json.dumps({key: check() for key, check in checks.items() if args.only in (None, key)}))


if __name__ == "__main__":
    main()
