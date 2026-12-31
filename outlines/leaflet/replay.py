"""Recreate the private Leaflet project, test revisions and render editable proof files.
Run with Python 3.11+ and glyphry on PATH.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

from design.make import build

if not __debug__:
    raise RuntimeError("Verification requires assertions. Run without -O.")
ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("destination", type=Path, help="A new directory")
parser.add_argument("--png", action="store_true", help="Also rasterize with Inkscape")
args = parser.parse_args()
out = args.destination
out.mkdir()
project = out / "Leaflet"
history = out / "checks"
history.mkdir()
font = project / "Leaflet.ttf"
p, o = "PР", "OО"
manual = ROOT / "design/P-hand.svg"
recut = ROOT / "design/O-recut.svg"
discard = ROOT / "design/P-alternative.svg"


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint():
    return {str(f.relative_to(project)): sha(f) for f in sorted(project.rglob("*")) if f.is_file()}


def run(name, *cmd, fail=False, patch=None):
    proc = subprocess.run(["glyphry", *map(str, cmd)], capture_output=True, check=False)
    if (proc.returncode == 0) == fail:
        raise RuntimeError(f"{name} exited {proc.returncode} {proc.stderr!r} {proc.stdout!r}")
    reply = proc.stderr if fail else proc.stdout
    data = json.loads(reply)
    if patch:
        patch.write_bytes(reply)
    else:
        write(history / (name + ".json"), data)
    print(name, "rejected as expected" if fail else "ok", flush=True)
    return data


def propose(name, *edits):
    f = history / (name + ".patch")
    run(name, "propose", project, *edits, patch=f)
    return f


def compare(name, old, new, key):
    expected = write(history / (name + "-expected.json"), {"redrawn": list(key)})
    delta = run(name, "compare", old, new, expected)
    assert set(delta["changes"]["redrawn"]) == set(key)
    assert delta["changes"]["metrics"] == [] and delta["unchanged"] == 80
    fit = run(name + "-layout", "compare-text", old, new, "--samples", samples)
    assert fit["matches"] and not fit["changes"]
    return delta["changes"]


def trust(name, proposal, label, group, svg, target):
    before = fingerprint()
    plan = run(
        name + "-preview", "preview", project, proposal, label, history / (name + "-review.svg")
    )
    assert fingerprint() == before
    applied = run(name + "-applied", "apply", project, proposal)
    after = fingerprint()
    changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
    assert changed == {target, "Leaflet.ttf"}, changed
    assert plan["sha256"] == applied["sha256"] == sha(font)
    assert set(applied["targets"]) == set(group)
    assert sha(project / target) == sha(svg)
    return sorted(changed)


def reproduce(name):
    before = fingerprint()
    rebuilt = run(name, "build", project)
    assert sha(font) == rebuilt["sha256"] and fingerprint() == before


doctor = run("doctor", "doctor")
build(project)
initial = run("base", "build", project)
settings = json.loads((project / "project.json").read_text())
assert initial["sha256"] == sha(font)
base = history / "base.ttf"
shutil.copyfile(font, base)
copy = json.loads((ROOT / "copy.json").read_text())
samples = write(
    history / "samples.json",
    [spec["label"] for spec in copy.values()]
    + [
        "РАСТИ РОЗА",
        "POPPIES МАКИ",
        "AV TA TO ТА ТО РА",
        "ЁЛКА ЙОД",
        "0123456789",
        settings["required"],
    ],
)
# Day one. Save one overlapping and one unrelated proposal before the manual cut.
overlap = propose("overlap", o, recut, p, discard)
independent = propose("independent", o, recut)
before = fingerprint()
partial = run("one-member", "propose", project, "P", manual, fail=True)
assert fingerprint() == before
first = propose("hand", p, manual)
hand_files = trust("hand", first, "POPPIES РОЗЫ", p, manual, "art/0050.svg")
reproduce("first-rebuild")
day1 = history / "hand.ttf"
shutil.copyfile(font, day1)
manual_delta = compare("hand-delta", base, day1, p)
# Return using only persisted files. Each CLI operation starts a fresh process.
before = fingerprint()
for name, old in [("overlap", overlap), ("independent", independent)]:
    refusal = run(name + "-conflict", "apply", project, old, fail=True)
    assert "conflict" in refusal["error"].lower() and fingerprint() == before
fresh = propose("recut", o, recut)
second_files = trust("recut", fresh, "POPPIES ОГОРОД", o, recut, "art/004F.svg")
assert sha(project / "art/0050.svg") == sha(manual)
reproduce("second-rebuild")
recut_delta = compare("recut-delta", day1, font, o)
# The revision history must lead back to the editable project the game uses.
source = ROOT / "fonts"
assert {k: v for k, v in fingerprint().items() if k != "Leaflet.ttf"} == {
    str(f.relative_to(source)): sha(f)
    for f in source.rglob("*")
    if f.is_file() and f.suffix != ".ttf"
}
all_chars = run("repertoire", "paths", font, settings["required"])
assert not all_chars["shaped_missing"] and not all_chars["missing_direct"]
glyphs = all_chars["glyphs"]
assert len(glyphs) == len(set(settings["required"])) == 82
for char, g in zip(settings["required"], glyphs):
    assert settings["required"].encode()[g["byte"] : g["byte_end"]].decode() == char
    assert bool(all_chars["paths"][str(g["id"])]) == (char != " ")
digits = run("digits", "inspect", font, "0123456789")
assert {g["advance"] for g in digits["glyphs"]} == {580}


def length(result):
    return sum(g["advance"] for g in result["glyphs"])


k0 = length(run("no-kern", "inspect", font, "AV", "--feature", "kern=0"))
k1 = length(run("with-kern", "inspect", font, "AV"))
assert k0 - k1 == 101
assert run("unsupported", "inspect", font, "a")["missing_direct"] == ["U+0061"]
run("no-silent-fallback", "paths", font, "a", fail=True)
subprocess.run(
    [sys.executable, ROOT / "art.py", font, out / "Packet.svg", "--labels", history / "labels"],
    check=True,
)
subprocess.run([sys.executable, ROOT / "specimen.py", font, out / "Alphabet.svg"], check=True)
for tag, spec in copy.items():
    shaped = json.loads((history / "labels" / (tag + ".json")).read_text())
    assert shaped["sha256"] == sha(font)
    group = ET.parse(out / "Packet.svg").find(f".//*[@id='{tag}']")
    assert group.get("aria-label") == spec["label"]
    assert len(list(group[-1])) == len(spec["label"])
for name in ("Packet", "Alphabet"):
    ids = [e.get("id") for e in ET.parse(out / (name + ".svg")).iter() if e.get("id")]
    assert len(ids) == len(set(ids))
    for el in ET.parse(out / (name + ".svg")).iter():
        assert el.tag.split("}")[-1] not in {"text", "image", "script"}
    if args.png:
        subprocess.run(
            [
                "inkscape",
                out / (name + ".svg"),
                "--export-type=png",
                "--export-width=" + ("2000" if name == "Packet" else "1536"),
            ],
            check=True,
        )
proof = write(
    out / "results.json",
    {
        "status": "passed",
        "characters": len(glyphs),
        "labels": len(copy),
        "first_edit": manual_delta,
        "first_edit_files": hand_files,
        "overlapping_stale": "rejected, no files changed",
        "unrelated_stale": "rejected, no files changed",
        "second_edit": recut_delta,
        "second_edit_files": second_files,
        "manual_page_preserved": sha(manual) == sha(project / "art/0050.svg"),
        "manual_sha256": sha(manual),
        "layout_samples": len(json.loads(samples.read_text())),
        "digit_width": 580,
        "AV_tightening": k0 - k1,
        "base_sha256": sha(base),
        "hand_sha256": sha(day1),
        "final_sha256": sha(font),
        "packet_svg_sha256": sha(out / "Packet.svg"),
        "alphabet_svg_sha256": sha(out / "Alphabet.svg"),
    },
)
print(proof.read_text())
