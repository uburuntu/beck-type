"""Re-fit the same accepted drawings, preserving hand-set values in each automated pass."""

import json
import re
import sys
from pathlib import Path
from statistics import median

from replay import HERE, run, save

FIT = HERE / "fitting.json"


def load(path):
    return json.loads(path.read_bytes())


def kern(folder):
    return load(folder / "outline.json").get("kern", {})


def set_pairs(folder, pairs):
    current = kern(folder)
    changes = {
        p: pairs.get(p)
        for p in current.keys() | pairs.keys()
        if current.get(p) != pairs.get(p)
    }
    patch = run(
        "kern", folder, save(folder / "values.json", dict(sorted(changes.items())))
    )
    run("apply", folder, save(folder / "pairs.patch", patch))
    assert kern(folder) == pairs


def fit(folder, mode):
    patch = folder / "add.patch"
    opts = ["--method", "minimum-gap"] if mode == "minimum" else ["--target", "118"]
    if mode == "tuned":
        opts += ["--tuning", HERE / "tuning.json"]
    report = run(
        "optical",
        folder,
        "--samples",
        FIT,
        "--all-pairs",
        "--min-gap",
        "55",
        "--threshold",
        "22",
        "--limit",
        "8192",
        *opts,
        "--patch",
        patch,
        "--proof",
        folder / "read.png",
        "--sizes",
        "22,50",
    )
    assert not report["deferred"]
    print(mode, report["selection"], flush=True)
    save(folder / "report.json", report)
    run("apply", folder, patch)
    assert kern(folder).items() >= load(HERE / "manual.json").items()
    if mode == "tuned":
        for row in report["suggestions"]:
            a, b = row["pair"]
            assert row["occurrences"] or not (a.islower() and b.isupper())
            assert 22 <= abs(row["adjustment"]) <= abs(row["full_adjustment"])
            assert row["gap_after"] >= 55


def main(root):
    batches = {
        lang: (HERE / (lang + ".txt")).read_text().split() for lang in ["en", "ru"]
    }
    words = batches["en"] + batches["ru"]
    unique = {w.casefold() for w in words}
    assert len(unique) == 200
    for f in [FIT, HERE / "creator.json", HERE / "recipient.json"]:
        assert not unique.intersection(re.findall(r"\w+", f.read_text().casefold()))
    samples = save(root / "words.json", words)
    folders = []
    stats = {}
    approved = load(HERE / "pairs.json")
    manual = load(HERE / "manual.json")
    for mode in ["plain", "manual", "minimum", "full", "tuned", "approved"]:
        case = root / mode
        run("unpack", root / "Handoff.html", case)
        if mode != "approved":
            set_pairs(case, {} if mode == "plain" else manual)
        if mode in ["minimum", "full", "tuned"]:
            fit(case, mode)
        font = case / "Cotyl.ttf"
        folders.append(font)
        diff = run("compare", root / "Initial/Cotyl.ttf", font)
        assert diff["unchanged"] == 164
        report = run("clearance", case, "--samples", samples, "--min-gap", "40")
        gaps = [p["current"]["gap"] for row in report["lines"] for p in row["pairs"]]
        all_pairs = run("clearance", case, "--all-pairs", "--min-gap", "40")
        assert all_pairs["coverage"]["checked"] == 19705
        pairs = kern(case)
        stats[mode] = {
            "pairs": len(pairs),
            "read": len(gaps),
            "under_40": sum(x < 40 for x in gaps),
            "under_55": sum(x < 55 for x in gaps),
            "over_150": sum(x > 150 for x in gaps),
            "median": round(median(gaps), 1),
            "all_under_40": all_pairs["concerns"],
            "distance_to_designer": sum(
                abs(pairs.get(k, 0) - approved.get(k, 0))
                for k in pairs.keys() | approved.keys()
            ),
        }
        print(mode, stats[mode], flush=True)
    assert all(
        row["read"] == 1136 and row["all_under_40"] == row["under_40"] == 0
        for row in stats.values()
    )
    full, tuned = stats["full"], stats["tuned"]
    assert 95 < tuned["pairs"] < full["pairs"]
    assert full["over_150"] == tuned["over_150"] < stats["manual"]["over_150"]
    assert tuned["distance_to_designer"] < stats["manual"]["distance_to_designer"]
    save(root / "spacing.json", stats)
    for lang, batch in batches.items():
        report = run(
            "audition",
            *folders,
            "--samples",
            save(root / f"{lang}.json", batch),
            "--language",
            lang,
            "--sizes",
            "22,50",
            "--proof",
            root / f"{lang}.html",
        )
        save(root / f"{lang}-report.json", report)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
