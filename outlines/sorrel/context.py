"""Change one numeral. Separate recognizing it from predicting the next word."""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from replay import run, write

HERE = Path(__file__).resolve().parent
# Each word sees all three drawings across the three rotations.
# Show each spelling once. No correct/incorrect twins on the same page.
CONTEXTS = {
    "code with a letter": [
        "8З76",
        "95З1",
        "42З8",
        "9З50",
        "56З9",
        "1З04",
        "27З4",
        "4З82",
        "67З5",
    ],
    "code with both": [
        "50З3",
        "4З39",
        "03З6",
        "83З7",
        "6З83",
        "3З84",
        "07З3",
        "94З3",
        "36З1",
    ],
    "name": [
        "Зоя",
        "Злата",
        "Захар",
        "Зина",
        "Зураб",
        "Зара",
        "Зоряна",
        "Зенон",
        "Земфира",
    ],
    "quantity": [
        "3,8 г",
        "13 г",
        "3,5 л",
        "3 кг",
        "63 мл",
        "3,7 кг",
        "3 л",
        "32 г",
        "23 мл",
    ],
    "digit in name": [
        "3ита",
        "3иновий",
        "3ухра",
        "3ахарий",
        "3ульфия",
        "3ося",
        "3инаида",
        "3ахир",
        "3арина",
    ],
    "letter in quantity": [
        "З,4 г",
        "2З кг",
        "З мл",
        "З,1 л",
        "З8 г",
        "З6 мл",
        "З5 кг",
        "1З л",
        "З,9 кг",
    ],
    "other": ["Йод", "8,1 г", "Олег", "Гая", "18 мл", "Пётр", "Нонна", "12 л", "Фёдор"],
}
FACES = ("round", "flat", "descending")


def rows():
    words = [word for values in CONTEXTS.values() for word in values]
    assert len({word.replace("З", "3") for word in words}) == len(words)
    return sorted(words, key=lambda w: hashlib.sha256(w.encode()).digest())


def variation(folder, source, name, samples):
    project = folder / name
    run("unpack", source, project)
    before = folder / (name + "-before.svg")
    assert run("redraw", project, "--sheet", before)["independent"] == ["0"]
    original = before.read_text()
    pattern = r'<g data-chars="3" data-width="560">.*?</g>'
    if name == "round":
        alternative = (HERE / "round.svg").read_text().splitlines()[1]
    else:
        assert name == "descending"
        alternative = re.search(pattern, original)[0].replace(
            "<path ", '<path transform="translate(0 175)" '
        )
    revised, n = re.subn(pattern, lambda _: alternative, original)
    assert n == 1
    sheet = folder / (name + ".svg")
    sheet.write_text(revised)
    patch = folder / (name + ".json")
    run(
        "sketch",
        project,
        sheet,
        "--from",
        before,
        "--proof",
        folder / (name + ".png"),
        "--strict",
        "--samples",
        samples,
        "--sizes",
        "17,54",
        "--patch",
        patch,
    )
    run("apply", project, patch)
    return project / "Sorrel.ttf"


def sheets(reader, folder):
    folder.mkdir()
    samples = write(folder / "words.json", rows())
    flat = reader / "Reader" / "Sorrel.ttf"
    faces = [
        flat
        if name == "flat"
        else variation(folder, reader / "Reader.html", name, samples)
        for name in FACES
    ]
    plan = write(folder / "only.json", {"version": 1, "redrawn": ["3"]})
    for face in (faces[0], faces[2]):
        check = run("check", flat, face, plan, "--samples", samples)
        assert check["matches"] and check["checked"] == len(rows()), check
    keys = []
    for i in range(3):
        report = run(
            "audition",
            *faces,
            "--samples",
            samples,
            "--language",
            "ru",
            "--sizes",
            "17",
            "--rotate",
            str(i),
            "--proof",
            folder / f"{i}.png",
        )
        write(folder / f"{i}.json", report)
        assert report["different"] == [
            n for n, text in enumerate(rows(), 1) if "3" in text
        ]
        assert all(
            f["advances"] == report["fonts"][0]["advances"] for f in report["fonts"]
        )
        key = report["transcription"]
        keys.append(key["font_order"])
        print(i, key["sheet"])
    assert all(sorted(col) == [1, 2, 3] for col in zip(*keys))
    assert all(
        sorted(key[i : i + 3]) == [1, 2, 3]
        for key in keys
        for i in range(0, len(rows()), 3)
    )
    # A blank reply and an incorrect one should be scored separately.
    control = rows()
    control[0] = None
    control[1] += "!"
    control_file = write(
        folder / "control.json", {"sheet": key["sheet"], "readings": control}
    )
    tally = run("tally", folder / "2.json", control_file, "--samples", samples)
    assert sum(f["unanswered"] for f in tally["by_font"]) == 1
    assert sum(f["transcriptions"]["different"] for f in tally["by_font"]) == 1


def score(folder, replies):
    assert len(replies) == 3
    categories = {word: group for group, texts in CONTEXTS.items() for word in texts}
    hits = Counter()
    substitutions = Counter()
    unaligned = 0
    counts = Counter()
    for i, reply in enumerate(replies):
        key = folder / f"{i}.json"
        samples = folder / "words.json"
        assert json.loads(samples.read_bytes()) == rows()
        scored = run("tally", key, reply, "--samples", samples)
        order = json.loads(key.read_bytes())["transcription"]["font_order"]
        readings = json.loads(reply.read_bytes())["readings"]
        for f in scored["by_font"]:
            print(
                i, FACES[f["font"] - 1], f["transcriptions"], "skipped", f["unanswered"]
            )
        for text, actual, font in zip(rows(), readings, order, strict=True):
            pair = (categories[text], FACES[font - 1])
            hits[pair] += actual == text
            counts[pair] += 1
            # These synthetic rows contain at most two target symbols.
            # Do not guess an alignment after omissions or insertions.
            if actual is None or len(actual) != len(text):
                unaligned += 1
                continue
            for expected, got in zip(text, actual, strict=True):
                if expected in "З3":
                    substitutions[
                        FACES[font - 1], expected, got if got in "3Зз" else "other"
                    ] += 1
    for group, terms in CONTEXTS.items():
        assert all(counts[group, name] == len(terms) for name in FACES)
        print(
            group,
            *(f"{name} {hits[group, name]}/{counts[group, name]}" for name in FACES),
        )

    print("Unequal lengths or skipped", unaligned)
    for key, amount in sorted(substitutions.items()):
        print(*key, amount)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        sheets(Path(sys.argv[1]), Path(sys.argv[2]))
    elif len(sys.argv) == 5:
        score(Path(sys.argv[1]), list(map(Path, sys.argv[2:])))
    else:
        sys.exit("context.py READER OUT or context.py OUT REPLY_0 REPLY_1 REPLY_2")
