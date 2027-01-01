"""Run the same fast checks locally and on GitHub. Requires Python 3.11+, Rust and Node."""

import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
from tempfile import TemporaryDirectory
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def run(*args, capture=False, **kwargs):
    print("+", *args, flush=True)
    return subprocess.run(
        args, cwd=ROOT, check=True, text=True, stdout=subprocess.PIPE if capture else None, **kwargs
    ).stdout


def check_clients():
    # Ask Cargo for the built executable, including any custom target directory.
    output = run(
        "cargo", "build", "--locked", "--bin", "glyphry", "--message-format=json", capture=True
    )
    binary = next(
        item["executable"] for item in map(json.loads, output.splitlines())
        if item.get("executable") and item["target"]["name"] == "glyphry"
    )
    version = tomllib.loads((ROOT / "Cargo.toml").read_text())["workspace"]["package"]["version"]
    direct = json.loads(run(binary, "describe", capture=True))
    expected = {"protocol": 1, "cli": version, "sdk": version}
    if not expected.items() <= direct.items() or "describe" not in direct.get("commands", []):
        raise SystemExit(f"Unexpected CLI description: {direct}")

    for args in [(), ("inspect", "arcade/pip/revised.ttf", "Але\u0308на"),
                 ("inspect", "vendor/ss3/roman.ttf", "Player Љуба", "--language", "sr", "--direction", "rtl"),
                 ("inspect", "vendor/inter/roman.ttf", "AV Ёж 00", "--axis", "opsz=20.5",
                  "--axis", "wght=637.25", "--feature", "tnum=1", "--feature", "kern=0"),
                 ("paths", "vendor/inter/roman.ttf", "AV Ёж 00", "--axis", "wght=637.25",
                  "--feature", "tnum=1", "--feature", "kern=0"),
                 ("propose", "outlines/orbit/fonts", "OО", "outlines/orbit/split.svg",
                  "0", "outlines/orbit/diamond.svg"),
                 ("propose", "arcade/crest", "arcade/crest/arrows.json"),
                 ("accents", "arcade/pip", "Zoë Zoe\u0308 Rīga Živilė"),
                 ("derive", "arcade/rally/fonts", "arcade/rally/cuts.json", "arcade/rally/changes.json"),
                 ("compose", "arcade/pip", "arcade/grove/marks.json"),
                 ("compare-text", "arcade/pip/PipOrchard.ttf", "arcade/pip/revised.ttf", "Алёна 00"),
                 ("compare", "arcade/port/base.ttf", "arcade/port/PortPicnic.ttf"),
                 ("inspect", "missing.ttf", "sample")]:
        python = run(sys.executable, "bindings/python/smoke.py", binary, *args, capture=True)
        node = run("node", "bindings/node/smoke.mjs", binary, *args, capture=True)
        if args and "missing.ttf" in args:
            expected = {"status": 1, "report": {"protocol": 1, "error": "cannot read input file",
                                                 "hint": "glyphry --help"}}
        else:
            expected = json.loads(run(binary, *args, capture=True)) if args else direct
        if not expected == json.loads(python) == json.loads(node):
            raise SystemExit("CLI, Python and Node disagree")
    if json.loads(run(binary, "doctor", capture=True))["matches_pins"]["ttf"]:
        check_edits(binary)
    else:
        print("Skipped binding export tests. See glyphry doctor for the FontTools pin.")


def snapshot(folder):
    return {f.relative_to(folder): f.read_bytes() for f in folder.rglob("*") if f.is_file()}


def try_fonts(prefix, project, patch):
    before = snapshot(project)
    dest = project.with_suffix(".preview")
    report = json.loads(run(*prefix, "preview", project, patch, "--fonts", dest, capture=True))
    if snapshot(project) != before or report.pop("directory") != str(dest):
        raise SystemExit("Preview changed the project or reported the wrong directory")
    notice = report["notice"]
    if (dest / notice).read_bytes() != (project / notice).read_bytes():
        raise SystemExit("Preview notice differs from the project's notice")
    return report, dest


def check_split(prefix, tmp):
    assets = ROOT / "outlines/naxos"
    project = shutil.copytree(assets / "project", tmp / "sticker")
    old = tmp / "round.svg"
    shared = json.loads(run(*prefix, "redraw", project, "Ο", old, capture=True))
    assert shared.pop("file") == str(old) and shared["group"] == "OΟ"
    assert old.read_bytes() == (project / "art/olive.svg").read_bytes()
    patch = tmp / "star.json"
    patch.write_text(run(*prefix, "propose", project, "--detach", "Ο", assets / "star.svg",
                         "--kern", assets / "fit.json", capture=True))
    page = tmp / "fit.html"
    run(*prefix, "spacing", project, patch, "--samples", assets / "labels.json", page)
    trial, fonts = try_fonts(prefix, project, patch)
    after = json.loads(run(*prefix, "apply", project, patch, capture=True))
    assert after["targets"] == ["Ο"] and len(after["pairs"]) == 2
    assert trial["sha256"] == after["sha256"]
    assert (fonts / after["file"]).read_bytes() == (project / after["file"]).read_bytes()
    assert old.read_bytes() == (project / "art/olive.svg").read_bytes()
    return shared, page.read_bytes(), json.loads(patch.read_bytes()), trial, after, snapshot(project)


