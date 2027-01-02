"""Print editable SVG using the returned family, without installing it."""

import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from unicodedata import normalize
from xml.etree import ElementTree
from xml.sax.saxutils import escape

from PIL import Image, ImageChops

STYLES = ["Regular", "Medium", "Semibold", "Bold"]


def print_cards(root, name, project, styles):
    out = root / name
    fonts = out / "fonts"
    fonts.mkdir(parents=True, exist_ok=True)
    for style in styles:
        filename = style + ".ttf"
        shutil.copyfile(root / project / "Cuts" / filename, fonts / filename)
    config = out / "fonts.conf"
    config.write_text(
        f"<fontconfig><dir>{escape(str(fonts))}</dir><cachedir>{escape(str(out))}/cache</cachedir></fontconfig>"
    )
    env = dict(
        os.environ,
        FONTCONFIG_FILE=str(config),
        INKSCAPE_PROFILE_DIR=str(out / "profile"),
    )
    pdf = out / "Cards.pdf"
    subprocess.run(
        ["inkscape", str(root / "Cards.svg"), f"--export-filename={pdf}"],
        env=env,
        check=True,
    )
    report = subprocess.check_output(["pdffonts", pdf], text=True)
    embedded = set()
    for line in report.splitlines()[2:]:
        assert line.split()[-5:-2] == ["yes"] * 3, line
        embedded.add(line.split()[0].split("+")[-1])
    if name in ("Early", "Return"):
        assert embedded == {"Selvedge-" + style for style in STYLES}
    print(name, sorted(embedded))
    subprocess.run(
        ["pdftoppm", "-singlefile", "-scale-to", "2970", "-png", pdf, out / "Cards"],
        check=True,
    )
    subprocess.run(["pdftotext", "-bbox", pdf, out / "bounds.xml"], check=True)


def read_words(root, name):
    source = ElementTree.parse(root / "Cards.svg")
    words = ElementTree.parse(root / name / "bounds.xml").findall(".//{*}word")
    expected = Counter(
        word for line in source.findall(".//{*}text") for word in line.text.split()
    )
    assert Counter(w.text for w in words) == expected
    boxes = [
        (w.text, *(float(w.get(k)) for k in ["xMin", "yMin", "xMax", "yMax"]))
        for w in words
    ]

    # Convert Poppler points to tenths of a millimetre. A translation can
    # overrun the card in both editions without moving between exports.
    for word, *bounds in boxes:
        x, y, right, bottom = (v * 25.4 / 7.2 for v in bounds)
        assert any(
            left + 40 <= x
            and right <= left + 860
            and top + 160 + 40 <= y
            and bottom <= top + 810
            for left in (110, 1090)
            for top in (130, 1060, 1990)
        ), (name, word, bounds)
    return boxes


def verify(root):
    original = read_words(root, "Early")
    with (
        Image.open(root / "Return/Cards.png") as after,
        Image.open(root / "Early/Cards.png") as before,
    ):
        change = ImageChops.difference(after, before)
    # Compare each word to its own nearest occurrence. Cairo subsets and
    # language runs can change extraction order and vertical PDF metrics.
    for name in ("Return", "Axis", "Both"):
        printed = read_words(root, name)
        errors = []
        for word, x, y, r, b in original:
            match = min(
                (v for v in printed if v[0] == word),
                key=lambda v: abs(v[1] - x) + abs(v[2] - y),
            )
            printed.remove(match)
            errors.append(max(abs(x - match[1]), abs(r - match[3])))
            assert abs((match[2] + match[4] - y - b) / 2) < 4
        assert not printed and max(errors) < 0.02
        print(
            name,
            len(errors),
            "words, max horizontal change (pt)",
            round(max(errors), 5),
        )

    # Require actual changed ink in every word with revised uppercase
    # Latin E or F or Cyrillic Е, including accented forms.
    # The rest of the page must be identical.
    scale = 2970 / (297 * 72 / 25.4)
    changed = 0
    for word, x, y, r, b in original:
        if not set(normalize("NFD", word)).intersection("EFЕ"):
            continue
        box = (
            int(x * scale) - 1,
            int(y * scale) - 2,
            int(r * scale) + 2,
            int(b * scale) + 2,
        )
        assert change.crop(box).getbbox(), word
        change.paste((0, 0, 0), box)
        changed += 1
    print(changed, "changed words")
    assert changed and not change.getbbox(), change.getbbox()


def main(root):
    print_cards(root, "Early", "Baseline", STYLES)
    print_cards(root, "Return", "Reopened", STYLES)
    print_cards(root, "Axis", "Reopened", ["Variable"])
    print_cards(root, "Both", "Reopened", [*STYLES, "Variable"])
    verify(root)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
