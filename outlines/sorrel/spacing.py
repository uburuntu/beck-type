"""Compare the rejected settings with the creator's replacement on new words."""

import json
import re
import sys
from pathlib import Path
from statistics import median

from replay import HERE, run, write

FIT = HERE / "fitting.json"
MODES = ["plain", "designer", "minimum-gap", "optical", "restrained", "tuned"]


def build(folder, mode):
    if mode == "designer":
        return
    manifest = folder / "outline.json"
    design = json.loads(manifest.read_bytes())
    del design["kern"]
    write(manifest, design)
    result = run("build", folder)
    assert (
        result["sha256"]
        == "18b23202e319b28e0160407ae681eb0e44b282afc58d4c7fb520381455a949c9"
    )
    if mode == "plain":
        return
    opts = ["--method", mode] if mode != "tuned" else ["--tuning", HERE / "tuning.json"]
    for index in range(4):
        patch = folder / f"values{index}.patch"
        report = run(
            "optical",
            folder,
            "--samples",
            FIT,
            "--all-pairs",
            "--min-gap",
            "56",
            "--threshold",
            "14",
            "--limit",
            "8192",
            *opts,
            "--patch",
            patch,
        )
        write(folder / f"report{index}.json", report)
        run("apply", folder, patch)
        if not report["deferred"]:
            return
    raise AssertionError(report["deferred"])


def measure(folder, words, manual):
    pair_map = json.loads((folder / "outline.json").read_bytes()).get("kern", {})
    report = run("clearance", folder, "--samples", words, "--min-gap", "30")
    pairs = [p for row in report["lines"] for p in row["pairs"]]
    gaps = [p["current"]["gap"] for p in pairs]
    all_gaps = run("clearance", folder, "--all-pairs", "--min-gap", "30")
    assert all_gaps["coverage"]["checked"] == 49600
    return {
        "pairs": len(pair_map),
        "read": len(gaps),
        "all_under_30": all_gaps["concerns"],
        "under_55": sum(g < 55 for g in gaps),
        "over_150": sum(g > 150 for g in gaps),
        "median": round(median(gaps), 1),
        "distance": sum(
            abs(pair_map.get(p["pair"], 0) - manual.get(p["pair"], 0)) for p in pairs
        ),
        "examples": [pair_map.get(k, 0) for k in ["oo", "Гр", "TA", "ТА"]],
    }


def open_tight(root):
    # Leave the six blinded treatments untouched.
    source = root / "tuned"
    patch = root / "open.json"
    args = ["--all-pairs", "--min-gap", "30"]
    before = run("optical", source, *args, "--open-tight", "--patch", patch)
    assert before["checked"] == 49600
    assert before["proposed"] == 30 and not before["deferred"]
    findings = {row["pair"]: row for row in before["suggestions"]}
    assert findings["_j"]["adjustment"] == 5
    assert all(row["adjustment"] > 0 for row in findings.values())
    after = run("clearance", source, patch, *args)
    assert not after["concerns"]
    assert after["candidate_sha256"] == before["candidate_sha256"]
    write(root / "opened.json", before)


def main(source, root):
    root.mkdir()
    batches = {
        lang: (HERE / (lang + ".txt")).read_text().split() for lang in ("en", "ru")
    }
    words = batches["en"] + batches["ru"]
    keys = {word.casefold() for word in words}
    assert len(keys) == 200
    for f in [FIT, HERE / "protected.json"]:
        assert not keys.intersection(re.findall(r"\w+", f.read_text().casefold()))
    samples = write(root / "words.json", words)
    manual = json.loads((source / "Control/outline.json").read_bytes())["kern"]
    stats = {}
    fonts = []
    for mode in MODES:
        folder = root / mode
        run("unpack", source / "Control.html", folder)
        build(folder, mode)
        font = folder / "Sorrel.ttf"
        fonts.append(font)
        assert run("compare", source / "Control/Sorrel.ttf", font)["unchanged"] == 255
        stats[mode] = measure(folder, samples, manual)
        print(mode, stats[mode], flush=True)
    assert all(row["read"] == 1249 for row in stats.values())
    assert stats["tuned"]["examples"][:2] == [24, -165]
    assert stats["designer"]["examples"] == [0, -122, -75, -75]
    assert not stats["designer"]["all_under_30"]
    assert stats["tuned"]["all_under_30"] == 30
    open_tight(root)
    write(root / "results.json", stats)
    for lang, batch in batches.items():
        report = run(
            "audition",
            *fonts,
            "--samples",
            write(root / (lang + ".json"), batch),
            "--language",
            lang,
            "--sizes",
            "17,38",
            "--proof",
            root / (lang + ".html"),
        )
        write(root / (lang + "-report.json"), report)


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
