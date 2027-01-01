"""Recreate four spacing treatments on each sheet, then use the frozen copy."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from statistics import median

import uharfbuzz as hb
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
WORDS = HERE / "words.json"
FIGURES = "0123456789"
FACES = {"Crema": 120, "Lintel": 96}
TREATMENTS = ("initial", "optical", "manual", "distance")


def save(path, value):
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def run(*args, status=0):
    p = subprocess.run(["glyphry", *args], check=False, capture_output=True)
    assert p.returncode == status, (args, p.stderr, p.stdout[:350])
    return json.loads(p.stdout or p.stderr)


def design(root, name, target):
    folder = root / name
    folder.mkdir()
    draft = folder / "draft.svg"
    draft.write_bytes(
        subprocess.check_output([sys.executable, "-B", HERE / "draw.py", name])
    )
    src = folder / "initial"
    run(
        "init",
        src,
        name,
        "--outline",
        "--empty",
        "--page",
        "-245",
        "990",
        "--space",
        "246",
    )
    patch = folder / "fitted.patch"
    fit = run(
        "bearings",
        src,
        draft,
        "--target",
        str(target),
        "--set",
        HERE / f"{name}.json",
        "--cutout",
        "white",
        "--tabular",
        FIGURES,
        "--samples",
        WORDS,
        "--sizes",
        "22,54",
        "--sheet",
        folder / "fitted.svg",
        "--proof",
        folder / "fitted.png",
        "--patch",
        patch,
    )
    assert fit["adjusted"] == 100
    save(folder / "bearings.json", fit)
    assert run("apply", src, patch)["sha256"] == fit["candidate_sha256"]
    font = src / f"{name}.ttf"
    for kind in TREATMENTS[1:]:
        patch = folder / f"{kind}.patch"
        if kind == "manual":
            save(patch, run("kern", src, HERE / f"{name}.pairs.json"))
        else:
            control = (
                ["--target", str(target)] if kind == "optical" else ["--minimum-only"]
            )
            advice = run(
                "optical",
                src,
                "--samples",
                WORDS,
                "--all-pairs",
                *control,
                "--threshold",
                "32",
                "--min-gap",
                "44",
                "--limit",
                "8192",
                "--patch",
                patch,
                "--proof",
                folder / f"{kind}.png",
                "--sizes",
                "22,54",
            )
            assert (
                advice["checked"] == 7067 and advice["eligible"] == advice["proposed"]
            )
            assert all(s["gap_after"] >= 44 for s in advice["suggestions"])
            save(folder / f"{kind}.json", advice)
        dest = folder / kind
        shutil.copytree(src, dest)
        approved = run("apply", dest, patch)
        if kind != "manual":
            assert approved["sha256"] == advice["candidate_sha256"]
        check = run("compare", font, dest / font.name)
        assert check["unchanged"] == 150
        assert all(not v for v in check["changes"].values())
        clearance = run("clearance", dest, "--kerned", "--min-gap", "44")
        assert clearance["concerns"] == 0
        print(name, kind, len(clearance["lines"]), "pairs checked", flush=True)
    with TTFont(font) as face:
        cmap = face.getBestCmap()
        advances = {face["hmtx"][cmap[ord(c)]][0] for c in FIGURES}
        assert len(advances) == 1
    return folder


def harfbuzz(font, words, lang):
    face = hb.Face(font.read_bytes())
    instance = hb.Font(face)
    widths = []
    for word in words:
        buffer = hb.Buffer()
        buffer.add_str(word)
        buffer.guess_segment_properties()
        buffer.language = lang
        hb.shape(instance, buffer)
        assert len(buffer.glyph_infos) == len(word)
        assert all(g.codepoint for g in buffer.glyph_infos)
        widths.append(sum(g.x_advance for g in buffer.glyph_positions))
    return widths


def measure(folder, name, lang, labels, words):
    fonts = [folder / k / f"{name}.ttf" for k in TREATMENTS]
    audit = run(
        "audition",
        *fonts,
        "--samples",
        labels,
        "--language",
        lang,
        "--sizes",
        "22,54",
        "--proof",
        folder / f"{lang}.html",
    )
    save(folder / f"{lang}-audit.json", audit)
    summaries = {}
    for kind, font, report in zip(TREATMENTS, fonts, audit["fonts"], strict=True):
        assert report["advances"] == harfbuzz(font, words, lang)
        assert not report["same_ink"] and not report["missing_direct"]
        gaps = []
        for i in range(0, len(words), 50):
            chunk = folder / f"{lang}-{i}.json"
            save(chunk, words[i : i + 50])
            safety = run("clearance", folder / kind, "--samples", chunk)
            assert safety["concerns"] == 0
            for line in safety["lines"]:
                for pair in line["pairs"]:
                    assert pair["current"]["relation"] == "separate"
                    if pair["at"][1] == pair["at"][0] + 1:
                        gaps.append(pair["current"]["gap"])
        assert len(gaps) == sum(len(w) - 1 for w in words)
        summaries[kind] = {
            "changed_words": len(report["changed_from_first"]),
            "median_gap": round(median(gaps), 2),
            "min_gap": round(min(gaps), 2),
            "under_44": sum(g < 44 - 1e-8 for g in gaps),
            "over_150": sum(g > 150 for g in gaps),
            "total_pairs": len(gaps),
            "total_advance": sum(report["advances"]),
        }
    return summaries


def open_tight(folder, name):
    # Keep the four frozen treatments unchanged. This is a separate revision.
    src = folder / "optical"
    before = run("clearance", src, "--all-pairs", "--min-gap", "44")
    patch = folder / "open.patch"
    fit = run(
        "optical",
        src,
        "--all-pairs",
        "--open-tight",
        "--min-gap",
        "44",
        "--limit",
        "8192",
        "--patch",
        patch,
        "--proof",
        folder / "open.png",
    )
    save(folder / "open.json", fit)
    assert fit["proposed"] == before["concerns"] and fit["deferred"] == 0
    assert all(s["adjustment"] > 0 and s["gap_after"] >= 44 for s in fit["suggestions"])
    target = folder / "opened"
    shutil.copytree(src, target)
    assert run("apply", target, patch)["sha256"] == fit["candidate_sha256"]
    after = run("clearance", target, "--all-pairs", "--min-gap", "44")
    assert (
        after["coverage"]["checked"] == before["coverage"]["checked"]
        and not after["concerns"]
    )
    assert not run("optical", target, "--all-pairs", "--open-tight", "--min-gap", "44")[
        "proposed"
    ]
    print(
        name,
        fit["proposed"],
        "opened,",
        after["coverage"]["checked"],
        "clear",
        flush=True,
    )


def revision(folder, name):
    package = folder / "package.json"
    run("pack", folder / "optical", "--source", package)
    fresh = folder / "reopened"
    run("unpack", package, fresh)
    run("build", fresh)
    font = fresh / f"{name}.ttf"
    original = folder / "optical" / font.name
    assert font.read_bytes() == original.read_bytes()
    master = folder / "before.svg"
    run("redraw", fresh, "--sheet", master)
    raw = master.read_text()
    assert raw == (folder / "fitted.svg").read_text()
    # Open the lowercase interiors. Preserve the notched ж. On the journal
    # face, give only page number 1 a longer foot, retaining its advance.
    if name == "Crema":
        raw = raw.replace(
            "Q-17 55 48 7L54 -4Q12 8 -21 -34Z", "Q-17 45 39 15Q67 -5 36 -9Q4 5 -21 -34Z"
        )

        def change(match):
            if not match[1][0].islower() or match[1] == "ж":
                return match[0]
            return match[0].replace('stroke-width="104"', 'stroke-width="96"')

        raw = re.sub(r'<g data-chars="([^"]+)"[^\n]*\n<path [^\n]+', change, raw)
        trial = folder / "thin.svg"
        trial.write_text(raw)
        problem = run(
            "sketch",
            fresh,
            trial,
            "--from",
            master,
            "--samples",
            WORDS,
            "--proof",
            folder / "thin.png",
            status=1,
        )
        assert problem["omitted"] == ["л"] and problem["usable"] == 131
        save(folder / "thin.json", problem)
        raw = raw.replace("M78 659.686C166 659.686", "M78 659.686H91C166 659.686")
    else:
        raw = raw.replace("M171 1805.609H491", "M119 1805.609H542")
    revised = folder / "revised.svg"
    revised.write_text(raw)
    edit = folder / "revision.patch"
    next_version = run(
        "sketch",
        fresh,
        revised,
        "--from",
        master,
        "--samples",
        WORDS,
        "--proof",
        folder / "revised.png",
        "--patch",
        edit,
    )
    assert font.read_bytes() == original.read_bytes()
    # Frozen field cases. Both sheets compile, but their joins need review.
    review = next_version["outline_review"]
    assert not review["truncated"] and not review["blocked"]
    findings = review["findings"]
    if name == "Crema":
        turns = {
            f["group"]: f["measurement"]["turn_degrees"]
            for f in findings
            if f["kind"] == "abrupt_terminal" and f["measurement"]["part"] == "flick"
        }
        peers = next(
            f["measurement"] for f in findings if f["kind"] == "terminal_distribution"
        )
        assert set(turns) == set(peers["with"]) == {"aа", *"dhmnuийлнп"}
        assert min(turns.values()) > 60 and "i" in peers["without"]
    else:

        def excess(group):
            return sorted(
                f["measurement"]["excess"]
                for f in findings
                if f["kind"] == "edge_projection" and f["group"] == group
            )

        assert excess("aа") == [8, 10] and excess("d") == [3]
    save(folder / "outline-review.json", review)
    old = json.loads((fresh / "outline.json").read_bytes())
    protected = fresh / "art" / old["drawings"]["ж"]
    saved = protected.read_bytes()
    protected.write_bytes(saved + b"\n")
    assert "conflict" in run("apply", fresh, edit, status=1)["error"]
    assert font.read_bytes() == original.read_bytes()
    protected.write_bytes(saved)
    assert run("apply", fresh, edit)["sha256"] == next_version["candidate_sha256"]
    assert run("build", fresh)["sha256"] == next_version["candidate_sha256"]
    assert json.loads((fresh / "outline.json").read_bytes())["kern"] == old["kern"]
    diff = run("compare", original, font)
    with TTFont(original) as before, TTFont(font) as after:
        assert before.getBestCmap() == after.getBestCmap()
        for c, g in before.getBestCmap().items():
            assert before["hmtx"][g][0] == after["hmtx"][g][0], c
        wanted = (
            {chr(c) for c in before.getBestCmap() if chr(c).islower() and chr(c) != "ж"}
            if name == "Crema"
            else {"1"}
        )
        assert set(diff["changes"]["redrawn"]) == wanted
    assert protected.read_bytes() == saved
    assert not run("clearance", fresh, "--kerned", "--min-gap", "44")["concerns"]
    print(
        name, len(wanted), "redrawn and", len(old["kern"]), "pairs retained", flush=True
    )


def replay(root):
    root.mkdir(parents=True)
    for name, target in FACES.items():
        design(root, name, target)
    training = set()
    for sample in json.loads(WORDS.read_bytes()):
        text = sample if isinstance(sample, str) else sample["text"]
        training.update(text.lower().split())
    data = {}
    for lang in ("en", "ru"):
        words = (HERE / f"{lang}.txt").read_text().split()
        assert len(words) == len({word.lower() for word in words}) == 100
        assert all(w.lower() not in training for w in words)
        labels = root / f"{lang}.json"
        save(labels, words)
        for name in FACES:
            data[name, lang] = measure(root / name, name, lang, labels, words)
            save(root / "results.json", {f"{n} {l}": r for (n, l), r in data.items()})
    for name in FACES:
        open_tight(root / name, name)
        revision(root / name, name)
    from browser import check

    check(root)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
