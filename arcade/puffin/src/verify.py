"""Check the actual exports. Works in the same environment as Glyphry."""

import hashlib
import json
import string
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

p = Path(sys.argv[1])


def read(name):
    return json.loads((p / (name + ".json")).read_text())


assert read("toolchain")["matches_pins"]["ttf"]
sha = read("rebuilt")["sha256"]
ttf = p / "final" / "PuffinPocket.ttf"
assert sha == hashlib.sha256(ttf.read_bytes()).hexdigest()
assert sha == read("04-preview")["sha256"] == read("04-approved")["sha256"]
assert read("03-rebuilt")["sha256"] == read("03-approved")["sha256"] == read("all")["font_sha256"]
assert all(read(f"0{i}-preview")["sha256"] == read(f"0{i}-approved")["sha256"] for i in (1, 2))
panels = read("board")["panels"]
assert len(panels) == 135 and not any(v["outside"] for v in panels)
assert sum(len(v["group"]) for v in panels) == 157
assert read("board")["suggested_page"] == [-120, 870]
assert (p / "j-final.svg").read_bytes() == (p / "02-hand.svg").read_bytes()
assert read("j-change")["changes"] == dict(added=[], removed=[], metrics=[], redrawn=["j"])
changes = read("button-change")
assert changes["changes"] == dict(
    added=[], removed=[], metrics=list(".:•…"), redrawn=list("!.:;?iЁё•…")
)
assert all(v["advance"][0] == v["advance"][1] for v in changes["metric_details"].values())
assert all(a == b for a, b in read("shaping")["advances"])
groups = read("revisions")["groups"]
assert [v["group"] for v in groups if v["independent"]] == ["j"]
assert not read("fit-report")["concerns"] and not read("fit-report")["protected_scores_moved"]


def pairs(name):
    lines = read(name)["lines"]
    result = {line["pairs"][0]["pair"]: line["pairs"][0] for line in lines}
    assert len(result) == len(lines)
    return result


# A table-only check misses four uncomfortable gaps.
assert len(pairs("adjusted")) == 302 and not read("adjusted")["concerns"]
expected = {a + b: delta for first, second, delta in read("fit")["rules"] for a in first for b in second}
assert set(pairs("adjusted")) == set(expected)
assert read("font/outline")["kern"] == {**expected, "тт": 5, "fT": 5}
fixes = {"»«", "тт", "fT", "4«"}
assert {k for k, v in pairs("all").items() if "concern" in v["current"]} == fixes
for step in ("all", "four"):
    scope = read(step)["coverage"]
    assert scope["characters"] == 157 and scope["checked"] == 17785
    assert scope["clear_by_bounds"] + len(pairs(step)) == scope["checked"]
check = read("four")
assert check["candidate_sha256"] == sha
assert not check["concerns"]
audit = pairs("four")
assert {k for k, v in audit.items() if "concern" in v["current"]} == fixes
assert {
    k for k, v in audit.items() if v["current"]["origin_delta"] != v["candidate"]["origin_delta"]
} == {"тт", "fT"}
assert audit["4«"]["candidate"]["origin_delta"] == 600
quotes = read("quote-change")
assert quotes["changes"]["redrawn"] == ["«", "»"]
assert not quotes["changes"]["added"] and not quotes["changes"]["removed"]
assert all(v["advance"][0] == v["advance"][1] for v in quotes["metric_details"].values())
details = {
    k: [round(v["current"]["gap"], 3), round(v["candidate"]["gap"], 3)]
    for k, v in audit.items()
    if k in fixes
}
assert all(a < 26 <= b for a, b in details.values())
with TTFont(ttf) as f:
    chars = "".join(map(chr, sorted(f.getBestCmap())))
    ru = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
    assert set(ru + ru.lower() + string.ascii_letters + string.digits + " -'.,!?«»:;") <= set(chars)
    assert set(chars) == set(read("font/project")["required"])
    assert {f["hmtx"][f.getBestCmap()[ord(n)]][0] for n in string.digits} == {600}
    assert f["head"].yMin >= f["hhea"].descent and f["head"].yMax <= f["hhea"].ascent
    assert "kern" in f or "GPOS" in f
res = dict(
    sha256=sha,
    glyphry=read("toolchain")["installed"],
    chars=chars,
    mappings=len(chars),
    groups=len(groups),
    adjusted_pairs=len(read("font/outline")["kern"]),
    checked_pairs=scope["checked"],
    changes=details,
    samples=len(read("samples")),
    button_changes=changes["changes"],
    hand_exception="j",
)
(p / "verified.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n")
print("Checked", res["mappings"], "mappings and", res["adjusted_pairs"], "adjusted pairs.")
