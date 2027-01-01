"""Rebuild an opt-in restrained treatment on three frozen spacing studies."""

import json
import re
import sys
from itertools import pairwise
from pathlib import Path
from statistics import mean

from replay import FACES, HERE, WORDS, harfbuzz, run, save


def gaps(project, words):
    report = run("clearance", project, "--samples", words, "--min-gap", "44")
    values = []
    for line in report["lines"]:
        for pair in line["pairs"]:
            assert pair["current"]["relation"] == "separate"
            if pair["at"][1] == pair["at"][0] + 1:
                values.append((pair["pair"], pair["current"]["gap"]))
    return values


def fit(folder, source, name, target):
    folder.mkdir()
    proof = folder / "restrained.png"
    patch = folder / "fit.patch"
    project = folder / "restrained"
    original = source / "initial"
    master = folder / "initial.json"
    run("pack", original, "--source", master)
    run("unpack", master, project)
    shoal = name == "Shoal"
    controls = ["--target", str(target), "--threshold", "32"] if target else []
    result = run(
        "optical",
        project,
        "--method",
        "restrained",
        "--samples",
        HERE.parent / "shoal/anchors.json" if shoal else WORDS,
        *controls,
        "--all-pairs",
        "--min-gap",
        "44",
        "--limit",
        "8192",
        "--proof",
        proof,
        "--patch",
        patch,
    )
    assert not result["deferred"] and not result["blocked"]
    for change in result["suggestions"]:
        if change["adjustment"] < 0:
            assert change["gap_after"] >= max(44, change["target"]) - 0.01
    assert run("apply", project, patch)["sha256"] == result["candidate_sha256"]
    font = f"{name}.ttf"
    diff = run("compare", original / font, project / font)
    assert not any(diff["changes"].values())
    save(folder / "fit.json", result)
    sources = {kind: source / kind for kind in ("initial", "manual", "optical")}
    sources["restrained"] = project
    audit = ["--all-pairs", "--min-gap", "44"]
    tight = run("clearance", project, *audit)["concerns"]
    assert tight == {"Shoal": 0, "Crema": 57, "Lintel": 309}[name]
    if tight:
        more = folder / "open.patch"
        opened = run(
            "optical",
            project,
            "--method",
            "open-tight",
            *audit,
            "--limit",
            "8192",
            "--patch",
            more,
        )
        assert opened["proposed"] == tight
        assert not run("clearance", project, more, *audit)["concerns"]
    first = HERE.parent / "shoal" if shoal else HERE
    return {
        "original": measure(folder, sources, name, first, ""),
        "fresh": measure(folder, sources, name, HERE, "music-"),
    }


def measure(folder, sources, name, corpus, prefix):
    font = f"{name}.ttf"
    words = []
    for lang in ["en", "ru"]:
        labels = corpus.joinpath(f"{prefix}{lang}.txt").read_text().split()
        assert len(set(labels)) == 100
        if prefix:
            previous = [
                WORDS,
                HERE.parent / "shoal/anchors.json",
                HERE / f"{lang}.txt",
                HERE.parent / f"shoal/{lang}.txt",
            ]
            known = set(
                re.findall(r"\w+", " ".join(p.read_text() for p in previous).casefold())
            )
            assert known.isdisjoint(w.casefold() for w in labels)
        words.extend(labels)
        samples = folder / f"{prefix}{lang}.json"
        save(samples, labels)
        audit = run(
            "audition",
            *(p / font for p in sources.values()),
            "--samples",
            samples,
            "--language",
            lang,
            "--sizes",
            "18,38",
            "--proof",
            folder / f"{prefix}{lang}.html",
        )
        assert audit["fonts"][-1]["advances"] == harfbuzz(
            sources["restrained"] / font, labels, lang
        )
    file = folder / f"{prefix}words.json"
    save(file, words)
    data = {k: gaps(p, file) for k, p in sources.items()}
    expected = [a + b for w in words for a, b in pairwise(w)]
    assert all([pair for pair, _ in rows] == expected for rows in data.values())
    metrics = {}
    for kind, rows in data.items():
        changes = json.loads((sources[kind] / "outline.json").read_bytes()).get(
            "kern", {}
        )
        values = [v for _, v in rows]
        metrics[kind] = {
            "pairs": len(changes),
            "under_44": sum(v < 44 - 1e-8 for v in values),
            "under_55": sum(v < 55 for v in values),
            "over_150": sum(v > 150 for v in values),
            "new_under_55": sum(
                v < 55 <= init
                for v, (_, init) in zip(values, data["initial"], strict=True)
            ),
            "distance_to_manual": round(
                mean(
                    abs(v - control)
                    for v, (_, control) in zip(values, data["manual"], strict=True)
                ),
                2,
            ),
        }
    base, trial = metrics["optical"], metrics["restrained"]
    print(name, prefix or "original", len(expected), metrics, flush=True)
    assert (
        trial["pairs"] < base["pairs"]
        and trial["distance_to_manual"] < base["distance_to_manual"]
    )
    assert trial["over_150"] == trial["new_under_55"] == 0
    assert trial["under_44"] <= metrics["initial"]["under_44"]
    return metrics


if __name__ == "__main__":
    editions, shoal, out = map(Path, sys.argv[1:])
    out.mkdir()
    results = {"Shoal": fit(out / "Shoal", shoal, "Shoal", None)}
    for name, target in FACES.items():
        results[name] = fit(out / name, editions / name, name, target)
    save(out / "results.json", results)
