"""Build both approved designs and check every exported pair at eleven settings."""

import json
import subprocess
import sys
from itertools import product
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib.interpolatable import test as correspondence

HERE = Path(__file__).resolve().parent
STYLES = ("Regular", "Bold")
DIGITS = "0123456789"
SAMPLES = HERE / "fitting.json"


def run(*args):
    proc = subprocess.run(["glyphry", *args], check=False, capture_output=True)
    assert proc.returncode == 0, (args, proc.stderr, proc.stdout[:800])
    return json.loads(proc.stdout)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return path


def pairs(project):
    return json.loads((project / "outline.json").read_bytes()).get("kern", {})


def check(project):
    report = run("clearance", project, "--all-pairs", "--min-gap", "44")
    assert not report["concerns"], report["concerns"]
    assert report["coverage"]["checked"] == 14745


def master(root, style):
    subprocess.run([sys.executable, "-B", HERE / "draw.py", style, root], check=True)
    draft = root / (style + "-plain")
    run(
        "init",
        draft,
        "Selvedge",
        "--outline",
        "--empty",
        "--page",
        "-226",
        "960",
        "--ascent",
        "926",
        "--space",
        "246",
    )
    patch = root / (style + "-fit.patch")
    result = run(
        "bearings",
        draft,
        root / f"{style}.svg",
        "--target",
        "108",
        "--min-gap",
        "44",
        "--tabular",
        DIGITS,
        "--sheet",
        root / f"{style}-fit.svg",
        "--samples",
        SAMPLES,
        "--proof",
        root / f"{style}-fit.png",
        "--patch",
        patch,
    )
    assert not result["below_floor"]
    assert run("apply", draft, patch)["sha256"] == result["candidate_sha256"]
    zero = root / f"{style}-zero.svg"
    patch = write(root / f"{style}-zero.patch", run("propose", draft, "0", zero))
    result = run("apply", draft, patch)
    assert result["targets"] == ["0"]
    kit = root / f"{style}-plain.json"
    assert run("pack", draft, "--source", kit)["independent"] == ["0"]
    check(draft)
    final = root / style
    assert run("unpack", kit, final)["sha256"] == result["sha256"]
    fit(final, "restrained", root / style)
    check(final)
    with TTFont(final / "Selvedge.ttf") as face:
        cmap = face.getBestCmap()
        assert len(cmap) == 148
        assert {face["hmtx"][cmap[ord(c)]][0] for c in DIGITS} == {634}
    packet = run("pack", final, root / f"{style}.html")
    assert packet["independent"] == ["0"]
    assert packet["pairs"] == len(pairs(final))


def fit(project, method, base):
    patch = base.with_suffix(".patch")
    report = run(
        "optical",
        project,
        "--samples",
        SAMPLES,
        "--all-pairs",
        "--min-gap",
        "44",
        "--limit",
        "8192",
        "--method",
        method,
        "--patch",
        patch,
        "--proof",
        base.with_suffix(".png"),
    )
    assert (
        report["checked"] == 7088 and not report["deferred"] and not report["blocked"]
    )
    assert run("apply", project, patch)["sha256"] == report["candidate_sha256"]


def adjustment(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    assert len(buf.glyph_infos) == 2
    return sum(
        pos.x_advance - font.get_glyph_h_advance(g.codepoint)
        for pos, g in zip(buf.glyph_positions, buf.glyph_infos, strict=True)
    )


def multiplication(root, cuts, report):
    # Twelve lines on both sides. FontTools independently catches the
    # mismatch on the submitted projects and clears the staged family.
    with (
        TTFont(root / "Regular/Selvedge.ttf") as a,
        TTFont(root / "Bold/Selvedge.ttf") as b,
    ):
        key = a.getBestCmap()[ord("×")]
        (issue,) = correspondence(
            [a.getGlyphSet(), b.getGlyphSet()], glyphs=[key], names=STYLES
        )[key]
        assert issue["type"] == "wrong_start_point" and not issue["reversed"]
        assert issue["value_2"] == 2
    changes = [
        row for row in report["alignment"] if row.get("reason") == "point_travel"
    ]
    assert [(r["character"], r["second_start_offset"]) for r in changes] == [("×", 2)]
    with TTFont(cuts / "Regular.ttf") as a, TTFont(cuts / "Bold.ttf") as b:
        assert not correspondence([a.getGlyphSet(), b.getGlyphSet()], names=STYLES)
    for style in ("Regular", "Medium", "Semibold", "Bold"):
        with TTFont(cuts / f"{style}.ttf") as f:
            xs, ys = zip(*f["glyf"][key].coordinates, strict=True)
            assert max(xs) - min(xs) >= 480 and max(ys) - min(ys) >= 480


def validate(root):
    regular, bold = [root / style for style in STYLES]
    report = run("masters", regular, bold, "--proof", root / "masters.html")
    a, b = pairs(regular), pairs(bold)
    assert (len(a), len(b), len(a.keys() | b.keys())) == (632, 665, 733)
    zeros = {
        "first": sorted(b.keys() - a.keys()),
        "second": sorted(a.keys() - b.keys()),
    }
    assert report["matches"] and report["implicit_zero_pairs"] == zeros
    cuts = root / "Cuts"
    family = run("weights", regular, bold, cuts, "--samples", SAMPLES)
    assert family["pairs"] == 733 and family["implicit_zero_pairs"] == zeros
    assert family["alignment"] == report["alignment"]
    multiplication(root, cuts, report)
    with TTFont(cuts / "Variable.ttf") as vf:
        letters = [chr(k) for k in vf.getBestCmap() if not chr(k).isspace()]
    tests = ["".join(p) for p in product(letters, repeat=2)]
    assert len(tests) == 21609
    for weight, name in family["static"] + [
        (w, "Variable") for w in family["checked_weights"]
    ]:
        font = hb.Font(hb.Face((cuts / f"{name}.ttf").read_bytes()))
        if name == "Variable":
            font.set_variations({"wght": weight})
        for pair in tests:
            expected = (
                a.get(pair, 0)
                + (b.get(pair, 0) - a.get(pair, 0)) * (weight - 400) / 300
            )
            value = adjustment(font, pair)
            assert abs(value - expected) <= 0.501, (name, weight, pair, value, expected)
    print(
        "Pairs",
        len(a),
        len(b),
        family["pairs"],
        "checked",
        len(tests),
        "at eleven settings",
    )


def main(root):
    root.mkdir()
    for style in STYLES:
        master(root, style)
    validate(root)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
