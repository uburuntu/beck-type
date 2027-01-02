"""Probe new Greek spellings after the 1,000 labels pass. Check the actual stack geometry."""

import json
import math
import sys
from pathlib import Path
from unicodedata import category, combining, normalize

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from readers import shape

HERE = Path(__file__).resolve().parent
FLAGGED = "ἄἅἔἕἤἥἴἵὄὅὔὕὤὥΐῗΰῤῧ"


def check_bounds(path, texts, report):
    # HarfBuzz positions and BoundsPen extrema, independent of Rust.
    shaped = hb.Font(hb.Face(path.read_bytes()))
    count = 0
    with TTFont(path) as font:
        drawings = font.getGlyphSet()
        for text, variants in zip(texts, report["labels"], strict=True):
            for variant in variants:
                assert variant["same_layout"]
                form = variant["forms"][0]
                spelling = text if form == "input" else normalize(form.upper(), text)
                x, boxes = 0, []
                for gid, advance, dx, dy in shape(shaped, spelling, "el"):
                    pen = BoundsPen(drawings)
                    drawings[font.getGlyphName(gid)].draw(pen)
                    l, b, r, t = pen.bounds
                    boxes.append((l + x + dx, b + dy, r + x + dx, t + dy))
                    x += advance
                assert x == variant["advance"]
                for accent in variant["accents"]:
                    if accent["kind"] == "single_glyph":
                        assert len(boxes) == 1
                        continue
                    assert len(accent["measurements"]) == len(boxes) - 1
                    for i, m in enumerate(accent["measurements"], 1):
                        # These Greek sequences only place marks above the previous glyph.
                        assert m["above"] and (m["reference"], m["mark"]) == (i - 1, i)
                        l, _, r, t = boxes[i - 1]
                        ml, mb, mr, _ = boxes[i]
                        for key, expected in (
                            ("vertical_gap", mb - t),
                            ("horizontal_overlap", min(r, mr) - max(l, ml)),
                            ("center_offset", (ml + mr - l - r) / 2),
                        ):
                            assert math.isclose(m[key], expected, abs_tol=1e-6), (
                                text,
                                key,
                                m,
                            )
                        count += 1
    return count


def scan(previous, root, run):
    root.mkdir()
    old = previous / "final" / "Crema.ttf"
    words = [
        c
        for c in map(chr, range(0x1F00, 0x2000))
        if category(c) == "Ll" and any(map(combining, normalize("NFD", c)))
    ]
    assert len(words) == 121

    def inspect(font, labels, name, *extras):
        samples = root / f"{name}.json"
        samples.write_text(json.dumps(labels, ensure_ascii=False))
        return run("inspect", font, "--samples", samples, "--language", "el", *extras)

    full = inspect(old, words, "extended")
    assert len(full["incomplete"]) == 65
    assert full["incomplete"] == full["unchecked_marks"]
    assert "".join(words[n - 1] for n in full["review_marks"]) == FLAGGED
    present = [w for i, w in enumerate(words, 1) if i not in full["incomplete"]]
    before = inspect(old, present, "present")
    assert before["complete"] and not before["different_layout"]
    assert not before["outside_line"] and not before["unchecked_marks"]
    checked = check_bounds(old, present, before)

    # Disable one kind of attachment at a time. The three letters still shape.
    controls = ["ἶ", "ἆ", "ὦ"]
    for feature in ["mark", "mkmk"]:
        off = inspect(old, controls, feature, "--feature", feature + "=0")
        assert off["complete"] and off["review_marks"] == [1, 2, 3]

    project = root / "study"
    run("unpack", previous / "Polytonic.html", project)
    # Rediscover the seven hand-selected combinations from shaped text alone.
    args = ["attach", project, "--samples", root / "extended.json"]
    inventory = run(*args)
    assert inventory["review_marks"] == full["review_marks"]
    assert inventory["incomplete"] == full["incomplete"]
    assert len(inventory["pairs"]) == 29

    def pairs(groups):
        return sorted(
            (on, mark)
            for group in groups["extend"]
            for on in group["on"]
            for mark in group["marks"]
        )

    approved = pairs(json.loads((HERE / "positions-el.json").read_bytes()))
    assert len(approved) == 7
    assert pairs(inventory["draft"]) == approved
    recipe = root / "draft.json"
    recipe.write_text(json.dumps(inventory["draft"]))
    proposal = root / "draft-patch.json"
    proposal.write_text(json.dumps(run("attach", project, recipe)))
    staged = run(*args, "--review", proposal)
    assert not staged["draft"]["extend"] and not staged["review_marks"]
    assert not staged["outside_line"] and staged["incomplete"] == full["incomplete"]
    assert all(p["seated"] for p in staged["pairs"])
    assert run(*args) == inventory

    # Go back to the hand-selected gaps for the final study.
    patch = root / "additional.json"
    patch.write_text(json.dumps(run("attach", project, HERE / "positions-el.json")))
    target = run("preview", project, patch, "--fonts", root / "preview")
    assert run("apply", project, patch)["sha256"] == target["sha256"]
    new = project / "Crema.ttf"
    assert new.read_bytes() == (root / "preview" / "Crema.ttf").read_bytes()
    after = inspect(new, present, "confirmed")
    assert (
        after["complete"] and not after["review_marks"] and not after["unchecked_marks"]
    )
    assert not after["outside_line"] and not after["different_layout"]
    assert checked == check_bounds(new, present, after)
    assert run("compare", old, new)["unchanged"] == 287
    for lang in ["el", "ru", "sa", "vi"]:
        assert run(
            "compare-text",
            old,
            new,
            "--samples",
            previous / f"{lang}.json",
            "--language",
            lang,
        )["matches"]
    # No third spelling, drawing or metric should shift by accident.
    result = run(
        "compare-text",
        old,
        new,
        "--samples",
        root / "present.json",
        "--language",
        "el",
        status=1,
    )
    assert "".join(present[c["index"]] for c in result["changes"]) == FLAGGED
    proof = run(
        "audition",
        old,
        new,
        "--samples",
        root / "present.json",
        "--sizes",
        "17,32,64",
        "--language",
        "el",
        "--proof",
        root / "Stacks.html",
    )
    assert proof["different"] == before["review_marks"]
    print(
        "Greek Extended",
        len(words),
        "complete",
        len(present),
        "changed",
        len(FLAGGED),
        "measured edges per export",
        checked,
    )


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent))
    from replay import run

    scan(Path(sys.argv[1]), Path(sys.argv[2]), run)
