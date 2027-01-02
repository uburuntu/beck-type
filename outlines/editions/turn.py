"""Reproduce a designer's Crema revision, including a smooth but crowded control."""

import hashlib
import re
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from replay import run, save

# Two borders of the entire downstroke, in Crema's original space before
# its shear. Both choices passed strict review in the independent trial.
TAPER = "V580 C48 614 62 637 89 644 C109 649 111 666 99 677 C86 689 64 699 39 699 C-19 699 -48 646 -48 560"
TURN = "V577 Q48 623 74.75 638.25 T83.25 678.25 T36 703 C-16 703 -48 663 -48 570"
WORDS = [
    "Honey moon",
    "Add sugar",
    "Hazelnut and honey",
    "Hand made",
    "Brazil",
    "Sumatra",
    "Monday",
    "Gingerbread",
    "Корица",
    "Туман",
    "Груша",
    "Аромат утра",
    "Вишня",
    "Ближний Восток",
    "Алтай",
    "Миндаль",
    "Белый шоколад",
    "Жасмин",
    "Медовая дыня",
    "Жжёный сахар",
]


def redraw(text, end):
    # Reproduce the source edit byte for byte. Leave all unrelated groups
    # alone, including the small white cutout inside ж.
    groups = re.split("(?=<g data-chars=)", text)
    groups[0], count = re.subn(r'<defs><path id="flick" [^>]+/></defs>\n', "", groups[0])
    assert count == 1
    seen = []
    for index, group in enumerate(groups[1:], 1):
        if "#flick" not in group:
            continue
        key = re.search('data-chars="([^"]+)"', group)[1]
        seen.append(key)
        path = ""
        if key in ("aа", "d", "u"):
            transform = re.search('transform="(matrix[^"]+)"', group)[1]
            x, top, bottom = re.search(r'M(\d+) ([\d.]+)V([\d.]+)" fill=', group).groups()
            assert x in ("467", "431")
            group = group.replace(f'M{x} {top}V{bottom}" fill=', '" fill=')
            stem = f"M-48 {top}A48 48 0 0 1 48 {top} {end} Z"
            path = f'<path transform="{transform} translate({x} 0)" d="{stem}"/>\n'
        groups[index] = re.sub(r'<use href="#flick" [^>]+/>\n', path, group)
    assert "".join(seen) == "aаdhmnuийлнп"
    return "".join(groups)


def trial(source, root):
    root.mkdir()
    original = root / "Original.html"
    run("pack", source, original)
    study = root / "revision"
    run("unpack", original, study)
    before = root / "before.svg"
    run("redraw", study, "--sheet", before)
    baseline = run("sketch", study, "--strict", "--proof", root / "Baseline.html", status=1)
    assert baseline["lint"]["warnings"] == 12
    for name, end, digest, issues in [
        ("Taper", TAPER, "458948a7919fcc333bdebd9e73e97f688984129b52c2ffa66f150bc6f8f59edf", 18),
        ("Turn", TURN, "a9eafd1fbfbb08bbe6fd1ea832179fb24fa944438d7275b2bb1beb923ba84963", 0),
    ]:
        sheet = root / f"{name}.svg"
        sheet.write_text(redraw(before.read_text(), end))
        assert hashlib.sha256(sheet.read_bytes()).hexdigest() == digest
        patch = root / f"{name}.patch"
        proof = run(
            "sketch",
            study,
            sheet,
            "--from",
            before,
            "--proof",
            root / f"{name}.html",
            "--strict",
            "--patch",
            patch,
        )
        assert proof["complete"] and proof["lint"]["warnings"] == 0
        detail = root / f"{name}-gaps.svg"
        gaps = run("clearance", study, patch, "--all-pairs", "--min-gap", "45", "--proof", detail)
        assert gaps["coverage"]["checked"] == 15337
        assert gaps["concerns"] == 74 + issues
        assert gaps["concern_changes"] == {
            "introduced": issues,
            "worsened": 0,
            "remaining": 74,
            "resolved": 10,
        }
        introduced = {
            p["pair"]: p["candidate"]["gap"]
            for line in gaps["lines"]
            for p in line["pairs"]
            if p.get("change") == "introduced"
        }
        assert len(introduced) == issues
        if issues:
            assert sorted(introduced, key=introduced.get)[:2] == ["uX", "uA"]
            svg = detail.read_text()
            assert svg.index(">uX  ·") < svg.index(">uA  ·") and svg.count(">New</text>") == 12
        print(name, gaps["concern_changes"])
    assert (
        run("apply", study, root / "Turn.patch")["sha256"]
        == "d7ff43e136dd024ed11ec4633001214d7e7d3d7248fde5058a0eccbf5df85c03"
    )
    old, new = source / "Crema.ttf", study / "Crema.ttf"
    plan, labels = root / "change.json", root / "labels.json"
    save(plan, {"version": 1, "redrawn": list("adhmnuаийлнп")})
    save(
        labels,
        [f"{w}   {n}" for w in WORDS for n in ("01", "23", "250", "549", "638", "780", "99")],
    )
    check = run("check", old, new, plan, "--samples", labels, "--proof", root / "Labels.html")
    assert check["matches"] and check["checked"] == 140
    with TTFont(old) as a, TTFont(new) as b:
        for tag in ("GPOS", "hmtx", "cmap", "OS/2"):
            assert a.getTableData(tag) == b.getTableData(tag)
        assert (a["hhea"].minRightSideBearing, b["hhea"].minRightSideBearing) == (7, 16)
    run("pack", study, root / "Revised.html")
    run("unpack", root / "Revised.html", root / "returned")
    assert (root / "returned/Crema.ttf").read_bytes() == new.read_bytes()


if __name__ == "__main__":
    trial(Path(sys.argv[1]) / "Crema/reopened", Path(sys.argv[2]))
