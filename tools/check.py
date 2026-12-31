"""Run the same fast checks locally and on GitHub. Requires Python 3.11+, Rust and Node."""

import json
import os
from pathlib import Path
import subprocess
import sys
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
