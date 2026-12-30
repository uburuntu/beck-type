"""Exercise the handoff on freshly built local code only. Never execute a supplied bundle."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from toolkit import integrity
from toolkit.outputs import Outputs


def run(folder, args, env):
    result = subprocess.run(args, cwd=folder, env=env, capture_output=True, text=True)
    if result.returncode:
        raise ValueError(args, result.stdout, result.stderr)
    return json.loads(result.stdout)


def reproduce(label, family, profile, out):
    """Compare the complete ZIP after changing directories, hash seed and time zone."""
    with TemporaryDirectory() as work:
        root = Path(work)
        env = {k: v for k, v in os.environ.items()
               if k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "PYTHONPATH", "PYTHONHOME")}
        env.update(PYTHONHASHSEED="31", TZ="UTC", UV_OFFLINE="1")
        first = run(ROOT, [sys.executable, "becktype.py", "release", "--family", family,
                           "--profile", profile, "--out", root / "original"], env)
        path, checksum = [Path(f["path"]) for f in first["files"]]
        manifest, contents = integrity.read(path, first["sha256"])
        if checksum.read_text().split() != [first["sha256"], path.name]:
            raise AssertionError("Invalid checksum file")
        # Never extract the reference TTF, WOFF2, proof, delivery manifest or adapter.
        fresh = root / "clean source"
        for name, data in contents.items():
            if name == "profile.json" or name.startswith("compiler/"):
                dest = fresh / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
        env.update(PYTHONHASHSEED="973", TZ="Pacific/Auckland")
        second = run(fresh, ["uv", "run", "--locked", "--project", "compiler", "--python", sys.executable,
                             "python", "compiler/becktype.py", "release", "--family", family,
                             "--profile", "profile.json", "--out", "rebuilt"], env)
        rebuilt = fresh / second["files"][0]["path"]
        if rebuilt.read_bytes() != path.read_bytes():
            _, actual = integrity.read(rebuilt, second["sha256"])
            delta = [k for k in sorted(contents.keys() | actual.keys()) if contents.get(k) != actual.get(k)]
            raise AssertionError((family, path.name, "Rebuild differs", delta))
        for item in (path, checksum):
            out.add(f"{label}/{item.name}", item.read_bytes())
        return {"archive": path.name, "sha256": first["sha256"], "identical": True,
                "compiler": manifest["compiler"]["sha256"], "fonts": first["fonts"]}


def main():
    # Exercise all profile generations, both four-choice sources and both cell widths.
    out = Outputs(ROOT / "dist/releases")
    with TemporaryDirectory() as work:
        ss3 = Path(work) / "profile.json"
        reader = json.loads((ROOT / "examples/reader.json").read_bytes())
        ss3.write_text(json.dumps({**reader, "base": "ss3"}))
        cases = {label: ("pairwise", ROOT / "examples" / f"{name}.json") for label, name in (
            ("reading", "adaptive-reading"), ("adaptive-coding", "adaptive-coding"),
            ("reader", "reader"), ("mixer", "mixer"), ("extended", "extended"))}
        cases["ss3"] = "pairwise", ss3
        cases["wayline"] = "wayline", ROOT / "examples/wayline.json"
        for family in ("wayline-narrow", "signal"):
            cases[family] = family, ROOT / "families" / family / "example.json"
        checks = {label: reproduce(label, family, profile, out)
                  for label, (family, profile) in cases.items()}
    summary = {"version": 1, "bundles": checks}
    out.add("reproducibility.json", (json.dumps(summary, indent=2) + "\n").encode())
    out.publish()
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
