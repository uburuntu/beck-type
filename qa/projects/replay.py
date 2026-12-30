"""Check a Beck build against committed same-source controls without a network."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def decoded(path):
    """Hash every decoded table with its tag, excluding only head.checkSumAdjustment."""
    result = {}
    with TTFont(path, recalcTimestamp=False) as font:
        for tag in font.reader.keys():
            data = font.reader[tag]
            if tag == "head":
                data = data[:8] + data[12:]
            result[str(tag)] = sha(data)
    return sha(json.dumps(result, sort_keys=True, separators=(",", ":")).encode())


def require(condition, detail):
    if not condition:
        raise SystemExit(detail)


def assess(name, directory, repeat):
    reference = json.loads((HERE / "controls.json").read_text())[name]
    project = HERE / (name + ".json")
    archive = directory / "fonts.zip"
    build = json.loads((directory / "build.json").read_text())
    require(build["project_sha256"] == sha(project.read_bytes()), "Different project file")
    require(build["inputs"] == reference["inputs"], "Different inputs or license")
    require(build["members"]["LICENSE.txt"] == build["inputs"][json.loads(project.read_text())["license"]],
            "License content changed")
    required = set(reference["outputs"])
    require(set(build["members"]) == required | {"LICENSE.txt"}, "Unexpected member set")
    with ZipFile(archive) as bundle:
        expected = sorted([*build["members"], "build.json"])
        require(bundle.namelist() == expected, "Missing, duplicate, unordered or unexpected archive entries")
        for file in expected:
            data = bundle.read(file)
            require(data == (directory / file).read_bytes(), f"Published copy differs from ZIP for {file}")
            if file != "build.json":
                require(sha(data) == build["members"][file], f"Build digest mismatch for {file}")
    same = []
    equivalent = []
    for file, control in reference["outputs"].items():
        path = directory / file
        if sha(path.read_bytes()) == control["sha256"]:
            same.append(file)
        else:
            require(file.endswith((".woff", ".woff2")) and decoded(path) == control.get("tables_sha256"),
                    f"Artifact differs from recorded control for {file}")
            equivalent.append(file)
    if repeat:
        require(archive.read_bytes() == (repeat / "fonts.zip").read_bytes(), "Repeat archive changed")
    return {"project": name, "revision": reference["revision"], "archive_sha256": sha(archive.read_bytes()),
            "byte_identical": same, "decoded_identical": equivalent, "checked_repeat": bool(repeat)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=sorted(json.loads((HERE / "controls.json").read_text())))
    parser.add_argument("output", type=Path)
    parser.add_argument("--repeat", type=Path)
    args = parser.parse_args()
    print(json.dumps(assess(args.project, args.output, args.repeat), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
