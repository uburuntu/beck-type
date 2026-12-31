"""Build a single, private HTML game from one local TrueType face."""

import argparse
import json
import shutil
import subprocess
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import combining, normalize

from src.plates import grain, plates
from src.puzzles import solve

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
LEAFLET = ROOT.parents[1] / "outlines/leaflet/fonts"


BOOK = SRC / "meadows.json"
CUTS = {"4": ROOT / "cut/four.svg", **{c: ROOT / f"cut/{c}.svg" for c in "689"}}


def drawings(digits):
    return [part for digit in digits for part in (digit, CUTS[digit])]


def game_data(book=BOOK):
    labels = json.loads((SRC / "labels.json").read_text())
    entries = json.loads(book.read_text())
    if not entries:
        raise ValueError("Add at least one meadow.")
    seen = set()
    levels = []
    for en, ru, layout in entries:
        rows = layout.split()
        grid = "".join(rows)
        if not (en.strip() and ru.strip()) or grid in seen:
            raise ValueError("Each meadow needs two names and a distinct map.")
        seen.add(grid)
        levels.append({"name": [en, ru], "grid": grid, "routes": solve(rows)})
    return {"labels": labels, "levels": levels}


def samples(data):
    labels = [*data["labels"].values(), *(level["name"] for level in data["levels"])]
    dynamic = ["0123456789", "✿ 00 / 34", "01 · 12", "?", "1 2 3 4 5"]
    return [s for pair in labels for s in pair] + dynamic


def inspect(font, text):
    return json.loads(subprocess.check_output(["glyphry", "inspect", font, text]))


def composed(font, text, shaped):
    # Only a missing combining mark can use this exception. Compare the actual
    # run with a directly mapped spelling, ignoring the different byte ranges.
    marks = {f"U+{ord(c):04X}" for c in text if combining(c)}
    spelling = normalize("NFC", text)
    if spelling == text or not marks.issuperset(shaped["missing_direct"]):
        return False
    reference = inspect(font, spelling)

    def positions(run):
        return [(g["id"], g["x"], g["x_offset"], g["y_offset"], g["advance"]) for g in run["glyphs"]]

    return not reference["missing_direct"] and positions(shaped) == positions(reference)


def validate(font, text):
    # Fail before creating output. Browser fallback could otherwise hide missing letters.
    for s in text:
        shaped = inspect(font, s)
        if (
            shaped["shaped_missing"]
            or shaped["covered_blanks"]
            or shaped["unrendered"]
            or shaped["direction"] != "ltr"
            or (shaped["missing_direct"] and not composed(font, s, shaped))
        ):
            raise ValueError(
                f"Unsupported display text {s!r} in {font}: {shaped['missing_direct']}"
            )


def build(font, out, book):
    data = game_data(book)
    validate(font, samples(data))
    raw = font.read_bytes()
    rights = (LEAFLET / "RIGHTS.txt").read_text().strip()
    parts = {
        "NOTICE": rights,
        "DIGEST": sha256(raw).hexdigest(),
        "STYLE": (SRC / "game.css").read_text(),
        "FONT": b64encode(raw).decode(),
        "TEXTURE": grain(),
        "ART": plates(),
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c"),
        "PLAY": (SRC / "play.js").read_text(),
    }
    page = (SRC / "game.html").read_text()
    for name, part in parts.items():
        placeholder = "{{" + name + "}}"
        if page.count(placeholder) != 1:
            raise ValueError(f"Expected one {placeholder} in the template.")
        page = page.replace(placeholder, part)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(out, parts["DIGEST"], "routes", [len(level["routes"]) for level in data["levels"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, default=BOOK, help="Use a different puzzle book")
    parser.add_argument("--font", type=Path, help="Use an alternate Leaflet cut")
    parser.add_argument("page", type=Path, nargs="?", default=Path("Nectar.html"))
    options = parser.parse_args()
    if options.font:
        build(options.font, options.page, options.book)
    else:
        with TemporaryDirectory() as directory:
            # Keep the seed packet untouched. Review the open figures in the actual game.
            work = Path(directory)
            project = work / "Leaflet"
            shutil.copytree(LEAFLET, project, ignore=shutil.ignore_patterns("*.ttf"))
            patch = work / "figures.patch"
            patch.write_bytes(
                subprocess.check_output(["glyphry", "propose", project, *drawings(CUTS)])
            )
            trial = work / "candidate"
            preview = json.loads(
                subprocess.check_output(["glyphry", "preview", project, patch, "--fonts", trial])
            )
            build(trial / preview["file"], options.page, options.book)
