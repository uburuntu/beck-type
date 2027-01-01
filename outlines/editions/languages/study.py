"""Extend the reopened Crema project, verify spacing and try 1,000 new name cards."""

import json
import shutil
import sys
from pathlib import Path

from PIL import ImageFont

from extend import extend
from readers import pixels, read
from stack import test as test_attachment

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from replay import run, save


def ambiguity(root):
    repo = HERE.parents[2]
    words = ["Зоя", "Эоя", "3оя"]
    labels = root / "lookalikes.json"
    save(labels, words)
    fonts = [
        repo / "arcade" / name
        for name in ("port/PortPicnic.ttf", "port/base.ttf", "pip/revised.ttf")
    ] + [root / "final/Crema.ttf"]
    report = run(
        "audition",
        *fonts,
        "--samples",
        labels,
        "--language",
        "ru",
        "--sizes",
        "16,32,64",
        "--proof",
        root / "lookalikes.html",
    )
    assert [row["same_ink"] for row in report["fonts"]] == [
        [[1, 2, 3]],
        [[1, 2, 3]],
        [],
        [],
    ]
    for size in (16, 32, 64):
        for i, path in enumerate(fonts):
            font = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
            seen = {pixels(font, w, "ru", (2 * size, 4 * size))[0] for w in words}
            assert len(seen) == (1 if i < 2 else 3), (size, path, len(seen))


def study(base, root):
    root.mkdir(parents=True)
    src = root / "final"
    shutil.copytree(base / "reopened", src)
    before = root / "before.svg"
    run("redraw", src, "--sheet", before)
    svg = root / "expanded.svg"
    svg.write_text(extend(before.read_text()))
    samples = HERE / "words.json"
    drawing = root / "drawing.patch"
    image = run(
        "sketch",
        src,
        svg,
        "--from",
        before,
        "--samples",
        samples,
        "--sizes",
        "22,50",
        "--proof",
        root / "draft.png",
        "--patch",
        drawing,
    )
    assert image["usable"] == 245 and image["samples"]["supported"] == 10
    rules = [
        "optical",
        src,
        "--review",
        drawing,
        "--inherit",
        HERE / "sides.json",
        "--limit",
        "8192",
        "--min-gap",
        "44",
        "--samples",
        samples,
    ]
    exact = run(*rules)
    assert exact["proposed"] == 1496 and len(exact["blocked"]) == 78
    save(root / "exact.json", exact)
    final = root / "accepted.patch"
    adjusted = run(*rules, "--adapt", "--patch", final, "--proof", root / "adapted.png")
    assert not adjusted["blocked"] and adjusted["proposed"] == 1574
    assert len(adjusted["alternatives"]) == 78
    for item in adjusted["alternatives"]:
        assert item["adjustment"] < item["alternative"] < 0
    save(root / "adapted.json", adjusted)
    assert run("apply", src, final)["sha256"] == adjusted["candidate_sha256"]
    accepted = src / "Crema.ttf"
    diff = run("compare", base / "reopened/Crema.ttf", accepted)
    assert diff["unchanged"] == 150 and len(diff["changes"]["added"]) == 131
    old = json.loads((base / "reopened/outline.json").read_bytes())["kern"]
    new = json.loads((src / "outline.json").read_bytes())["kern"]
    assert old.items() <= new.items()
    review = run("clearance", src, "--all-pairs", "--min-gap", "1")
    assert review["coverage"]["checked"] == 38904 and review["concerns"] == 0
    run("pack", src, "--source", root / "expanded.json")
    run("unpack", root / "expanded.json", root / "copy")
    run("build", root / "copy")
    assert (root / "copy/Crema.ttf").read_bytes() == accepted.read_bytes()
    ambiguity(root)
    read(root, run)
    test_attachment(root, run)


if __name__ == "__main__":
    study(Path(sys.argv[1]) / "Crema", Path(sys.argv[2]))
