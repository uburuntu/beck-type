"""Replay the spring master, prove scope and produce one privately editable handoff."""

import json, os, shutil, subprocess, sys, unicodedata
from pathlib import Path
from petals import redraw

if len(sys.argv) != 3:
    raise SystemExit("python3 replay.py HANDOFF.html NEW_FOLDER")
os.umask(0o077)
base = Path(__file__).resolve().parent
kit, out = [Path(a).resolve() for a in sys.argv[1:]]
cli = os.environ.get("GLYPHRY", "glyphry")
cli = shutil.which(cli)
if not cli:
    raise SystemExit("Set GLYPHRY to a Glyphry executable or add it to PATH.")
cli = str(Path(cli).resolve())
out.mkdir()
os.chdir(out)


def read(src):
    return json.loads(Path(src).read_text())


def command(*args, save=None):
    print("glyphry", *args, flush=True)
    result = subprocess.check_output([cli, *args])
    if save:
        Path(save).write_bytes(result)
    return json.loads(result)


def same(a, b):
    assert Path(a).read_bytes() == Path(b).read_bytes(), (a, b)


for f in ["names.json", "expected.json", "labels.json", "protected.json", "RIGHTS.txt"]:
    shutil.copyfile(base / f, f)
original = command("unpack", kit, "source", save="original.json")
same("source/RIGHTS.txt", "RIGHTS.txt")
shutil.copyfile("source/PuffinPocket.ttf", "before.ttf")
shutil.copyfile("source/art/u006A.svg", "before-j.svg")
opt = read("source/outline.json")
command("redraw", "source", "--sheet", "original.svg")
Path("spring.svg").write_text(redraw(Path("original.svg").read_text()))
b = command("board", "source", "spring.svg", save="bounds.json")
assert not any(g["outside"] for g in b["panels"])
command("propose", "source", "--sheet", "spring.svg", "--from", "original.svg", save="spring.patch")
report = command(
    "sheet",
    "source",
    "spring.patch",
    "--samples",
    "names.json",
    "--proof",
    "review.html",
    save="review.json",
)
assert report["previous_samples"]["supported"] == 3
assert report["samples"]["checked"] == report["samples"]["supported"] == 7
assert report["samples"]["missing"] == []
assert {r["group"]: r["extra"] for r in report["groups"] if "extra" in r} == {"iі": "і"}
assert report["sha256"] == "a54718399d3357e94609256ac2ef9f5229e3d3f18ac7510f233c6b26af2e5774"
applied = command("apply", "source", "spring.patch", save="applied.json")
font = "source/PuffinPocket.ttf"
same("before-j.svg", "source/art/u006A.svg")
same("spring.svg", "source/art/sheet.svg")
assert read("source/outline.json")["kern"] == opt["kern"]
assert read("source/project.json")["tabular"] == "0123456789"
assert command("compare", "before.ttf", font, "expected.json", save="changes.json")["matches"]
assert command(
    "compare-text", "before.ttf", font, "--samples", "protected.json", save="position.json"
)["matches"]
for name in read("names.json"):
    r = command("inspect", font, name)
    assert not (r["shaped_missing"] or r["missing_direct"])
    nfd = unicodedata.normalize("NFD", name)
    if name != nfd:
        alt = command("inspect", font, nfd)
        assert not alt["shaped_missing"]
        for a, c in zip(r["glyphs"], alt["glyphs"], strict=True):
            assert all(a[k] == c[k] for k in ["id", "advance", "x", "y_offset"])
for title, flags in [
    ("gaps", ["--samples", "labels.json", "--proof", "gaps.svg"]),
    ("pairs", ["--all-pairs"]),
]:
    r = command("clearance", "source", *flags, save=title + ".json")
    assert r["concerns"] == r["protected_scores_moved"] == 0
packed = command("pack", "source", "Puffin-Spring.html", save="packed.json")
rebuilt = command("unpack", "Puffin-Spring.html", "restored", save="rebuilt.json")
assert report["sha256"] == applied["sha256"] == packed["sha256"] == rebuilt["sha256"]
assert rebuilt["source_sha256"] == packed["source_sha256"]
assert rebuilt["independent"] == ["j"] and rebuilt["pairs"] == original["pairs"] == 304
for path in Path("source").rglob("*"):
    if path.is_file():
        same(path, Path("restored") / path.relative_to("source"))
subprocess.run(
    [sys.executable, base / "poster.py", font, "Pocket-Parade.svg"],
    check=True,
    env=dict(os.environ, GLYPHRY=cli),
)
print("Verified", packed["sha256"])