def check_additions(prefix, tmp):
    digits = ROOT / "arcade/cafe/digits"
    project = shutil.copytree(ROOT / "outlines/toovo/project", tmp / "cafe")
    patch = tmp / "timer.patch"
    patch.write_text(run(*prefix, "propose", project, "--add", "0", digits / "0.svg",
                         "--add", "1", digits / "1.svg", "--add", ":", digits / "colon.svg",
                         "--tabular", "01", capture=True))
    labels = tmp / "clock.json"
    labels.write_text('[{"text":"01:10","guard":true}]')
    report = json.loads(run(*prefix, "clearance", project, patch, "--samples", labels,
                            capture=True))
    assert report["baseline_additions"] == "01:" and not report["protected_scores_moved"]
    trial, fonts = try_fonts(prefix, project, patch)
    result = json.loads(run(*prefix, "apply", project, patch, capture=True))
    assert result["targets"] == ["0", "1", ":"] and result["protected"] == 7
    assert result["sha256"] == trial["sha256"] == report["candidate_sha256"]
    assert (project / "Toovo.ttf").read_bytes() == (fonts / "Toovo.ttf").read_bytes()
    assert json.loads((project / "project.json").read_bytes())["tabular"] == "01"
    return json.loads(patch.read_bytes()), trial, result, report, snapshot(project)


def check_handoff(prefix, project, *, source=False):
    before = snapshot(project)
    reopened = project.with_suffix(".restored")
    flags = ["--source"] if source else []
    dest = project.with_suffix(".json" if source else ".html")
    package = json.loads(run(*prefix, "pack", project, *flags, dest, capture=True))
    assert snapshot(project) == before
    assert package.pop("bytes") == dest.stat().st_size
    result = json.loads(run(*prefix, "unpack", dest, reopened, capture=True))
    font = result.pop("file")
    assert package == result and package["draft"]
    assert (reopened / font).read_bytes() == (project / font).read_bytes()
    for name in ("outline.json", "project.json", package["notice"]):
        assert (reopened / name).read_bytes() == (project / name).read_bytes()
    for page in (project / "art").glob("*.svg"):
        assert (reopened / "art" / page.name).read_bytes() == page.read_bytes()
    if source:
        assert result["icons"] and not result["sheet"]
        assert json.loads(run(*prefix, "icons", reopened, capture=True))["map"]["cable-car"] == chr(0xE704)
    else:
        assert result["regenerated"] == 2
        assert "y = -120 to 870" in (reopened / "README.md").read_text()
    return package, dest.read_bytes(), snapshot(reopened)


