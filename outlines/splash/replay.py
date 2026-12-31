"""Prepare an illustrator's brush lettering, revise three letters and add one star."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from proof import proof

HERE = Path(__file__).resolve().parent
FONT = "SplishSplash.ttf"
LABELS = HERE / "labels.json"
STEPS = [
    ("first", "sketches", "SPLAH!ПЛЮХ"),
    ("second", "edits", "SAЮ"),
    ("final", "extra", "✦"),
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(out, binary="glyphry"):
    def run(*args, save=None):
        data = subprocess.run([binary, *args], check=True, stdout=subprocess.PIPE).stdout
        if save:
            (out / save).write_bytes(data)
        return json.loads(data)

    out.mkdir()
    project = out / "splash"
    run("init", project, "Splish Splash", "--outline", "--empty")
    originals = {
        svg: digest(svg) for _, folder, _ in STEPS for svg in (HERE / folder).glob("*.svg")
    }
    accepted = {}
    for label, folder, letters in STEPS:
        inputs = [HERE / folder / f"u{ord(c):04X}.svg" for c in letters]
        prepared, patch, preview = out / folder, out / f"{label}.patch", out / label
        report = run(
            "prepare",
            project,
            prepared,
            *inputs,
            "--unite",
            "--cutout",
            "white",
            save=f"{label}-ink.json",
        )
        assert report["unite"] == {"cutout": "#ffffff", "order": "document"}
        edits = []
        for char, source in zip(letters, inputs, strict=True):
            svg = prepared / source.name
            info = report["files"][source.name]
            assert info["source_sha256"] == originals[source] == digest(source)
            assert info["sha256"] == digest(svg)
            if char not in accepted:
                edits.append("--add")
            edits.extend((char, svg))
        run("propose", project, *edits, save=patch.name)
        run("preview", project, patch, "--fonts", preview)
        assert {svg.name: digest(svg) for svg in (project / "art").glob("*.svg")} == accepted_files(
            accepted
        )
        run("apply", project, patch)
        assert digest(preview / FONT) == digest(project / FONT)
        assert digest(preview / "RIGHTS.txt") == digest(HERE / "RIGHTS.txt")
        accepted.update(
            {c: digest(prepared / src.name) for c, src in zip(letters, inputs, strict=True)}
        )
        assert {svg.name: digest(svg) for svg in (project / "art").glob("*.svg")} == accepted_files(
            accepted
        )
        assert all(digest(file) == sha for file, sha in originals.items())
        print(label, digest(preview / FONT))

    original, final = out / "first" / FONT, out / "final" / FONT
    difference = run("compare", original, final, save="drawings.json")
    assert difference["changes"] == {
        "added": ["✦"],
        "removed": [],
        "redrawn": ["A", "S", "Ю"],
        "metrics": ["S"],
    }
    assert difference["metric_details"]["S"]["advance"] == [597, 597]
    assert difference["unchanged"] == 8
    compare = run("compare-text", original, final, "--samples", LABELS, save="placement.json")
    assert compare["matches"] and compare["advances"] == [[4011, 4011], [3202, 3202]]
    fit = run(
        "clearance",
        project,
        "--samples",
        LABELS,
        "--proof",
        out / "pairs.svg",
        save="clearance.json",
    )
    assert fit["concerns"] == 0 and len(fit["lines"]) == 2
    proof(out)


def accepted_files(accepted):
    return {f"u{ord(char):04X}.svg": sha for char, sha in accepted.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "out", type=Path, help="New folder for the editable project, fonts and proofs"
    )
    parser.add_argument("--binary", default="glyphry")
    parser.add_argument(
        "--browser",
        action="store_true",
        help="Check lettering and capture screenshots with Playwright and Pillow",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O so the checks stay active")
    replay(args.out, args.binary)
    if args.browser:
        from check import check, silhouettes

        check(args.out)
        silhouettes(args.out, STEPS)
