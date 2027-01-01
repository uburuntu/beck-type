"""End-to-end regression, separate from the artist's drawing program."""

import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent


def call(*args, status=0):
    p = subprocess.run(["glyphry", *args], capture_output=True)
    assert p.returncode == status, (args, p.stderr, p.stdout[:500])
    return json.loads(p.stdout or p.stderr)


def drawings(path):
    with TTFont(path) as font:
        glyphs = font["glyf"]
        return {
            chr(c): (font["hmtx"][name][0], glyphs[name].compile(glyphs))
            for c, name in font.getBestCmap().items()
        }


def replay(root):
    root.mkdir(parents=True)
    src = root / "type"
    call(
        "init",
        src,
        "Drowse",
        "--outline",
        "--empty",
        "--page",
        "-230",
        "930",
        "--space",
        "254",
    )
    opts = [
        "--cutout",
        "white",
        "--tabular",
        "0123456789",
        "--samples",
        HERE / "words.json",
        "--sizes",
        "28,68",
        "--hide",
        "nap",
    ]
    for name, flags in [
        ("first", ["--first"]),
        ("offset", ["--offset"]),
        ("aligned", []),
    ]:
        art = root / (name + ".svg")
        art.write_bytes(
            subprocess.check_output([sys.executable, HERE / "draw.py", *flags])
        )
        patch = root / (name + ".patch")
        proof = call(
            "sketch",
            src,
            art,
            *opts,
            "--proof",
            root / (name + ".png"),
            "--patch",
            patch,
            status=int(name == "first"),
        )
        (root / (name + ".json")).write_text(
            json.dumps(proof, indent=2, ensure_ascii=False)
        )
        (bar,) = proof["lower_bars"]
        assert bar["review"] == (name != "aligned")
        assert [b["height"] for b in bar["bars"]] == (
            [0, 0, 0] if name == "aligned" else [0, 61, 55]
        )
        if name == "first":
            assert proof["omitted"] == ["Л"] and proof["usable"] == 69
            assert "SVG x=" in proof["issues"][0]["message"]
            assert not patch.exists()
        else:
            assert (
                proof["complete"]
                and patch.exists()
                and proof["samples"]["supported"] == 6
            )
            assert proof["image"]["without_parts"] == 10
        assert not (src / "Drowse.ttf").exists()
    assert call("apply", src, patch)["sha256"] == proof["candidate_sha256"]
    assert call("build", src)["sha256"] == proof["candidate_sha256"]

    pairs = root / "spacing.patch"
    advice = call(
        "optical",
        src,
        "--samples",
        HERE / "spacing.json",
        "--proof",
        root / "spacing.png",
        "--patch",
        pairs,
    )
    (root / "spacing.json").write_text(json.dumps(advice, ensure_ascii=False, indent=2))
    changes = {s["pair"]: s["adjustment"] for s in advice["suggestions"]}
    assert changes["LT"] < -100 and changes["TA"] == changes["ТА"] < -100
    assert all(s["gap_after"] >= 36 for s in advice["suggestions"])
    assert not changes.keys() & {"SL", "LE", "EE", "EP"}
    old = drawings(src / "Drowse.ttf")
    assert call("apply", src, pairs)["sha256"] == advice["candidate_sha256"]
    assert old == drawings(src / "Drowse.ttf")
    # A wordmark with intentional contacts and previously adjusted pairs.
    moon = HERE.parent / "toovo"
    held = call("optical", moon / "project", "--samples", moon / "labels.json")
    assert held["proposed"] == 0 and held["skipped"] == {
        "existing": 6,
        "intentional_join": 2,
    }

    # Split Cyrillic С from Latin C, with a diamond aperture in the left stem.
    page = root / "exception.svg"
    call("redraw", src, "С", page)
    page.write_text(
        page.read_text().replace('d="M', 'd="M82 350L107 323L132 350L107 377Z M', 1)
    )
    one = root / "one.patch"
    one.write_text(json.dumps(call("propose", src, "--detach", "С", page)))
    call("apply", src, one)
    packed = root / "source.json"
    call("pack", src, "--source", packed)
    copy = root / "reopened"
    call("unpack", packed, copy)
    call("build", copy)
    output = copy / "Drowse.ttf"
    before = output.read_bytes()
    assert before == (src / "Drowse.ttf").read_bytes()
    original = drawings(output)
    assert original["C"] != original["С"]

    # The second editor receives only the package and changes a shared eyelid.
    master = root / "before.svg"
    call("redraw", copy, "--sheet", master)
    next_sheet = root / "next.svg"
    next_sheet.write_text(
        master.read_text().replace('stroke-width="20"', 'stroke-width="25"')
    )
    edit = root / "next.patch"
    proposed = call(
        "sketch",
        copy,
        next_sheet,
        "--from",
        master,
        "--samples",
        HERE / "words.json",
        "--hide",
        "nap",
        "--proof",
        root / "next.png",
        "--patch",
        edit,
    )
    assert proposed["complete"] and output.read_bytes() == before
    assert proposed["settings"]["cutout_source"] == "project"

    # Intervening hand edit must block the stale patch, even in an unrelated file.
    exception = (
        copy / "art" / json.loads((copy / "outline.json").read_text())["drawings"]["С"]
    )
    saved = exception.read_bytes()
    exception.write_bytes(saved + b"\n")
    assert "conflict" in call("apply", copy, edit, status=1)["error"]
    assert output.read_bytes() == before and exception.read_bytes() == saved + b"\n"
    exception.write_bytes(saved)
    result = call("apply", copy, edit)
    assert (
        result["sha256"]
        == proposed["candidate_sha256"]
        == sha256(output.read_bytes()).hexdigest()
    )
    assert call("build", copy)["sha256"] == result["sha256"]
    assert json.loads((copy / "outline.json").read_bytes())["kern"] == changes
    after = drawings(output)
    assert original.keys() == after.keys() and len(after) == 82
    assert all(original[c][0] == after[c][0] for c in after)
    assert {c for c in after if original[c] != after[c]} == set("AАHНMМOОTТ")
    assert {after[c][0] for c in "0123456789"} == {630}
    print(
        "70 panels, 81 drawn characters, 10 changed and 72 preserved. All advances held."
    )


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
