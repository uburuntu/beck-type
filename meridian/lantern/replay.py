"""Fit two map editions into a measured font budget and keep the custom map."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parents[1] / "target/debug/glyphry"


def load(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    return path


def codes(path):
    with TTFont(path) as font:
        return set(font.getBestCmap())


def replay(target, binary):
    def run(*args, error=None):
        proc = subprocess.run([binary, *args], capture_output=True)
        if error:
            assert proc.returncode == 1 and error in json.loads(proc.stderr)["error"], (
                proc
            )
            return
        assert proc.returncode == 0, proc.stderr
        return json.loads(proc.stdout)

    inputs = target / "inputs"
    inputs.mkdir()
    for name in ("base.ttf", "OFL.txt"):
        shutil.copyfile(HERE.parent / name, inputs / name)
    for name in ("initial.json", "index.html", "chart.css"):
        shutil.copyfile(HERE / name, inputs / name)
    first = target / "first"
    starter = inputs / "initial.json"
    report = run("web", starter, first)
    assert report["mappings"] == 619
    assert report == load(first / "report.json")
    assert (
        report["within_budget"]
        and report["bytes"] == (first / "font.woff2").stat().st_size
    )

    # Prepare the new recipe against the files delivered with the first
    # edition. No second copy of the custom preview is supplied here.
    updated = first / "update.json"
    shutil.copyfile(HERE / "greek.json", updated)
    plan = run("web-plan", updated)
    assert plan["ready"] and plan["selected_mappings"] == 698
    profiles = plan["profiles"]
    assert profiles["text"]["within_budget"]
    assert (
        not profiles["code"]["within_budget"] and not profiles["all"]["within_budget"]
    )
    assert (
        "zero" in profiles["text"]["features"]
        and "calt" in profiles["text"]["omitted_features"]
    )
    assert profiles["text"]["bytes"] + profiles["text"]["remaining"] == 35000

    denied = target / "over-budget"
    data = load(updated)
    # A one-byte overrun rejects the whole install. The original kit still plays.
    write(updated, dict(data, max_bytes=profiles["text"]["bytes"] - 1))
    run("web", updated, denied, error="1 over max_bytes")
    assert not denied.exists()
    # Direct source errors and mistakes in selected ranges need different fixes.
    write(updated, dict(data, required="王ŁŁ", ranges=[[32, 126]]))
    missing = run("web-plan", updated)
    assert not missing["ready"] and not missing["profiles"]
    assert missing["source_missing"] == ["U+738B"] and missing[
        "excluded_by_ranges"
    ] == ["U+0141"]
    # The literal include field is a promise, even outside the main ranges.
    write(updated, dict(data, include="王"))
    run("web", updated, denied, error="source lacks U+738B")
    write(updated, dict(data, preview_files=["index.html", "missing.css"]))
    run("web", updated, denied, error="preview file")
    assert not denied.exists()

    shutil.copyfile(HERE / "greek.json", updated)
    revised = target / "revised"
    result = run("web", updated, revised)
    assert result == profiles["text"] == load(revised / "report.json")
    for name in data["preview_files"]:
        original = (HERE / name).read_bytes()
        assert (first / name).read_bytes() == (revised / name).read_bytes() == original
        assert result["preview_sha256"][name] == hashlib.sha256(original).hexdigest()
    after = revised / "font.woff2"
    assert hashlib.sha256(after.read_bytes()).hexdigest() == result["sha256"]
    greek = sorted(chr(cp) for cp in codes(inputs / "base.ttf") if 880 <= cp <= 1023)
    spec = write(target / "allowed.json", {"added": greek})
    delta = run("compare", first / "font.woff2", after, spec)
    assert len(greek) == 79 and delta["matches"] and delta["unchanged"] == 619
    assert result["bytes"] == after.stat().st_size
    for word in ["Ηλίας", "Лукʼян", "Алёна", "Łucja", "ℤoe", "Əli Məmmədov"]:
        assert not run("inspect", after, word)["shaped_missing"], word
    assert run("inspect", after, "王")["shaped_missing"]
    print("Map", report["bytes"], "→", result["bytes"], "bytes.", len(greek), "added.")
    print(
        "For the revised selection", {name: r["bytes"] for name, r in profiles.items()}
    )
    write(target / "plan.json", plan)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=str(DEFAULT))
    parser.add_argument("--keep", type=Path, help="new folder to keep both kits")
    args = parser.parse_args()
    if args.keep:
        args.keep.mkdir()
        replay(args.keep, args.binary)
    else:
        with TemporaryDirectory() as temp:
            replay(Path(temp), args.binary)
