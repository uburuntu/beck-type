"""Rebuild two game families, replay a mixed revision and check actual spacing."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from fontTools.ttLib import TTFont
import uharfbuzz as hb

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LABEL = "Pine Post 02 / Роса"
POST = {
    "Regular": "1a6bfd55f4d279b15bdaea164ae4593477d6cfb49c4b8b83e9dc52d2bfc4c4d7",
    "Bold": "717aad6039359feaa1b19c8ebd98d25dcf95cc454e678738764cac623edd1366",
}
RALLY = {
    "Regular": "06b056a626119298cf00819cd8ef95f82d073d40274409275510aac52a5a46ff",
    "Italic": "48e09040c8a8b63abc321c15e9867675156b89d3de47ea5e83d96a85c264d86e",
}


def load(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def copy(name, root):
    project = root / name
    project.mkdir()
    for filename in ["family.json", "project.json", "RIGHTS.txt"]:
        shutil.copyfile(HERE / name / "fonts" / filename, project / filename)
    return project


def check_kit(project, report, expected, label, platforms):
    kit = project / report["directory"]
    assert report["source_sha256"] == sha(project / "family.json")
    assert report["notice"] == "RIGHTS.txt" and report["notice_sha256"] == sha(
        kit / report["notice"]
    ) == sha(project / "RIGHTS.txt")
    assert report["css_sha256"] == sha(kit / "family.css")
    files = {name: kit / item["file"] for name, item in report["styles"].items()}
    assert set(kit.iterdir()) == {kit / "family.css", kit / "RIGHTS.txt", *files.values()}
    for style, digest in expected.items():
        assert digest == sha(files[style]) == report["styles"][style]["sha256"]
    cmd = [
        sys.executable,
        ROOT / "tools/check_family.py",
        kit,
        report["family"],
        *expected,
        "--text",
        label,
    ]
    if platforms:
        cmd.extend(["--fontconfig", "--chromium", platforms, "--css", kit / "family.css"])
    subprocess.run(cmd, check=True)
    return files


def post(run, root, platforms):
    project = copy("post", root)
    source = project / "family.json"
    approved = load(source)
    early = load(HERE / "post/early.json")
    changes = {}
    before = load(source)
    for style, tiles in early.items():
        art = approved[style]["art"]
        changes[style] = {c: art[c] for c in tiles}
        before[style]["art"].update(tiles)
    # Deliberately keep a nonstandard escape and Windows line endings.
    raw = (
        json.dumps(before, indent=3, ensure_ascii=False)
        .replace('"ё":', '"\\u0451" :')
        .replace("\n", "\r\n")
        .encode()
    )
    source.write_bytes(raw)
    first = run("build", project)
    originals = {k: project / first["directory"] / v["file"] for k, v in first["styles"].items()}
    old_sha = {style: sha(path) for style, path in originals.items()}
    change = save(root / "changes.json", changes)
    patch = save(root / "mixed.patch", run("propose", project, change))
    svg = root / "both.svg"
    preview = run("preview", project, patch, LABEL, svg, "--language", "ru")
    assert [e.text for e in ET.parse(svg).iter("{http://www.w3.org/2000/svg}text")] == [
        "Regular",
        "Bold",
    ]
    assert source.read_bytes() == raw and not (project / preview["directory"]).exists()
    for style, data in preview["styles"].items():
        assert data["targets"] == sorted(changes[style])
        assert data["protected"] == 141 - len(changes[style])
        sample = data.pop("sample")
        assert not sample["shaped_missing"] and sample["language"] == "ru"
    # An unseen character must be supplied in every style. A donor cannot
    # silently change an omitted Cyrillic alias.
    bad = root / "bad.json"
    run(
        "propose",
        project,
        save(bad, {"Regular": {"*": changes["Regular"]["P"]}}),
        error="matching coverage",
    )
    run("propose", project, save(bad, {"Regular": {"P": changes["Regular"]["P"]}}), error="linked")
    proposal = load(patch)
    proposal["styles"]["Bold"][-1]["before"] = None
    run("apply", project, save(bad, proposal), error="conflict")
    assert source.read_bytes() == raw
    source.write_bytes(raw + b" ")
    run("apply", project, patch, error="conflict")
    assert source.read_bytes() == raw + b" "
    source.write_bytes(raw)
    assert not (project / preview["directory"]).exists()
    result = run("apply", project, patch)
    assert result == preview and load(source) == approved
    assert source.read_bytes().count(b'"\\u0451" :') == 2 and b"\r\n" in source.read_bytes()
    run("apply", project, patch, error="conflict")
    assert run("build", project)["directory"] == result["directory"]
    final = check_kit(project, result, POST, "Post Ёж 12", platforms)
    for style, path in final.items():
        assert old_sha[style] == sha(originals[style])
        expected = save(root / "expected.json", {"redrawn": list(changes[style])})
        diff = run("compare", originals[style], path, expected)
        assert diff["matches"] and diff["unchanged"] == result["styles"][style]["protected"]
    # A later edit to one cut leaves the other byte-identical. The creator
    # wants the first drawing of 2 back, with both letter fixes retained.
    follow = save(root / "one.json", {"Bold": {"2": early["Bold"]["2"]}})
    single = save(root / "one.patch", run("propose", project, follow))
    result = run("apply", project, single)
    assert result["styles"]["Regular"]["sha256"] == POST["Regular"]
    assert result["styles"]["Bold"]["targets"] == ["2"]
    assert load(source)["Regular"] == approved["Regular"]
    # An artist's change to a previous export must survive a rebuild.
    css = project / result["directory"] / "family.css"
    css.write_bytes(css.read_bytes() + b"/* custom */")
    run("build", project, error="existing family export differs")
    assert css.read_bytes().endswith(b"/* custom */")
    print(
        "Pine Post changed P and Р in both cuts and 2 in Bold. A second edit changed only Bold 2."
    )


def measure(font, text):
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    hb.shape(font, b)
    assert all(g.codepoint != 0 for g in b.glyph_infos)
    return sum(s.x_advance for s in b.glyph_positions)


def rally(run, root, platforms):
    project = copy("rally", root)
    result = run("build", project)
    files = check_kit(project, result, RALLY, "ПИТ-СТОП 07", platforms)
    widths = []
    for path in files.values():
        with TTFont(path) as face:
            widths.append({cp: face["hmtx"][name][0] for cp, name in face.getBestCmap().items()})
        font = hb.Font(hb.Face(path.read_bytes()))
        for text, cells in [("ПИТ-СТОП", 60), ("PIT-STOP", 57)]:
            assert measure(font, text) == 64 * cells
        for values in (
            [
                f"{n:06d}"
                for n in [0, 1, 9, 10, 99, 100, 999, 1000, 9999, 10000, 99999, 100000, 999999]
            ],
            [f"{n // 100:02d}.{n % 100:02d}" for n in range(10000)],
        ):
            assert len({measure(font, t) for t in values}) == 1
    assert len(widths[0]) == 76 and widths[0] == widths[1]
    print("Berry Rally kept 76 advances across cuts. Both timers hold steady from 00.00 to 99.99.")


def spacing(run, root):
    project = root / "cafe"
    run("init", project, "Mill Cafe", "--styles", "Regular,Bold")
    source = project / "family.json"
    before = source.read_bytes()
    changes = {
        "Regular": {"art": {"I": ["##."] * 16}, "spacing": {"I": [3, -1]}},
        "Bold": {"I": ["###"] * 16},
    }
    patch = save(root / "new.patch", run("propose", project, save(root / "new.json", changes)))
    preview = run("preview", project, patch, "II", root / "new.svg")
    for data in preview["styles"].values():
        del data["sample"]
    # Editing the file after proposing must not bypass the collision check.
    bad = load(patch)
    bad["spacing"]["Regular"]["I"] = [1, 0]
    run("apply", project, save(root / "cross.patch", bad), error="crosses ink")
    assert source.read_bytes() == before and not (project / "dist").exists()

    result = run("apply", project, patch)
    assert result == preview
    kit = project / result["directory"]
    regular = kit / result["styles"]["Regular"]["file"]
    with TTFont(regular) as face:
        name = face.getBestCmap()[ord("I")]
        assert face["hmtx"][name] == (3 * 64, -64)
        assert face["glyf"][name].xMin == -64
    assert measure(hb.Font(hb.Face(regular.read_bytes())), "II") == 6 * 64
    # show includes the extra column to the left of the first pen position.
    assert run("show", project, "II").splitlines() == [
        "Regular", *(["██ ██  "] * 8), "", "Bold", *(["███ ███ "] * 8)
    ]

    reset = save(root / "reset.json", {"Regular": {"spacing": {"I": None}}})
    patch = save(root / "reset.patch", run("propose", project, reset))
    restored = run("apply", project, patch)
    assert restored["styles"]["Regular"]["targets"] == ["I"]
    assert restored["styles"]["Bold"] == result["styles"]["Bold"] | {"targets": [], "protected": 2}
    assert load(source)["Regular"]["spacing"] == {}
    assert run("show", project, "II").splitlines()[1:9] == ["██  ██  "] * 8
    run("apply", project, patch, error="conflict")
    print("Mill Cafe added I with a negative bearing, then restored its default spacing.")


def replay(args, root):
    def run(*cmd, error=None):
        p = subprocess.run([args.binary, *cmd], capture_output=True)
        if error:
            assert p.returncode == 1 and error in json.loads(p.stderr)["error"], p
            return
        assert p.returncode == 0, p
        return p.stdout.decode() if cmd[0] == "show" else json.loads(p.stdout)

    spacing(run, root)
    post(run, root, args.chromium)
    rally(run, root, args.chromium)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=ROOT / "target/debug/glyphry")
    parser.add_argument("--keep", type=Path, help="new directory to keep the trial")
    parser.add_argument(
        "--chromium", type=Path, help="also test Fontconfig and both Chromium paths on Linux"
    )
    args = parser.parse_args()
    if args.keep:
        args.keep.mkdir()
        replay(args, args.keep)
    else:
        with TemporaryDirectory() as tmp:
            replay(args, Path(tmp))
