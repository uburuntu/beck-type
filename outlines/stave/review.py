"""Build the private, blinded Stave publication review and editable kits."""

import argparse
import json
from pathlib import Path
from random import SystemRandom
import shutil
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile

from corner import verify
from draw import run
from fontTools.ttLib import TTFont
from leg import MODERATE_OPENING, WIDE_OPENING, leg_thickness, revise
from playwright.sync_api import sync_playwright
from publication import TIMES, chromium, editions
from revision import adjust_spacing, pack


OPENINGS = {"original": 0, "moderate": MODERATE_OPENING, "open": WIDE_OPENING}
CODES = "ABC"


def prepare(base, root, key):
    projects = {}
    for code in CODES:
        choice = key[code]
        work = root / f"Drawing-{code}"
        if choice == "original":
            work.mkdir()
            for style in ("Regular", "Bold"):
                shutil.copytree(base / style, work / style)
        else:
            revise(base, work, OPENINGS[choice])
        adjust_spacing(work, work)
        kit = root / f"Stave-{code}.html"
        expected = pack(work, kit)["sha256"]
        restored = root / f"Reopened-{code}"
        assert run("unpack", kit, restored)["sha256"] == expected
        projects[choice] = restored
    reference = projects["original"]
    first = reference / "Cuts"
    weights = [leg_thickness(projects[choice] / "Cuts/Variable.ttf", 700)[0] for choice in OPENINGS]
    assert weights[0] > weights[1] > weights[2], weights
    for choice in ("moderate", "open"):
        project = projects[choice]
        assert verify(reference, project, letter="R") == 42
        for file in sorted(first.glob("*.ttf")):
            with TTFont(file) as before, TTFont(project / "Cuts" / file.name) as after:
                for tag in ("cmap", "hmtx", "GPOS", "GSUB"):
                    assert before.reader[tag] == after.reader[tag], (choice, file.name, tag)
    return projects


def render(root, key, projects):
    _, poster, walk = editions(root)
    pages = []
    reference = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for code in CODES:
            cuts = projects[key[code]] / "Cuts"
            for template, page in ((poster, "01"), (walk, "02")):
                copy = root / f"{code}-{page}.svg"
                text = template.read_text()
                number = f"{page} / 02"
                assert text.count(number) == 1, template
                copy.write_text(text.replace(number, f"{code} / {page}"))
                pdf = copy.with_suffix(".pdf")
                words = chromium(browser, copy, cuts, pdf, TIMES, variable=page == "01")
                assert [word[0] for word in words[-3:]] == [code, "/", page]
                if page in reference:
                    assert words[:-3] == reference[page], (code, page)
                else:
                    reference[page] = words[:-3]
                pages.append(pdf)
    proof = root / "Stave-Blind-Comparison.pdf"
    subprocess.run(["pdfunite", *pages, proof], check=True)
    text = subprocess.check_output(["pdftotext", "-layout", proof, "-"], text=True)
    printed = text.rstrip("\f\n").split("\f")
    assert len(printed) == len(pages) and all(all(time in page for time in TIMES) for page in printed)
    return proof


def bundle(root, proof, rights):
    archive = root / "Stave-Design-Review.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as zipfile:
        for path in [proof, rights, *(root / f"Stave-{code}.html" for code in CODES)]:
            zipfile.write(path, path.name)
        zipfile.writestr("README.md", """# Stave design review

The proof shows the same poster and A5 programme for A, B and C.
Compare the R join at full publication size in the headline and in
NORTH TOWERS. Record a preference or a tie and the specific detail
that led to your decision.

The three HTML kits match the codes in the PDF. Run
`glyphry unpack Stave-A.html Stave-Source` with the chosen letter to
get the fonts, SVG masters, UFOs and Designspace.

If you use the family in your own publication, note the project and
edition where you used Stave. After a later revision, record the kit
letter you kept, what changed in that edition and a proof or source
reference someone can check. Keep the rights notice with the private
font files and proofs.
""")


def review(base, root, key_file):
    if key_file is None:
        choices = list(OPENINGS)
        SystemRandom().shuffle(choices)
        key = dict(zip(CODES, choices, strict=True))
    else:
        key = json.loads(key_file.read_text())
        if isinstance(key, dict):
            key = {code: choice.lower() if isinstance(choice, str) else "" for code, choice in key.items()}
        if not isinstance(key, dict) or set(key) != set(CODES) or set(key.values()) != set(OPENINGS):
            raise ValueError("Expected one original, moderate and open choice under the letters A, B and C")
    root.mkdir()
    (root / "review-key.json").write_text(json.dumps(key, indent=2) + "\n")
    projects = prepare(base, root, key)
    proof = render(root, key, projects)
    bundle(root, proof, projects["original"] / "Cuts/RIGHTS.txt")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="baseline Stave exports from draw.py")
    parser.add_argument("output", type=Path, help="new directory for the review")
    parser.add_argument("--key", type=Path, help="repeat the code assignment from an earlier review")
    args = parser.parse_args()
    review(args.base.resolve(), args.output.resolve(), args.key)
