"""Revise four letters in a downloaded pair. Check the whole interpolated axis."""

import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from replay import HERE, STYLES, check, pairs, run, write

PLAN = HERE / "revision.json"
HEADS = ["FLEECE", "SELVEDGE", "FLAX", "WEFT", "Ель", "Ёлочка", "Берёза", "0123456789"]


def change(path, style):
    # The three SVG groups share this exact outline fragment. Keep the
    # height and root of the bar. Cut its flagged tip to a shuttle point.
    a, b = (319, 355) if style == "Regular" else (307, 367)
    original = f"""M127 {a}H408Q459 {a} 464 242H491
    V438H464Q452 {b} 408 {b}H127Z"""
    shoulder = 39 if style == "Regular" else 50
    tip = 506 if style == "Regular" else 522
    edited = f"""M127 {a}H357Q400 {a} 429 {337 - shoulder}L{tip} 337
    L429 {337 + shoulder}Q400 {b} 357 {b}H127Z"""
    text = path.read_text()
    assert text.count(original) == 3
    return text.replace(original, edited)


def compare(old, new, labels, proof=None):
    args = ["--proof", proof] if proof else []
    r = run("check", old, new, PLAN, "--samples", labels, *args)
    assert r["matches"] and r["actual"]["unchanged"] == 144
    assert not r["changed_ink_bounds"] and not r["shifted"]
    with TTFont(old) as a, TTFont(new) as b:
        for tag in ["hmtx", "GPOS", "cmap"]:
            assert a.getTableData(tag) == b.getTableData(tag), tag


def redraw(root, style, old, new, labels, heads):
    project = new / style
    before = root / (style + "-before.svg")
    sheet = root / (style + "-after.svg")
    assert run("redraw", project, "--sheet", before)["independent"] == ["0"]
    sheet.write_text(change(before, style))
    patch = root / (style + ".patch")
    sketch = run(
        "sketch",
        project,
        sheet,
        "--from",
        before,
        "--strict",
        "--samples",
        heads,
        "--sizes",
        "20,56",
        "--proof",
        root / (style + ".png"),
        "--patch",
        patch,
    )
    assert sketch["complete"] and sketch["samples"]["complete"]
    assert not sketch["image"]["clipped"]
    run("apply", project, patch)
    assert pairs(project) == pairs(old / style)
    check(project)
    assert (project / "art/u0030.svg").read_bytes() == (
        old / style / "art/u0030.svg"
    ).read_bytes()
    compare(
        old / style / "Selvedge.ttf",
        project / "Selvedge.ttf",
        labels,
        root / (style + "-revision.html"),
    )


def instances(folder, weights):
    with TTFont(folder / "Cuts/Variable.ttf", recalcTimestamp=False) as font:
        for w in weights:
            f = instantiateVariableFont(font, {"wght": w})
            f.save(folder / f"{w}.ttf")


def main(origin, root):
    root.mkdir()
    old = origin / "Restored"
    edit = root / "Working"
    new = root / "Reopened"
    kit = root / "Revised.html"
    run("unpack", origin / "Phone.json", edit)
    labels = write(
        root / "labels.json",
        HEADS
        + [
            word
            for lang in ["en", "ru"]
            for word in (HERE / (lang + ".txt")).read_text().split()
        ],
    )
    heads = write(root / "heads.json", HEADS)
    for style in STYLES:
        redraw(root, style, old, edit, labels, heads)
    status = run(
        "masters", edit / "Regular", edit / "Bold", "--proof", root / "Masters.html"
    )
    assert status["matches"]
    run("pack", edit / "Regular", "--weights", edit / "Bold", kit)
    run("unpack", kit, new)
    # Use two separate restorations. No change touches the original pair.
    baseline = root / "Baseline"
    run("unpack", origin / "Family.html", baseline)
    settings = [400, 475, 500, 550, 600, 625, 700]
    for family in (baseline, new):
        instances(family, settings)
    for file in [
        Path("Cuts") / f"{style}.ttf"
        for style in ("Regular", "Medium", "Semibold", "Bold")
    ] + [Path(f"{w}.ttf") for w in settings]:
        compare(baseline / file, new / file, labels)
        print(file, "4 redrawn, 144 unchanged, 208 labels protected", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
