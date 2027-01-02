"""Reconstruct the approved packet from its editable master, seed stamp and kerning."""

import json
import os
import re
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
ORIGINAL = "926dca020a4dcad3ce41bf79101fa931727c45f47d19a0a9709733e6c239c824"


REVISED = "02376094024be7eae05589439ad8fc72fb95606e4ecc0c69969849cfbbe4bf91"


def run(*args, expected=0):
    proc = subprocess.run(["glyphry", *args], capture_output=True, check=False)
    assert proc.returncode == expected, (args, proc.stderr, proc.stdout[:350])
    return json.loads(proc.stdout)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return path


def baseline(root):
    project = root / "Initial"
    run(
        "init",
        project,
        "Cotyl",
        "--outline",
        "--empty",
        "--page",
        "-230",
        "950",
        "--ascent",
        "930",
        "--space",
        "260",
    )
    first = run(
        "propose",
        project,
        "--sheet",
        HERE / "master.svg",
        "--tabular",
        "0123456789",
        "--kern",
        HERE / "pairs.json",
    )
    run("apply", project, save(root / "draft.json", first))
    hand = run("propose", project, "0", HERE / "stamp.svg")
    run("apply", project, save(root / "zero.json", hand))
    font = project / "Cotyl.ttf"
    assert sha256(font.read_bytes()).hexdigest() == ORIGINAL
    kit = root / "Handoff.html"
    report = run("pack", project, kit)
    assert report["pairs"] == 797 and report["independent"] == ["0"]
    assert report["characters"] == 164 and report["groups"] == 145
    print("Standalone font matches independent creator", ORIGINAL)
    return kit


def restore(root):
    root.mkdir()
    kit = baseline(root)
    project = root / "Recipient"
    assert run("unpack", kit, project)["sha256"] == ORIGINAL
    before = root / "before.svg"
    assert run("redraw", project, "--sheet", before)["independent"] == ["0"]
    assert before.read_bytes() == (HERE / "master.svg").read_bytes()
    board = run("board", project, "--proof", root / "board.html")
    assert board["independent"] == ["0"] and not board["outside_sheet"]


def samples(root):
    words = []
    for filename in ["en.txt", "ru.txt"]:
        batch = (HERE / filename).read_text().split()
        assert len(set(batch)) == len(batch) == 100
        words.extend(batch)
    labels = json.loads((HERE / "creator.json").read_bytes()) + json.loads(
        (HERE / "recipient.json").read_bytes()
    )
    assert not set(labels).intersection(words)
    return save(root / "samples.json", labels + words)


def scope():
    # Read the dependency from the original artwork without using either output.
    groups = ElementTree.parse(HERE / "master.svg").findall("./*[@data-chars]")
    uses = {g.get("data-chars"): len(g.findall(".//*[@href='#heel']")) for g in groups}
    affected = [s for s, n in uses.items() if n]
    assert (len(groups), len(affected), sum(uses.values())) == (145, 47, 59)
    chars = set("".join(affected))
    plan = json.loads((HERE / "revision.json").read_bytes())
    assert len(chars) == 53 and chars == set(plan["redrawn"])
    return chars


def preview(root, part):
    project = root / "Recipient"
    before = root / "before.svg"
    revised, count = re.subn(
        r'(?<=<g id="heel">).*?(?=</g>)',
        (HERE / (part + ".svg")).read_text().strip(),
        before.read_text(),
    )
    assert count == 1
    sheet = root / (part + ".svg")
    sheet.write_text(revised)
    patch = root / (part + ".json")
    sketch = run(
        "sketch",
        project,
        sheet,
        "--from",
        before,
        "--strict",
        "--samples",
        HERE / "recipient.json",
        "--sizes",
        "22,50",
        "--proof",
        root / (part + ".png"),
        "--patch",
        patch,
    )
    assert sketch["complete"] and not sketch["image"]["clipped"]
    run("preview", project, patch, "--fonts", root / part)
    assert sha256((project / "Cotyl.ttf").read_bytes()).hexdigest() == ORIGINAL
    return root / part / "Cotyl.ttf"


