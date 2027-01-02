"""Replay artist decisions on practice words, then check unreviewed pairs."""

import itertools
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return path


def run(*args):
    p = subprocess.run(["glyphry", *args], capture_output=True, check=False)
    assert p.returncode == 0 and not p.stderr, (args, p.stderr, p.stdout[:300])
    return json.loads(p.stdout)


def pairs(folder):
    return load(folder / "outline.json").get("kern", {})


def adjacent(words):
    return [a + b for word in words for a, b in itertools.pairwise(word)]


def cross_script(root, name, base, initial, accepted, reviewed, words, args):
    # Both methods start with the same manual settings and the same
    # reviewed pairs in one script. The other script has no design samples.
    assert all(p.isascii() or all("Ѐ" <= c <= "ӿ" for c in p) for p in reviewed)
    profiles = {}
    for tag in ["en", "ru"]:
        pairs_in_script = [p for p in reviewed if p.isascii() == (tag == "en")]
        practice = {p: accepted[p] for p in pairs_in_script if p in accepted}
        patch = save(
            root / (tag + ".patch"),
            run("kern", base, save(root / (tag + ".json"), practice)),
        )
        settings = save(
            root / (tag + "-tuning.json"),
            {
                "version": 2,
                "reviewed_pairs": pairs_in_script,
                "skip_unseen_lower_to_upper": True,
            },
        )
        heldout = [
            p
            for p in adjacent(words[100:] if tag == "en" else words[:100])
            if p not in initial
        ]
        assert not set(heldout).intersection(pairs_in_script)
        metrics = {"start": sum(abs(accepted.get(p, 0)) for p in heldout)}
        for mode, config in [
            ("percent", HERE / name.lower() / "tuning.json"),
            ("calibrated", settings),
        ]:
            report = run(
                "optical",
                base,
                *args[2:],
                "--all-pairs",
                "--review",
                patch,
                "--tuning",
                config,
            )
            assert not report["deferred"]
            proposed = {r["pair"]: r["adjustment"] for r in report["suggestions"]}
            assert not set(practice).intersection(proposed)
            metrics[mode] = sum(
                abs(proposed.get(p, 0) - accepted.get(p, 0)) for p in heldout
            )
        assert metrics["calibrated"] < metrics["start"]
        assert (metrics["calibrated"] > metrics["percent"]) == (
            name == "Cotyl" and tag == "en"
        )
        profiles[tag] = {
            "examples": len(pairs_in_script),
            "test": len(heldout),
            "errors": metrics,
            "calibration": report["tuning"],
        }
        print(name, "from", tag, len(heldout), metrics, flush=True)
    save(root / "cross-script.json", profiles)


