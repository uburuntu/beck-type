"""Replay two Studio revisions and make a single offline copy of Moon Bazaar."""

import argparse
import base64
import hashlib
import html
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
PIP = HERE.parent / "pip"
ICONS = ["☾", "🪙"]
LETTERS = ["O", "О"]
SAMPLES = ["☾ MOON 🪙30", "☾ МООН 🪙70", "♥♥♥ 120 SOLD < > PICK ENTER BUY R RESET"]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_sample(report, sample):
    require(not report["missing_direct"], f"Missing direct mappings in {sample}")
    require(not report["shaped_missing"], f"Missing shaped glyph in {sample}")
    require(len(report["glyphs"]) == len(sample), f"Unexpected glyph count in {sample}")
    for char, glyph in zip(sample, report["glyphs"]):
        require(glyph["id"] and glyph["advance"] > 0, f"Missing or empty slot for {char!r}")


def replay(project, binary):
    """Work from editable inputs only, keeping all intermediate files local."""
    for name in ("art.json", "project.json", "OFL.txt", "alt.json"):
        shutil.copyfile(PIP / name, project / name)

    def run(*args):
        result = subprocess.run([binary, *args], check=True, stdout=subprocess.PIPE)
        return json.loads(result.stdout)

    art = project / "art.json"
    expected = read_json(art)
    font = project / run("build", project)["file"]
    original = project / "original.ttf"
    shutil.copyfile(font, original)

    def compare(before, added, redrawn):
        spec = project / "changes.json"
        spec.write_text(json.dumps({"added": added, "redrawn": redrawn}), encoding="utf-8")
        report = run("compare", before, font, spec)
        require(report["matches"], f"Unexpected changes in {report['changes']}")
        return report["changes"]

    def apply(stem, added):
        patch = HERE / f"{stem}.patch"
        before = project / f"before-{stem}.ttf"
        shutil.copyfile(font, before)
        prior_art = art.read_bytes()
        sample = "  ".join(SAMPLES[:2])
        preview = run("preview", project, patch, sample, project / f"{stem}.svg")
        check_sample(preview["sample"], sample)
        require(art.read_bytes() == prior_art, "Preview modified the art")
        require(font.read_bytes() == before.read_bytes(), "Preview modified the font")

        result = run("apply", project, patch)
        require(result["sha256"] == preview["sha256"], f"{stem} changed since preview")
        for change in read_json(patch):
            expected[change["target"]] = change["after"]
        require(read_json(art) == expected, f"Unintended source changes in {stem}")
        require(expected["О"] == "O", "The shared Cyrillic drawing was detached")
        compare(before, added, LETTERS)
        return result["sha256"]

    apply("group", ICONS)

    # The touch refinement was drawn against the first export. Insert another
    # designer's independent zero between that snapshot and applying the edit.
    first = project / "first.ttf"
    shutil.copyfile(font, first)
    expected["0"] = read_json(project / "alt.json")
    art.write_text(json.dumps(expected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    run("build", project)
    compare(first, [], ["0"])

    digest = apply("refine", [])
    require(read_json(art)["0"] == read_json(project / "alt.json"), "Manual zero lost")
    require(run("build", project)["sha256"] == digest, "Rebuild differs from apply")
    changes = compare(original, ICONS, ["0", *LETTERS])
    for sample in SAMPLES:
        check_sample(run("inspect", font, sample), sample)

    data = font.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, "Unexpected exported bytes")
    return data, (project / "OFL.txt").read_text(encoding="utf-8"), changes


def build(output, binary="glyphry"):
    with tempfile.TemporaryDirectory(prefix="moon-bazaar-") as temp:
        data, notice, changes = replay(Path(temp), binary)

    template = (HERE / "shop.html.in").read_text(encoding="utf-8")
    page = template.replace("__FONT__", base64.b64encode(data).decode("ascii"))
    page = page.replace("__NOTICE__", html.escape(notice, quote=False))
    with output.open("x", encoding="utf-8", newline="\n") as target:
        target.write(page)
    return {"html": str(output), "font_sha256": hashlib.sha256(data).hexdigest(), "changes": changes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new local HTML file")
    parser.add_argument("--binary", default="glyphry", help="path to the Glyphry CLI")
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.binary), ensure_ascii=False))
