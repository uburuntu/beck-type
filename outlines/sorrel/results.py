"""Score completed image reviews against the organizer's private keys."""

import json
import sys
from collections import Counter
from pathlib import Path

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
            picks.append(order["ABC".index(choice)] if choice != "=" else "=")
        tally[sheet] = picks
    return key, tally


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
    print("Missed readings", [t["missed"] for _, t in scores])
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


if __name__ == "__main__":
    compare(sys.argv[1:])
