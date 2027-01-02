"""Score completed image reviews against the organizer's private keys."""

import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from PIL import Image

SHEETS = ["recipe1", "recipe2", "Kitchen-en", "Kitchen-ru", "Garden-en", "Garden-ru"]


def read(path):
    return json.loads(path.read_bytes())


def score(folder):
    key = read(folder / "key.json")
    codes = read(folder / "codes.json")
    votes = read(folder / "choices.json")
    assert set(votes) == set(SHEETS)
    assert len(codes) == 27 and set(codes) == {item[0] for item in key["codes"]}
    missed = [
        (label, face)
        for label, face, expected in key["codes"]
        if codes[label] != expected
    ]
    tally = {"missed": missed}
    for sheet in SHEETS:
        recipes = sheet.startswith("recipe")
        assert isinstance(votes[sheet], str) and len(votes[sheet]) == (
            3 if recipes else 12
        )
        assert set(votes[sheet]) <= set("ABC=")
        picks = []
        for choice, row in zip(votes[sheet], key[sheet], strict=True):
            order = row if recipes else row[2]
            assert sorted(order) == sorted(
                ("Sorrel", "Kovrik", "Reference")
                if recipes
                else ("Plain", "Hand", "Optical")
            )
            picks.append(order["ABC".index(choice)] if choice != "=" else "=")
        tally[sheet] = picks
    return key, tally


def visible_rows(scores, folders, name):
    # The frozen Chromium plates use three fixed columns. Compare at the
    # same x in different rotations so subpixel origin stays unchanged.
    images = []
    for folder in folders:
        with Image.open(Path(folder) / "images" / (name + ".png")) as src:
            assert src.size == (1056, 629)
            images.append(src.convert("RGB"))
    identical = []
    checked = 0
    for row in range(12):
        top = 56 + row * 46
        for col, x in enumerate((114, 431, 749)):
            cells = [p.crop((x - 2, top, x + 286, top + 44)) for p in images]
            assert all(c.getextrema()[0][0] < 180 for c in cells)
            for i, j in combinations(range(len(cells)), 2):
                checked += 1
                if cells[i].tobytes() == cells[j].tobytes():
                    styles = [scores[k][0][name][row][2][col] for k in (i, j)]
                    identical.append((row + 1, "ABC"[col], *styles))
    print(name, "same-origin comparisons", checked, "identical", identical)


def compare(folders):
    scores = [score(Path(folder)) for folder in folders]
    first = scores[0][0]
    assert all(
        key["sha256"] == first["sha256"]
        and key["seed"] == first["seed"]
        and key["chromium"] == first["chromium"]
        for key, _ in scores
    )
    assert len({key["rotate"] for key, _ in scores}) == len(scores)
    for index, (label, _, text) in enumerate(first["codes"]):
        cells = [key["codes"][index] for key, _ in scores]
        assert all(c[0] == label and c[2] == text for c in cells)
        assert len({c[1] for c in cells}) == len(scores)
    print("Missed readings", [t["missed"] for _, t in scores])
    for folder, (key, tally) in zip(folders, scores, strict=True):
        raw = read(Path(folder) / "choices.json")
        print(
            "Rotation",
            key["rotate"],
            "word columns",
            dict(Counter("".join(raw[name] for name in SHEETS[2:]))),
        )
        for face in ("Kitchen", "Garden"):
            print(face, dict(Counter(tally[face + "-en"] + tally[face + "-ru"])))
    for sheet in SHEETS:
        votes = Counter()
        majority = Counter()
        for index, row in enumerate(first[sheet]):
            columns = []
            choices = []
            for key, tally in scores:
                items = key[sheet][index]
                if sheet.startswith("recipe"):
                    columns.append(items)
                else:
                    assert items[:2] == row[:2]
                    columns.append(items[2])
                choices.append(tally[sheet][index])
            assert all(
                len(set(column)) == len(scores) for column in zip(*columns, strict=True)
            )
            votes.update(choices)
            if len(scores) == 3:
                value, count = Counter(choices).most_common(1)[0]
                majority[value if count > 1 else "split"] += 1
        print(sheet, dict(votes), "majorities", dict(majority))
        if not sheet.startswith("recipe") and len(scores) == 3:
            visible_rows(scores, folders, sheet)


if __name__ == "__main__":
    compare(sys.argv[1:])