def trial(name, original, root):
    cotyl = name == "Cotyl"
    data = HERE / name.lower()
    practice = data / "fitting.json"
    accepted = pairs(original)
    initial = load(data / "manual.json") if cotyl else {}
    base = root / "Start"
    shutil.copytree(original, base)
    settings = load(base / "outline.json")
    settings["kern"] = initial
    save(base / "outline.json", settings)
    run("build", base)
    args = [
        "--samples",
        practice,
        "--limit",
        "8192",
        "--min-gap",
        "55" if cotyl else "56",
        "--threshold",
        "22" if cotyl else "14",
    ]
    if cotyl:
        args += ["--target", "118"]
    proposals = run("optical", base, *args)
    reviewed = sorted(r["pair"] for r in proposals["suggestions"])
    assert len(reviewed) == (64 if cotyl else 137)
    assert not set(initial).intersection(reviewed)
    chosen = {p: accepted[p] for p in reviewed if p in accepted}
    decisions = save(
        root / "art.json", run("kern", base, save(root / "chosen.json", chosen))
    )
    tuning = save(
        root / "fit.json",
        {"version": 2, "reviewed_pairs": reviewed, "skip_unseen_lower_to_upper": True},
    )
    fonts = []
    results = {}
    for mode, opts in [
        ("Full", []),
        ("Percent", ["--tuning", data / "tuning.json"]),
        ("Calibrated", ["--tuning", tuning]),
    ]:
        folder = root / mode
        shutil.copytree(base, folder)
        # Both the supervised examples and the proposals travel in this
        # conditional edit. Neither needs to be applied to the original.
        patch = root / (mode + ".patch")
        report = run(
            "optical",
            folder,
            *args,
            "--all-pairs",
            "--review",
            decisions,
            *opts,
            "--patch",
            patch,
        )
        if mode == "Calibrated":
            print(name, report["tuning"], flush=True)
            save(root / "calibration.json", report["tuning"])
            assert not report["deferred"]
        run("apply", folder, patch)
        # The largest comparison needs a second batch.
        if report["deferred"]:
            second = root / "rest.patch"
            again = run(
                "optical", folder, *args, "--all-pairs", *opts, "--patch", second
            )
            assert not again["deferred"]
            run("apply", folder, second)
        settings = pairs(folder)
        assert (
            initial.items() <= settings.items() and chosen.items() <= settings.items()
        )
        if mode == "Calibrated":
            assert all(settings.get(p, 0) == accepted.get(p, 0) for p in reviewed)
            assert all(r["gap_after"] >= r["minimum"] for r in report["suggestions"])
        font = folder / (name + ".ttf")
        assert run("compare", original / font.name, font)["unchanged"] == (
            164 if cotyl else 255
        )
        fonts.append(font)
        results[mode] = settings

    # Only compare pairs absent from both the practice text and manual
    # starting values. Repeated pairs count once per actual occurrence.
    words = [
        word
        for lang in ("en", "ru")
        for word in (data / (lang + ".txt")).read_text().split()
    ]
    assert len(set(words)) == 200
    seen = set(adjacent(load(practice))) | set(initial)
    unseen = [p for p in adjacent(words) if p not in seen]
    assert set(reviewed).issubset(seen)
    metrics = {}
    for name2, setting in {"Start": initial, **results}.items():

        def diff(p, values=setting):
            return abs(values.get(p, 0) - accepted.get(p, 0))

        metrics[name2] = [
            len(setting),
            sum(map(diff, unseen)),
            sum(map(diff, set(unseen))),
        ]
    print(name, len(unseen), len(set(unseen)), metrics, flush=True)
    save(root / "distance.json", metrics)
    assert (len(unseen), len(set(unseen))) == ((774, 410) if cotyl else (702, 391))
    assert metrics["Calibrated"][1:] == ([879, 538] if cotyl else [838, 538])
    for other in ("Start", "Full", "Percent"):
        assert all(
            a < b
            for a, b in zip(metrics["Calibrated"][1:], metrics[other][1:], strict=True)
        )
    cross_script(root, name, base, initial, accepted, reviewed, words, args)
    words_file = save(root / "words.json", words)
    fitted = root / "Calibrated"
    gap = 40 if cotyl else 30
    audit = run("clearance", fitted, "--all-pairs", "--min-gap", str(gap))
    print("clearance", audit["coverage"]["checked"], audit["concerns"], flush=True)
    assert (audit["coverage"]["checked"], audit["concerns"]) == (
        (19705, 0) if cotyl else (49600, 31)
    )
    if audit["concerns"]:
        patch = root / "open.patch"
        opening = run(
            "optical",
            fitted,
            "--open-tight",
            "--min-gap",
            str(gap),
            "--all-pairs",
            "--patch",
            patch,
        )
        assert not opening["deferred"]
        assert not set(reviewed).intersection(
            item["pair"] for item in opening["suggestions"]
        )
        after = run("clearance", fitted, patch, "--all-pairs", "--min-gap", str(gap))
        assert not after["concerns"]
        checked = root / "Opened"
        shutil.copytree(fitted, checked)
        assert run("apply", checked, patch)["sha256"] == after["candidate_sha256"]
        final = pairs(checked)
        assert all(final.get(p, 0) == accepted.get(p, 0) for p in reviewed)
        assert not run("clearance", checked, "--all-pairs", "--min-gap", str(gap))[
            "concerns"
        ]
    run(
        "audition",
        *fonts,
        original / (name + ".ttf"),
        "--samples",
        words_file,
        "--sizes",
        "22" if cotyl else "17",
        "--proof",
        root / "Read.html",
    )


if __name__ == "__main__":
    cotyl, sorrel, out = map(Path, sys.argv[1:])
    out.mkdir()
    trial("Cotyl", cotyl / "Initial", out / "Cotyl")
    trial("Sorrel", sorrel / "Control", out / "Sorrel")
