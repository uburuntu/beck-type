"""Rehearse the Ukrainian restoration on disposable copies of Roboto Mono."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from fontTools.misc import plistlib


LETTERS = "ҐґЇї"
STYLES = ("RobotoMono", "RobotoMono-Italic")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(beck, repo, work):
    work.mkdir()
    (work / "patches").mkdir()
    shutil.copyfile(repo / "OFL.txt", work / "OFL.txt")

    def command(*args, status=0):
        p = subprocess.run([beck, *args], cwd=work, text=True, stdout=subprocess.PIPE)
        report = json.loads(p.stdout)
        if p.returncode != status:
            failures = {f["file"]: f["issues"] for f in report.get("fonts", []) if f["issues"]}
            raise RuntimeError(f"{args} returned {p.returncode}, {failures or report.get('error')}")
        return report

    # Rebuild with the same project, independent of any original directory paths.
    for name in ("original", "damaged"):
        shutil.copytree(repo / "sources", work / name)
    for master in (work / "damaged").glob("*.ufo"):
        index = master / "glyphs/contents.plist"
        data = plistlib.loads(index.read_bytes())
        for ch in LETTERS:
            filename = data.pop(f"uni{ord(ch):04X}")
            require(Path(filename).name == filename, "Expected simple GLIF filenames")
            (index.parent / filename).unlink()
        index.write_bytes(plistlib.dumps(data))

    def project(folder, check):
        targets = [{"source": f"{folder}/{style}.designspace", "variable": True,
                    "file": style + "-VF.ttf", "web": ["woff2"],
                    "checks": {"widths": [1202 if style.endswith("-Italic") else 1229]}}
                   for style in STYLES]
        checks = {"upem": 2048}
        if check:
            checks.update(languages=["uk"], normalization=["uk"])
        manifest = {"version": 1, "family": "Roboto Mono", "license": "OFL.txt",
                    "epoch": 1796072570, "targets": targets, "checks": checks}
        filename = folder + ".json"
        (work / filename).write_text(json.dumps(manifest, indent=2), encoding="utf8")
        return filename

    original = project("original", True)
    reference = command("plan", original)["inputs"]
    command("build", original, "--out", "reference")
    command("build", project("damaged", False), "--out", "before")
    negative = command("check", project("damaged", True), "--artifacts", "before", status=1)
    for result in negative["fonts"]:
        require({i["code"] for i in result["issues"]} == {"NORMALIZATION_FAILED", "LANGUAGE_INCOMPLETE"},
                result["file"])

    shutil.copytree(work / "damaged", work / "patched")
    for style in STYLES:
        args = ["restore", "damaged/" + style + ".designspace", "--reference", "original", "--chars", LETTERS]
        require(len(command(*args)["masters"]) == 3, "Expected three masters")
        result = command(*args, "--out", style)
        require(len(result["changed"]) == 3, "Expected changes in all three masters")
        for master in result["changed"]:
            # Export one patch per master. Apply it only to a separate damaged copy.
            patch = subprocess.run(["git", "diff", "--no-index", "--binary", "--no-ext-diff",
                                    "damaged/" + master, style + "/" + master],
                                   cwd=work, stdout=subprocess.PIPE)
            require(patch.returncode == 1 and patch.stdout.count(b"diff --git ") == 5,
                    "Expected contents.plist and four drawings")
            (work / "patches" / (master + ".patch")).write_bytes(patch.stdout)
            subprocess.run(["git", "apply", "-p2", "--whitespace=nowarn"], cwd=work / "patched",
                           input=patch.stdout, check=True)
    repaired = project("patched", True)
    expected = {key.replace("original/", "patched/"): value for key, value in reference.items()}
    require(command("plan", repaired)["inputs"] == expected, "Replayed patch changed unrelated source data")
    report = command("build", repaired, "--out", "after", "--baseline", "reference", "--match", "bytes")
    for font in report["fonts"]:
        name = font["file"]
        command("compare", "before/" + name, "after/" + name, "--expect-additions", LETTERS)
        if name.endswith(".ttf"):
            command("proof", "before/" + name, "after/" + name, "--language", "uk", "--out", name + ".html")
    print(json.dumps({"ok": True, "directory": str(work), "archive_sha256": report["archive_sha256"]}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path)
    cli.add_argument("work", type=Path)
    cli.add_argument("--beck", type=Path, required=True, help="Absolute path to the installed CLI")
    args = cli.parse_args()
    if args.work.resolve().is_relative_to(args.repo.resolve()):
        cli.error("Use a fresh working directory outside the upstream checkout")
    run(args.beck.resolve(), args.repo.resolve(), args.work.resolve())
