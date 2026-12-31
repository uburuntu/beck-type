"""Repair a detached acute, revise one vowel, and reproduce the approved web kit."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unicodedata

from fontTools.ttLib import TTFont
import uharfbuzz as hb

HERE = Path(__file__).resolve().parent
PORT = HERE.parent / "port"
NAME = "PortPicnic.ttf"
NAMES = "Оле́г Пётр Мари́я И́ра"


def load(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def shape(font, text):
    buf = hb.Buffer()
    buf.add_utf8(text.encode())
    buf.guess_segment_properties()
    buf.language = "ru"
    hb.shape(font, buf)
    return [
        (g.codepoint, g.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
    ]


def sweep(before, after, expected):
    with TTFont(before) as a, TTFont(after) as b:
        cmap = a.getBestCmap()
        assert cmap == b.getBestCmap()
        assert set(a.reader.keys()) == set(b.reader.keys())
        changed = {t for t in a.reader.keys() if a.reader[t] != b.reader[t]}
        assert changed == {"GPOS", "head"}, changed
    letters = [chr(cp) for cp in cmap if unicodedata.category(chr(cp)).startswith("L")]
    marks = [chr(cp) for cp in cmap if unicodedata.category(chr(cp)).startswith("M")]
    assert len(letters) == 428 and len(marks) == 15
    source, final = [hb.Font(hb.Face(p.read_bytes())) for p in [before, after]]
    changes = set()
    for c in letters:
        for mark in marks:
            text = c + mark
            a = shape(source, text)
            b = shape(final, text)
            if a == b:
                continue
            changes.add(text)
            assert len(a) == len(b) == 2 and a[0] == b[0] and a[1][:4] == b[1][:4], text
    assert changes == expected, changes ^ expected
    print(f"{len(letters) * len(marks):,} letter and mark pairs. Only {len(changes)} changed.")


def replay(binary, root):
    def run(*args, error=None):
        proc = subprocess.run([binary, *args], capture_output=True)
        if error:
            assert proc.returncode == 1 and error in json.loads(proc.stderr)["error"], proc
            return
        assert proc.returncode == 0, proc.stderr
        return json.loads(proc.stdout)

    project = root / "port"
    shutil.copytree(PORT, project)
    font = project / NAME
    source = project / "additions.json"
    before = PORT / NAME
    assert run("build", project)["sha256"] == sha(before)
    original = source.read_bytes()
    target = load(HERE / "targets.json")
    mark = target["mark"]
    expected = {c + mark for c in target["anchors"]}
    sample = " ".join(sorted(expected))
    old = run("inspect", font, sample)
    assert not old["shaped_missing"] and len(old["mark_review"]) == 18
    assert all(m["reason"] == "beside_base" for m in old["mark_review"])
    # Unsupported attached marks and stacks must not quietly disappear.
    mixed = "а\u0327 и\u0301\u0301 П\u0301"
    limited = run("anchors", project, mixed)
    assert len(limited["anchors"]) == 1
    assert (
        limited["unchecked_marks"]
        == run("inspect", font, mixed)["unchecked_marks"]
        == [[0, 4], [5, 11]]
    )
    run("anchors", project, "и\u0301\u0301", error="unsupported mark")
    # Port intentionally tucks an acute beside b's ascender. Overlapping
    # boxes merit visual review but the source has an authored placement.
    protected = run("anchors", project, "b\u0301 е\u0301")
    assert [a["base"] for a in protected["anchors"]] == ["е"]
    assert len(protected["protected"]) == 1 and "U+0062" in protected["protected"][0]
    pending = run("anchors", project, sample)
    rows = pending["anchors"]
    assert len(rows) == 18 and {a["base"] + a["mark"] for a in rows} == expected
    assert all(a["origin"] == target["origin"] for a in rows)
    changed = {a["base"] for a in rows if a["at"] != target["anchors"][a["base"]]}
    assert changed == set("АаЮю")
    patch = save(root / "suggested.patch", pending)
    run("preview", project, patch, NAMES, root / "suggestion.svg")

    # Reject an overlap, an unaligned anchor and a duplicate before changing either file.
    bad = root / "bad.patch"
    for override in [[293, 450], [-2000, 630]]:
        row = dict(rows[0], at=override)
        run("apply", project, save(bad, dict(pending, anchors=[row])), error="clearance")
    run("apply", project, save(bad, dict(pending, anchors=[rows[0]] * 2)), error="duplicate")
    assert source.read_bytes() == original and sha(font) == sha(before)

    # Reuse Latin optical choices for А and а and favor the bowl of Ю and ю.
    for row in rows:
        row["at"] = target["anchors"][row["base"]]
    patch = save(root / "approved.patch", pending)
    tested = run("preview", project, patch, NAMES, root / "approved.svg", "--language", "ru")
    assert not tested["sample"]["mark_review"]
    folder = root / "trial"
    check = run("preview", project, patch, "--fonts", folder)
    assert check["notice"] == "OFL.txt"
    assert sha(folder / "OFL.txt") == check["notice_sha256"] == sha(project / "OFL.txt")
    assert sha(folder / NAME) == check["sha256"] == tested["sha256"]
    assert source.read_bytes() == original and sha(font) == sha(before)
    result = run("apply", project, patch)
    assert result["sha256"] == tested["sha256"] == sha(font)
    assert sha(source) == tested["source_sha256"] == result["source_sha256"]
    assert source.read_bytes().startswith(original.rstrip().removesuffix(b"}").rstrip())
    assert run("build", project)["sha256"] == sha(font)
    run("apply", project, patch, error="conflict")
    comparison = run("compare", before, font, save(root / "expected.json", {}))
    assert comparison["matches"] and comparison["unchanged"] == 576
    sweep(before, font, expected)
    approved = sha(font)

    # Another artist moves just one accent in a branch of the approved kit.
    other = root / "second"
    shutil.copytree(project, other)
    followup = run("anchors", other, "и́ и́")
    (row,) = followup["anchors"]
    assert row["at"] == target["anchors"]["и"]
    row["at"][0] += 45
    next_patch = save(root / "second.patch", followup)
    run("apply", other, next_patch)
    assert sha(other / NAME) == run("build", other)["sha256"]
    sweep(font, other / NAME, {"и́"})
    run("apply", other, next_patch, error="conflict")
    assert sha(font) == approved

    inputs = root / "delivery"
    inputs.mkdir()
    shutil.copyfile(font, inputs / "base.ttf")
    shutil.copyfile(project / "OFL.txt", inputs / "OFL.txt")
    request = dict(
        family="Forest Express",
        source_sha256=approved,
        notice_sha256=sha(inputs / "OFL.txt"),
        required=NAMES,
        ranges=[[32, 126], [1024, 1279], [768, 776]],
        layout="text",
    )
    report = run("web", save(inputs / "recipe.json", request), root / "web")
    assert "mark" in report["features"]
    for delivered in [font, root / "web/font.woff2"]:
        final = run("inspect", delivered, sample, "--language", "ru")
        assert not final["shaped_missing"] and not final["mark_review"]
        assert not final["unrendered"]
        glyphs = final["glyphs"]
        for index, pair in enumerate(sorted(expected)):
            b, m = glyphs[3 * index : 3 * index + 2]
            x, y = target["anchors"][pair[0]]
            assert m["advance"] == 0 and m["x"] - b["x"] == x - target["origin"][0]
            assert m["y_offset"] == y - target["origin"][1]
        plain, comb = [run("inspect", delivered, text) for text in ("Пётр", "Пе\u0308тр")]
        assert [g["id"] for g in plain["glyphs"]] == [g["id"] for g in comb["glyphs"]]
    print(f"Approved TTF and {report['bytes']:,}-byte WOFF2 agree at all 18 anchors.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=HERE.parents[1] / "target/debug/glyphry")
    parser.add_argument("--keep", type=Path, help="new directory to keep the trials")
    args = parser.parse_args()
    if args.keep:
        args.keep.mkdir()
        replay(args.binary, args.keep)
    else:
        with TemporaryDirectory() as tmp:
            replay(args.binary, Path(tmp))
