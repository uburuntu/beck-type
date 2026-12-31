"""Cross-check the public CLI results against binary tables and shaped text."""

from pathlib import Path
from string import digits
import json, sys
from fontTools.ttLib import TTFont
import uharfbuzz as hb

work = Path(sys.argv[1])
art = Path(__file__).resolve().parent / "original"


def read(path):
    return json.loads((work / path).read_text())


def outlines(tt):
    glyphs = tt["glyf"]
    return {chr(c): glyphs[name].compile(glyphs) for c, name in tt.getBestCmap().items()}


def draw_changes(a, b):
    old, new = outlines(a), outlines(b)
    assert old.keys() == new.keys()
    return "".join(c for c in old if old[c] != new[c])


def hbfont(path):
    return hb.Font(hb.Face((work / path / "Sunwheel.ttf").read_bytes()))


def width(s, font, kern=True):
    b = hb.Buffer()
    b.add_str(s)
    b.guess_segment_properties()
    hb.shape(font, b, {"kern": kern})
    assert all(g.codepoint for g in b.glyph_infos)
    return sum(p.x_advance for p in b.glyph_positions)


a, b, c = "01-base", "02-fitted", "03-shine"
base, fitted, shine = (TTFont(work / f / "Sunwheel.ttf") for f in (a, b, c))
assert draw_changes(base, fitted) == "7"
changed = draw_changes(fitted, shine)
assert changed == "BDEFHIJKNPRTUZ"
stable = ["GPOS", "cmap", "hmtx", "hhea", "OS/2"]
assert all(fitted.getTableData(k) == shine.getTableData(k) for k in stable)
assert read("compare.json")["changes"] == dict(
    redrawn=list(changed), metrics=[], added=[], removed=[]
)
assert read("compare-text.json")["matches"] and read("compare-text.json")["checked"] == len(
    read(art / "labels.json")
)
for phase in ("02", "03"):
    check = read(f"clearance-{phase}.json")
    assert check["concerns"] == check["protected_scores_moved"] == 0
pairs = read(art / "kern.json")
assert pairs == read("project/outline.json")["kern"]
assert read("project/project.json")["tabular"] == digits
for f in (hbfont(b), hbfont(c)):
    assert all(width(text, f) - width(text, f, False) == k for text, k in pairs.items())
    assert all(width(d, f) == 650 for d in digits)
    assert all(width(f"{i:04d}", f) == 2600 for i in range(10000))
    assert all(width(f"{s // 60:02d}:{s % 60:02d}", f) == 2880 for s in range(6000))
drawings = read("project/outline.json")["drawings"]
assert (work / "project/art" / drawings["7"]).read_bytes() == (
    work / "seven-new/seven.svg"
).read_bytes()
old, new = ({g["group"]: g for g in read(f"{phase}.json")["groups"]} for phase in (a, c))
assert "hub" in old["L"]["parts"] and new["L"]["parts"] == ["rivet"]
assert new["7"]["change"] == "independent"
assert old["7"]["source_sha256"] != new["7"]["source_sha256"]
assert "".join(ch for ch, row in new.items() if row["change"] == "redrawn") == changed
assert sum(row["change"] == "kept" for row in new.values()) == 27
report = dict(
    drawings=len(drawings),
    hand_drawn_between_rounds="7",
    changed_by_motif=list(changed),
    kept_round="L",
    binary_tables_identical=stable,
    checked_pairs=len(pairs),
    positioning_samples=len(read(art / "labels.json")),
    clearance_concerns=0,
    protected_scores_moved=0,
    four_digit_scores_per_revision={"checked": 10000, "advance": 2600},
    mm_ss_per_revision={"checked": 6000, "advance": 2880},
    digit_advance=650,
    sha256=read("compare.json")["after_sha256"],
)
(work / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
print(report)
