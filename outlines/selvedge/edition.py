"""Extend two returned Selvedge families, keep the failed fit and reopen the rest."""

import json
import shutil
import sys
from pathlib import Path

from accents import LABELS, forms, make
from replay import STYLES, pairs, run, write


def extend(source, root, style, first):
    master = root / style
    shutil.copytree(source, master)
    old = root / f"{style}-base.svg"
    assert run("redraw", master, "--sheet", old)["independent"] == ["0"]
    sheet, sides = make(old.read_text(), int(style == "Bold"), first)
    path = root / f"{style}.svg"
    path.write_text(sheet)
    lines = write(root / "Words.json", LABELS)
    patch = root / f"{style}.patch"
    report = run(
        "sketch",
        master,
        path,
        "--from",
        old,
        "--samples",
        lines,
        # Rebuild the historical failure for the pair and axis comparisons.
        # Both deliverable editions must pass strict sketch review.
        *([] if first else ["--strict"]),
        "--proof",
        root / f"{style}.png",
        "--patch",
        patch,
    )
    write(root / f"{style}.json", report)
    assert report["complete"]
    issues = [(e["rule"], e["group"]) for e in report["lint"]["diagnostics"]]
    assert issues == ([("fused_accent", c) for c in "ẪỄỖ"] if first else [])

    # Ask for ordinary vowels. The inventory supplies the intermediate
    # spellings which still require explicit substitution rules.
    letters = "".join(forms())
    words = write(
        root / "Letters.json", [letters[i : i + 16] for i in range(0, len(letters), 16)]
    )
    inventory = run("attach", master, "--samples", words, "--review", patch)
    write(root / f"{style}-inventory.json", inventory)
    mixed = inventory["mixed"]
    assert mixed["checked"] == 116 and len(mixed["issues"]) == 24
    sub = mixed["recipe"]
    assert len(sub["compose"]) == 24 and not mixed["draw"]
    recipe = write(root / f"{style}-recipe.json", sub)
    group = write(
        root / f"{style}-apply.json", run("attach", master, recipe, "--review", patch)
    )
    run("apply", master, group)
    assert not run("attach", master, "--samples", words)["mixed"]["issues"]

    # Do not assign pairs automatically in the font. Review an ordinary
    # conditional patch. The earlier pairs and independent zero are fixed.
    edges = write(root / "Sides.json", {"left": sides, "right": sides})
    fitted = root / f"{style}-spacing.json"
    rec = run(
        "optical",
        master,
        "--inherit",
        edges,
        "--adapt",
        "--min-gap",
        "44",
        "--limit",
        "8192",
        "--patch",
        fitted,
    )
    write(root / f"{style}-fit.json", rec)
    assert not rec["blocked"] and not rec["deferred"]
    assert run("apply", master, fitted)["sha256"] == rec["candidate_sha256"]
    original = pairs(source)
    current = pairs(master)
    assert all(current[k] == v for k, v in original.items())
    assert (master / "art/u0030.svg").read_bytes() == (
        source / "art/u0030.svg"
    ).read_bytes()
    gaps = run("clearance", master, "--all-pairs", "--min-gap", "44")
    assert gaps["coverage"]["checked"] == 54409
    assert gaps["concerns"] == ({"Regular": 83, "Bold": 14}[style] if first else 0)
    print(
        root.name,
        style,
        len(current) - len(original),
        "added pairs,",
        len(rec["alternatives"]),
        "adapted,",
        gaps["concerns"],
        "short gaps",
    )


def build(source, root, name):
    first = name == "First"
    work = root / (name + "-sources")
    work.mkdir()
    for style in STYLES:
        extend(source / style, work, style, first)
    projects = [work / style for style in STYLES]
    match = run("masters", *projects, "--proof", work / "Master.html")
    assert match["matches"] and match["checked"] == 283
    if first:
        order = [a for a in match["alignment"] if a.get("reason") == "isolated_contour"]
        assert [a["character"] for a in order] == ["ì", "ì"]
    kit = root / (name + ".html")
    package = run("pack", projects[0], "--weights", projects[1], "--tnum", kit)
    dest = root / name
    opened = run("unpack", kit, dest)
    assert package["sha256"] == opened["sha256"]
    for i, style in enumerate(STYLES):
        assert opened["masters"][i]["independent"] == ["0"]
        assert (dest / style / "art/sheet.svg").read_bytes() == (
            work / f"{style}.svg"
        ).read_bytes()
    cuts = dest / "Cuts"
    report = json.loads((cuts / "report.json").read_bytes())
    assert (report["mapping_count"], report["pairs"], report["compositions"]) == (
        284,
        6430,
        24,
    )
    assert report["kerning_classes"] == {
        "left": {"characters": 211, "classes": 88},
        "right": {"characters": 213, "classes": 83},
    }
    study = run(
        "clearance",
        cuts / "Variable.ttf",
        "--all-pairs",
        "--min-gap",
        "44",
        "--proof",
        dest / "Gaps.html",
    )
    assert study["checked"] == 54409
    assert (len(study["concerns"]), study["within_one_unit"]) == (
        (1060, 981) if first else (1003, 1003)
    )
    assert (
        study["concerns"][0]["pair"] == "GĐ"
        if first
        else study["concerns"][0]["minimum"] > 43.66
    )
    print(name, report["kerning_classes"], study["within_one_unit"], "within one unit")


def edition(base, root):
    root.mkdir()
    for stage in ["First", "Baseline", "Reopened"]:
        build(base / ("Baseline" if stage == "First" else stage), root, stage)


if __name__ == "__main__":
    edition(Path(sys.argv[1]), Path(sys.argv[2]))
