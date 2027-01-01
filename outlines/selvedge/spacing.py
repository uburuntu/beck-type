"""Hold back archive terms until both endpoints have been fitted."""

import re
import sys
from pathlib import Path
from statistics import median

from replay import HERE, SAMPLES, STYLES, check, fit, pairs, run, write


def trial(root, style, words):
    automatic = root / style
    for method in ["manual", "optical", "minimum-gap"]:
        project = root / f"{style}-{method}"
        run("unpack", root / f"{style}-plain.json", project)
        if method == "manual":
            patch = write(
                project.with_suffix(".patch"),
                run("kern", project, HERE / "manual.json"),
            )
            run("apply", project, patch)
        else:
            fit(project, method, project)
        check(project)

    fonts = []
    stats = {}
    for method in ("plain", "manual", "minimum-gap", "optical", "restrained"):
        project = automatic if method == "restrained" else root / f"{style}-{method}"
        fonts.append(project / "Selvedge.ttf")
        report = run(
            "clearance", project, "--samples", root / "words.json", "--min-gap", "44"
        )
        assert not report["concerns"]
        gaps = [p["current"]["gap"] for line in report["lines"] for p in line["pairs"]]
        if method == "plain":
            original = gaps
        else:
            assert len(gaps) == len(original)
            if method == "restrained":
                assert all(
                    after >= 55 or before < 55
                    for before, after in zip(original, gaps, strict=True)
                )
        stats[method] = [
            len(pairs(project)),
            len(gaps),
            sum(v < 55 for v in gaps),
            sum(v > 150 for v in gaps),
            round(median(gaps), 1),
        ]
    # Compare against the same occurrences. Equal totals alone can hide
    # one gap closing while another opens.
    assert stats["plain"][3] > 0
    assert stats["restrained"][3] == stats["optical"][3] == 0
    assert stats["restrained"][2] == stats["plain"][2] < stats["optical"][2]
    print(style, stats, flush=True)
    for lang, labels in words.items():
        report = run(
            "audition",
            *fonts,
            "--language",
            lang,
            "--sizes",
            "20,30,48",
            "--samples",
            write(root / f"{lang}.json", labels),
            "--proof",
            root / f"{style}-{lang}.html",
        )
        write(root / f"{style}-{lang}-report.json", report)
    return stats


def main(root):
    words = {lang: (HERE / f"{lang}.txt").read_text().split() for lang in ["en", "ru"]}
    labels = words["en"] + words["ru"]
    assert len({w.casefold() for w in labels}) == len(labels) == 200
    assert not set(re.findall(r"\w+", SAMPLES.read_text().casefold())).intersection(
        w.casefold() for w in labels
    )
    write(root / "words.json", labels)
    write(root / "spacing.json", {style: trial(root, style, words) for style in STYLES})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
