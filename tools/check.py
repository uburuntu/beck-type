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


def check_edits(binary):
    results = []
    for prefix in ([binary], [sys.executable, "bindings/python/smoke.py", binary],
                   ["node", "bindings/node/smoke.mjs", binary]):
        with TemporaryDirectory() as tmp:
            curves = Path(tmp) / "outline"
            run(*prefix, "init", curves, "Flare", "--outline")
            redraw = Path(tmp) / "outline.patch"
            redraw.write_text(run(*prefix, "propose", curves, "0", curves / "diamond.svg", capture=True))
            report = run(*prefix, "apply", curves, redraw, capture=True)
            outline = json.loads(report), (curves / "Flare.ttf").read_bytes()
            family = Path(tmp) / "family"
            run(*prefix, "init", family, "Harbor", "--styles", "Regular,Bold")
            drafts = Path(tmp) / "family-changes.json"
            drafts.write_text(json.dumps({"Regular": {"I": ["#"] * 16}, "Bold": {"I": ["##"] * 16}}))
            mixed = run(*prefix, "propose", family, drafts, capture=True)
            family_patch = Path(tmp) / "family.patch"
            family_patch.write_text(mixed)
            group = run(*prefix, "apply", family, family_patch, capture=True)
            anchors = run(*prefix, "anchors", "arcade/port", "Оле́г И́ра", capture=True)
            project = Path(tmp) / "weather"
            shutil.copytree(ROOT / "arcade/crest", project)
            patch = Path(tmp) / "arrows.patch"
            patch.write_text(run(*prefix, "propose", project, project / "arrows.json", capture=True))
            proof = Path(tmp) / "pending.svg"
            preview = run(*prefix, "preview", project, patch, "↑→↓←", proof, capture=True)
            applied = run(*prefix, "apply", project, patch, capture=True)
            results.append((outline, json.loads(mixed), json.loads(group), json.loads(anchors), json.loads(preview), proof.read_bytes(), json.loads(applied),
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