def check_sheet(prefix, tmp):
    # Exercise the documented example through each client.
    project = tmp / "lamps"
    run(*prefix, "init", project, "Lamps", "--outline", "--empty", "--page", "-120", "870",
        "--cap-height", "685", "--space", "247")
    assert "y=-120 to 870" in (project / "README.md").read_text()
    guide = (ROOT / "crates/glyphry-cli/src/guide.md").read_text()
    first = guide.split("# Draw a sheet\n", 1)[1].split("<svg", 1)[1].split("</svg>", 1)[0]
    master = tmp / "master.svg"
    master.write_text("<svg" + first + "</svg>")
    fitted = tmp / "fitted.svg"
    sides = json.loads(run(*prefix, "bearings", project, master, "--target", "125",
                           "--sheet", fitted, "--proof", tmp / "fit.png", capture=True))
    assert sides["adjusted"] > 0
    board = tmp / "board.html"
    layout = json.loads(run(*prefix, "board", project, master, "--proof", board, capture=True))
    assert layout["suggested_page"] == [-120, 870] and layout["space"] == 247
    assert [row["group"] for row in layout["panels"]] == ["IІ", "L"]
    patch = tmp / "first.patch"
    patch.write_text(run(*prefix, "propose", project, "--sheet", master, capture=True))
    result = json.loads(run(*prefix, "apply", project, patch, capture=True))
    before = tmp / "before.svg"
    run(*prefix, "redraw", project, "--sheet", before)
    assert before.read_bytes() == master.read_bytes()
    master.write_text(before.read_text().replace('rx="50"', 'rx="10"', 1))
    patch.write_text(run(*prefix, "propose", project, "--sheet", master, "--from", before,
                         capture=True))
    proof = tmp / "letters.html"
    samples = tmp / "lights.json"
    samples.write_text('["ILL","LIL"]')
    report = json.loads(run(*prefix, "sheet", project, patch, "--samples", samples,
                            "--proof", proof, capture=True))
    sketch = tmp / "lamps.png"
    fresh = tmp / "from-sketch.patch"
    draft = json.loads(run(*prefix, "sketch", project, master, "--from", before, "--samples", samples,
                           "--proof", sketch, "--patch", fresh, capture=True))
    assert draft["complete"] and draft["candidate_sha256"] == report["sha256"]
    assert json.loads(fresh.read_bytes()) == json.loads(patch.read_bytes())
    assert report["original_sha256"] == result["sha256"]
    assert [r["group"] for r in report["groups"]] == ["IІ", "L"]
    assert all(r["parts"] == ["stem"] and r["change"] == "redrawn" for r in report["groups"])
    approved = json.loads(run(*prefix, "apply", project, patch, capture=True))
    assert approved["sha256"] == report["sha256"]
    gaps = tmp / "gaps.svg"
    scan = json.loads(run(*prefix, "clearance", project, "--all-pairs", "--min-gap", "25",
                          "--proof", gaps, capture=True))
    assert scan["coverage"]["checked"] == 5
    changes = tmp / "advice.patch"
    proposal = json.loads(run(*prefix, "optical", project, "--samples", samples,
                              "--target", "180", "--patch", changes, capture=True))
    assert proposal["proposed"] > 0
    return (json.loads(patch.read_bytes()), layout, board.read_bytes(), sides, fitted.read_bytes(), report, proof.read_bytes(),
            draft, sketch.read_bytes(), proposal, changes.read_bytes(), scan, gaps.read_bytes(), snapshot(project), check_handoff(prefix, project))


def check_icons(prefix, tmp):
    project = tmp / "night"
    run(*prefix, "init", project, "Nightline", "--outline", "--empty")
    source = ROOT / "arcade/nightline/art/first"
    patch = tmp / "inventory.patch"
    patch.write_text(run(*prefix, "propose", project, "--icons", source / "icons.json",
                         capture=True))
    proof = tmp / "inventory.html"
    report = json.loads(run(*prefix, "icons", project, patch, "--proof", proof, capture=True))
    assert report["map"]["cable-car"] == chr(0xE704)
    result = json.loads(run(*prefix, "apply", project, patch, capture=True))
    assert result["sha256"] == report["sha256"]
    copy = tmp / "cabin.svg"
    run(*prefix, "redraw", project, "@cable-car", copy)
    assert copy.read_bytes() == (source / "cable-car.svg").read_bytes()
    scan = json.loads(run(*prefix, "clearance", project, "--all-pairs", capture=True))
    assert scan["coverage"]["checked"] == len(report["map"]) ** 2
    return (json.loads(patch.read_bytes()), report, proof.read_bytes(), scan, snapshot(project),
            check_handoff(prefix, project, source=True))


