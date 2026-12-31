import json, hashlib, re, time, subprocess
from pathlib import Path
from fontTools.ttLib import TTFont

start = time.monotonic()
kit = Path("kit")
r = json.loads((kit / "report.json").read_text())
for n, k in [
    ("base.ttf", "source_sha256"),
    ("font.woff2", "sha256"),
    ("OFL.txt", "notice_sha256"),
    ("font.css", "css_sha256"),
    ("recipe.json", "recipe_sha256"),
]:
    assert hashlib.sha256((kit / n).read_bytes()).hexdigest() == r[k]
    if n in ["base.ttf", "OFL.txt"]:
        assert (kit / n).read_bytes() == Path(
            "../arcade/port", "PortPicnic.ttf" if n == "base.ttf" else n
        ).read_bytes()
print("hashes ok")
a, b = [
    TTFont(kit / n, checkChecksums=2, lazy=False) for n in ["base.ttf", "font.woff2"]
]


def names(f):
    return {(n.nameID, n.toUnicode()) for n in f["name"].names}


for f in (a, b):
    print(
        len(f["name"].names),
        set((n.platformID, n.platEncID, n.langID) for n in f["name"].names),
    )
    assert f["OS/2"].usWeightClass == 400 and "fvar" not in f
    for table in f.keys():
        f[table]
assert names(a) == names(b)
print(sorted(names(b)))


def cmap(f):
    return {k: f.getGlyphID(v) for k, v in f.getBestCmap().items()}


assert cmap(a) == cmap(b) and len(cmap(a)) == 576
print(
    "576 shared mappings by GID, glyph labels differ",
    sum(a.getBestCmap()[k] != v for k, v in b.getBestCmap().items()),
)
css = (kit / "font.css").read_text()
assert (
    "font-family: 'Sprout Log'" in css
    and "url('font.woff2')" in css
    and "font-weight: 400" in css
)
ranges = set()
for lo, hi in re.findall(r"U\+([A-F0-9]+)(?:-([A-F0-9]+))?", css):
    ranges.update(range(int(lo, 16), int(hi or lo, 16) + 1))
assert ranges == set(cmap(a))
print("CSS match", time.monotonic() - start)
for s in ["Sow basil. Water peas.", "Олег Паша Алёна", "Алёна", "Ә"]:
    results = []
    for n in ["base.ttf", "font.woff2"]:
        t = time.monotonic()
        result = subprocess.run(
            ["glyphry", "inspect", str(kit / n), s], capture_output=True
        )
        print(
            n,
            s,
            result.returncode,
            round(time.monotonic() - t, 3),
            result.stdout.decode().strip(),
        )
        data = json.loads(result.stdout)
        data.pop("sha256")
        results.append(data)
    assert (
        results[0] == results[1]
        and data["shaped_missing"] == (s == "Ә")
        and bool(data["missing_direct"]) == (s == "Ә")
    )
print("PASS", time.monotonic() - start)