def audit(original, candidate):
    def extent(gs, name):
        pen = BoundsPen(gs)
        gs[name].draw(pen)
        return pen.bounds

    with TTFont(original) as a, TTFont(candidate) as b:
        for tag in ["cmap", "GPOS", "hhea", "hmtx", "OS/2", "post", "name"]:
            assert a.getTableData(tag) == b.getTableData(tag), tag
        table = a.getBestCmap()
        assert len(table) == 164
        assert {a["hmtx"][table[ord(c)]][0] for c in "0123456789"} == {610}
        sa, sb = a.getGlyphSet(), b.getGlyphSet()
        moved = set()
        for cp, name in table.items():
            boxes = [
                tuple(
                    getattr(f["glyf"][name], key, None)
                    for key in ("xMin", "yMin", "xMax", "yMax")
                )
                for f in (a, b)
            ]
            assert boxes[0] == boxes[1], chr(cp)
            first, second = extent(sa, name), extent(sb, name)
            if first is None or second is None:
                assert first == second
            elif any(abs(x - y) > 1e-7 for x, y in zip(first, second, strict=True)):
                moved.add(chr(cp))
        return moved


def review(root, labels, part):
    original = root / "Initial/Cotyl.ttf"
    rejected = part == "early"
    if rejected:
        candidate = preview(root, part)
        plain = save(
            root / "metrics-only.json", {"version": 1, "redrawn": sorted(scope())}
        )
        assert run("check", original, candidate, plain, "--samples", labels)["matches"]
    else:
        proposed = preview(root, part)
        assert sha256(proposed.read_bytes()).hexdigest() == REVISED
        run("apply", root / "Recipient", root / "heel.json")
        candidate = root / "Recipient/Cotyl.ttf"
        assert proposed.read_bytes() == candidate.read_bytes()
    proof = root / ("Early.html" if rejected else "Revision.html")
    report = run(
        "check",
        original,
        candidate,
        HERE / "revision.json",
        "--samples",
        labels,
        "--proof",
        proof,
        expected=int(rejected),
    )
    assert report["matches"] != rejected and report["actual"]["unchanged"] == 111
    assert set(report["actual"]["changes"]["redrawn"]) == scope()
    assert (
        not report["shifted"]
        and not report["incomplete_after"]
        and not report["incomplete_before"]
    )
    moved = audit(original, candidate)
    assert moved == set(report["changed_ink_bounds"])
    if rejected:
        assert len(moved) == 25
        left, right = report["changed_ink_bounds"]["H"]
        assert abs(left[2] - 720.03030303) < 1e-7 and right[2] == 721
    else:
        assert not moved
    print(
        part, report["checked"], "protected labels,", len(moved), "changed ink bounds"
    )


def reject_unapproved(root, labels):
    summary = root / "summary.md"
    script = HERE.parents[1] / ".github/actions/glyphry-review/report.py"
    env = dict(
        os.environ,
        REVIEW_BEFORE=str(root / "Initial/Cotyl.ttf"),
        REVIEW_AFTER=str(root / "early/Cotyl.ttf"),
        REVIEW_PLAN=str(HERE / "revision.json"),
        REVIEW_SAMPLES=str(labels),
        GITHUB_STEP_SUMMARY=str(summary),
    )
    proc = subprocess.run(
        [sys.executable, "-I", script], env=env, capture_output=True, check=False
    )
    assert proc.returncode == 1 and not proc.stdout and not proc.stderr
    text = summary.read_text()
    assert "Changed ink bounds (25) · U+0048" in text
    assert "Люпин" not in text and "Summer seeds" not in text


def main(root):
    restore(root)
    labels = samples(root)
    review(root, labels, "early")
    reject_unapproved(root, labels)
    review(root, labels, "heel")
    project = root / "Recipient"
    original = root / "Initial"
    kit = root / "Revised.html"
    report = run("pack", project, kit)
    assert report["independent"] == ["0"] and report["pairs"] == 797
    again = root / "Reopened"
    assert run("unpack", kit, again)["sha256"] == REVISED
    for folder in (original, project, again):
        assert (folder / "art/u0030.svg").read_bytes() == (
            HERE / "stamp.svg"
        ).read_bytes()
        assert json.loads((folder / "outline.json").read_bytes())["kern"] == json.loads(
            (HERE / "pairs.json").read_bytes()
        )
        if folder != project:
            report = run("clearance", folder, "--all-pairs", "--min-gap", "40")
            assert report["coverage"]["checked"] == 19705
            assert report["concerns"] == 0, report["concerns"]
    master = root / "accepted.svg"
    run("redraw", again, "--sheet", master)
    assert master.read_bytes() == (root / "heel.svg").read_bytes()
    print(
        "Reopened the second creator's revision with seed and full pair list", REVISED
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