def check_edits(binary):
    results = []
    for prefix in ([binary], [sys.executable, "bindings/python/smoke.py", binary],
                   ["node", "bindings/node/smoke.mjs", binary]):
        with TemporaryDirectory() as tmp:
            curves = Path(tmp) / "outline"
            run(*prefix, "init", curves, "Flare", "--outline")
            pairs = Path(tmp) / "pairs.json"
            pairs.write_text('{"AA":-30}')
            adjust = run(*prefix, "kern", curves, pairs, capture=True)
            adjustment = Path(tmp) / "spacing.patch"
            adjustment.write_text(adjust)
            editor = Path(tmp) / "spacing.html"
            labels = Path(tmp) / "labels.json"
            labels.write_text('[{"text":"AA","min_gap":36},{"text":"00","guard":true}]')
            run(*prefix, "spacing", curves, adjustment, "--samples", labels, editor)
            fit = Path(tmp) / "ink.svg"
            ink = json.loads(run(*prefix, "clearance", curves, adjustment, "--samples", labels,
                                 "--proof", fit, capture=True))
            assert ink["concerns"] == 1 and not ink["protected_scores_moved"]
            assert ink["lines"][0]["pairs"][0]["candidate"]["concern"] == "too_close"
            redraw = Path(tmp) / "outline.patch"
            redraw.write_text(run(*prefix, "propose", curves, "0", curves / "diamond.svg", capture=True))
            trial, candidate = try_fonts(prefix, curves, redraw)
            report = run(*prefix, "apply", curves, redraw, capture=True)
            outline = json.loads(report), (curves / "Flare.ttf").read_bytes()
            assert trial["sha256"] == outline[0]["sha256"]
            matches = json.loads(run(*prefix, "compare-text", curves / "Flare.ttf",
                                     candidate / "Flare.ttf", "--samples", labels, capture=True))
            assert matches["matches"] and matches["checked"] == 2
            trial_page = Path(tmp) / "reading.html"
            identical = json.loads(run(*prefix, "audition", curves / "Flare.ttf",
                                       candidate / "Flare.ttf", "--samples", labels,
                                       "--proof", trial_page, capture=True))
            assert not identical["different"] and trial_page.is_file()
            assert identical["groups"] == [[[1, 2]], [[1, 2]]]
            assert (candidate / trial["file"]).read_bytes() == outline[1]
            family = Path(tmp) / "family"
            run(*prefix, "init", family, "Harbor", "--styles", "Regular,Bold")
            drafts = Path(tmp) / "family-changes.json"
            drafts.write_text(json.dumps({"Regular": {"I": ["#"] * 16}, "Bold": {"I": ["##"] * 16}}))
            mixed = run(*prefix, "propose", family, drafts, capture=True)
            family_patch = Path(tmp) / "family.patch"
            family_patch.write_text(mixed)
            draft, cuts = try_fonts(prefix, family, family_patch)
            group = json.loads(run(*prefix, "apply", family, family_patch, capture=True))
            assert draft == {k: v for k, v in group.items() if k != "directory"}
            assert snapshot(cuts) == snapshot(family / group["directory"])
            assert len(snapshot(cuts)) == 4
            anchors = run(*prefix, "anchors", "arcade/port", "Оле́г И́ра", capture=True)
            port = Path(tmp) / "repair"
            run(*prefix, "init", port, "Fathom Flora", "--from", "arcade/port/PortPicnic.ttf",
                "arcade/port/OFL.txt")
            sheet = Path(tmp) / "zero.svg"
            drawing = json.loads(run(*prefix, "redraw", port, "0", sheet, capture=True))
            assert drawing.pop("file") == str(sheet)
            assert drawing["width"] == 586 and drawing["bounds"] == [60, -12, 525, 631]
            recut = Path(tmp) / "recut.json"
            recut.write_text(run(*prefix, "propose", port, "0", "arcade/fathom/edits/lantern.svg",
                                 "7", "arcade/fathom/edits/hook.svg", capture=True))
            proposed, trial_face = try_fonts(prefix, port, recut)
            change = json.loads(run(*prefix, "apply", port, recut, capture=True))
            assert change["targets"] == ["0", "7"] and change["protected"] == 574
            assert proposed["sha256"] == change["sha256"]
            assert (trial_face / change["file"]).read_bytes() == (port / change["file"]).read_bytes()
            project = Path(tmp) / "weather"
            shutil.copytree(ROOT / "arcade/crest", project)
            patch = Path(tmp) / "arrows.patch"
            patch.write_text(run(*prefix, "propose", project, project / "arrows.json", capture=True))
            proof = Path(tmp) / "pending.svg"
            preview = run(*prefix, "preview", project, patch, "↑→↓←", proof, capture=True)
            grid, page = try_fonts(prefix, project, patch)
            applied = run(*prefix, "apply", project, patch, capture=True)
            assert grid["sha256"] == json.loads(applied)["sha256"]
            assert (page / grid["file"]).read_bytes() == (project / "CrestKiln.ttf").read_bytes()
            split = check_split(prefix, Path(tmp))
            additions = check_additions(prefix, Path(tmp))
            icons = check_icons(prefix, Path(tmp))
            letters = check_sheet(prefix, Path(tmp))
            results.append((split, additions, icons, letters, json.loads(adjust), editor.read_bytes(), ink, fit.read_bytes(), matches, trial, outline,
                            json.loads(mixed), group, json.loads(anchors), grid,
                            drawing, sheet.read_bytes(), json.loads(recut.read_text()), proposed, change,
                            json.loads(preview), proof.read_bytes(), json.loads(applied),
                            (project / "CrestKiln.ttf").read_bytes()))
    if not results[0] == results[1] == results[2]:
        raise SystemExit("CLI, Python and Node disagree about grouped edits")


if __name__ == "__main__":
    run(sys.executable, "tests/test_plan.py")
    run("cargo", "fmt", "--all", "--", "--check")
    run("cargo", "clippy", "--locked", "--workspace", "--all-targets", "--", "-D", "warnings")
    run("cargo", "test", "--locked", "--workspace")
    run(
        "cargo", "doc", "--locked", "--workspace", "--no-deps",
        env={**os.environ, "RUSTDOCFLAGS": "-Dwarnings"},
    )
    check_clients()
