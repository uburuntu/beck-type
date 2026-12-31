"""Verify this extension against its handoff using the local Glyphry CLI only."""

import argparse
import json
from pathlib import Path
import subprocess
import unicodedata

UPPER = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ"
NEW = set("ҐґЄєІіЇїʼ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glyphry", type=Path)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("samples", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)

    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))

    def cli(*argv):
        command = [args.glyphry.resolve(), *argv]
        return json.loads(subprocess.check_output(command, text=True))

    def inspect(text):
        return cli("inspect", font, text, "--language", "uk")

    def sequence(run):
        # Byte positions naturally differ for the decomposed spellings.
        return [
            {k: v for k, v in g.items() if k not in ("byte", "byte_end")} for g in run["glyphs"]
        ]

    def save(name, d):
        (args.output / (name + ".json")).write_text(
            json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    base, font = [root / "PuffinPocket.ttf" for root in [args.before, args.after]]
    old, new = [read(root / "outline.json") for root in [args.before, args.after]]
    project = read(args.after / "project.json")
    assert project["draft"] and project["tabular"] == "0123456789"
    assert (args.before / "RIGHTS.txt").read_bytes() == (args.after / "RIGHTS.txt").read_bytes()
    assert all(
        (args.before / "art" / name).read_bytes() == (args.after / "art" / name).read_bytes()
        for name in old["drawings"].values()
    )
    assert all(new["kern"].get(pair) == value for pair, value in old["kern"].items())
    assert all(set(pair) & NEW for pair in new["kern"].keys() - old["kern"].keys())
    compare = cli("compare", base, font)
    changes = compare["changes"]
    assert set(changes["added"]) == NEW and not any(
        changes[k] for k in ("metrics", "redrawn", "removed")
    )
    save("compare", compare)
    # A second artist made three redundant panels to work around a limitation
    # in the original CLI. Six new panels plus three aliases must produce
    # exactly the same font bytes.
    assert (
        compare["after_sha256"]
        == "18ffa523bda16c87d207e255982c03c903f7e54f0a73eedb6e06dbb058c3adeb"
    )
    assert compare["unchanged"] == 158
    assert len(old["kern"]) == 304 and len(new["kern"]) == 365
    sheet = read(args.samples.parent / "review.json")
    assert sheet["sha256"] == compare["after_sha256"]
    assert len(sheet["groups"]) == 141
    assert {g["group"]: g.get("extra") for g in sheet["groups"] if "extra" in g} == {
        "IІ": "І",
        "iі": "і",
        "'’ʼ": "ʼ",
    }
    assert all(g["change"] == "extended" for g in sheet["groups"] if "extra" in g)
    assert sheet["samples"]["supported"] == len(read(args.samples)) == 42
    assert sheet["previous_samples"]["supported"] < 42
    assert [g["group"] for g in sheet["groups"] if g["independent"]] == ["j"]
    alphabet = UPPER + UPPER.lower()
    assert len(set(alphabet)) == 66
    report = inspect(alphabet + " ’ʼ'")
    assert not report["missing_direct"] and not report["shaped_missing"]
    forms = {}
    for word in ["Ї", "ї", "Й", "й", "Їжачок", "Їжачок їде у гай. Київ, йод, Йосип."]:
        separate = unicodedata.normalize("NFD", word)
        nfc, nfd = inspect(word), inspect(separate)
        assert not nfd["shaped_missing"] and not nfd["mark_review"] and not nfd["unchecked_marks"]
        assert sequence(nfc) == sequence(nfd)
        forms[word] = dict(
            decomposed=separate, missing_direct=nfd["missing_direct"], same_shaped_run=True
        )
    labels = read(args.samples)
    for item in labels:
        run = inspect(item if isinstance(item, str) else item["text"])
        assert (
            not run["shaped_missing"] and not run["unrendered"] and not run["script_conflicts"]
        ), item
    scores = [f"{n:02}/07" for n in range(8)] + ["0123456789", "9876543210"]
    (args.output / "score-labels.json").write_text(json.dumps(scores) + "\n")
    unchanged = cli(
        "compare-text",
        base,
        font,
        "--samples",
        args.output / "score-labels.json",
        "--language",
        "uk",
    )
    save("score", unchanged)
    assert unchanged["matches"] and len({x[0] for x in unchanged["advances"][:8]}) == 1
    assert len({g["advance"] for g in inspect("0123456789")["glyphs"]}) == 1
    clearance = cli("clearance", args.after, "--all-pairs", "--min-gap", "26")
    samples = cli("clearance", args.after, "--samples", args.samples)
    assert clearance["coverage"]["checked"] == 19860
    for scan in [clearance, samples]:
        assert scan["concerns"] == scan["protected_scores_moved"] == 0
    brief = dict(
        family=project["family"],
        draft=project["draft"],
        notice_sha256=project["notice_sha256"],
        ttf_sha256=compare["after_sha256"],
        unchanged=compare["unchanged"],
        characters=len(project["required"]),
        original_pairs=len(old["kern"]),
        new_pairs=len(new["kern"]) - len(old["kern"]),
        all_pairs=len(new["kern"]),
        groups=len(sheet["groups"]),
        independent=["j"],
        ukrainian_letters=len(alphabet),
        apostrophes=["'", "’", "ʼ"],
        game_samples=len(labels),
        score_checks=unchanged["checked"],
        clearance=clearance["coverage"],
        concerns=0,
        guarded_scores_moved=0,
        sheet_spellings=sheet["forms"],
        NFD=forms,
    )
    save("font-checks", brief)
    print(json.dumps(brief, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
