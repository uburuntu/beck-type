"""Check the current design against the pristine private copy, offline. No writes."""

from pathlib import Path
from itertools import product
import json
import hashlib
import subprocess
import xml.etree.ElementTree as et

if not __debug__:
    raise RuntimeError("Use normal Python with checks enabled")


def load(file):
    return json.loads(Path(file).read_bytes())


def digest(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()


def command(*args, payload=None, succeed=True):
    data = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
    p = subprocess.run(["glyphry", *args], input=data, capture_output=True)
    assert p.returncode == int(not succeed), (args, p.returncode, p.stdout[:300], p.stderr[:300])
    return json.loads(p.stdout)


old = "font/PuffinPocket.ttf"
new = "winter/PuffinPocket.ttf"
assert digest(old) == load("incoming.json")["sha256"]
assert digest(new) == digest("trial/PuffinPocket.ttf") == digest("returned/PuffinPocket.ttf")
assert digest("returned/art/u006A.svg") == digest("winter/art/u006A.svg")
assert digest("returned/outline.json") == digest("winter/outline.json")
assert digest("font/project.json") == digest("winter/project.json")
assert digest("winter/RIGHTS.txt") == digest("font/RIGHTS.txt") == digest("RIGHTS.txt")
assert digest("winter/art/u006A.svg") == digest("font/art/u006A.svg")
assert digest("winter/art/sheet.svg") == digest("snow.svg")
assert digest("font/art/sheet.svg") == digest("before.svg")
before, after = load("font/outline.json"), load("winter/outline.json")
assert before.pop("sheet")["cutout"] == after.pop("sheet")["cutout"] == "#ffffff"
assert before == after and len(before["kern"]) == 304 and len(before["drawings"]) == 135
pages = load("report.json")["groups"]
assert [g["group"] for g in pages if g["independent"]] == ["j"]
targets = [g["group"] for g in pages if "button" in g["parts"]]
assert targets == load("expected.json")["redrawn"]
assert sorted(targets) == sorted(
    g for g, f in before["drawings"].items() if digest("winter/art/" + f) != digest("font/art/" + f)
)
assert sum(el.get("href") == "#button" for el in et.parse("snow.svg").iter()) == 15
assert len(load("winter/project.json")["required"]) == 158
assert load("winter/project.json")["tabular"] == "0123456789"
assert all(g["advance"] == 600 for g in pages if g["group"].isdigit())
change = command("compare", old, new, "expected.json")
assert change["matches"] and change["unchanged"] == 148
labels = load("labels.json")
cases = (
    labels
    + ["".join(p) for p in product("0123456789", repeat=2)]
    + list(before["kern"])
    + ["Miri and the snow", "Can I…", "i Ёё !? .:; • …"]
)
for start in range(0, len(cases), 64):
    chunk = cases[start : start + 64]
    result = command("compare-text", old, new, "--samples", "-", payload=chunk)
    assert result["matches"] and result["checked"] == len(chunk)
    for entry, advances in zip(chunk, result["advances"]):
        text = entry if isinstance(entry, str) else entry["text"]
        if text.isdigit():
            assert advances == [len(text) * 600] * 2
assert len(cases) == 431
clearance = load("check/clearance.json")
assert clearance["candidate_sha256"] == digest(new) and len(clearance["lines"]) == len(labels)
assert clearance["concerns"] == clearance["protected_scores_moved"] == 0
print(
    "Verified 10 new drawings, 148 untouched characters, 431 matching placements, 24 clearance checks"
)
control = "check/sheet/PuffinPocket.ttf"
diff = command("compare", old, control)
assert diff["changes"] == dict(redrawn=["j"], metrics=[], added=[], removed=[])
trap = command("compare-text", old, control, "--samples", "trap.json", succeed=False)
assert not trap["matches"] and trap["advances"][:2] == [[1267, 1386], [1113, 1205]]
assert not load("check/sheet/outline.json").get("kern")
print("Sheet-only control lost the star and all kern pairs, even though direct metrics matched")
