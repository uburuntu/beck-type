"""Bundle the native Cargo artifact in a private, host-specific wheel."""

import json
import platform
import subprocess
import sys
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface
from packaging.tags import mac_platforms
from packaging.version import Version


def native_target():
    host = subprocess.check_output(["rustc", "-vV"], text=True).split("host: ")[1].splitlines()[0]
    match sys.platform, platform.machine(), host:
        case "linux", "x86_64", "x86_64-unknown-linux-gnu":
            # Local install only. No manylinux compatibility claim.
            return host, "linux_x86_64"
        case "darwin", "arm64", "aarch64-apple-darwin":
            return host, next(mac_platforms(arch="arm64"))
        case _:
            raise RuntimeError(
                f"Unsupported Python or Rust host ({sys.platform}, {platform.machine()}, {host})"
            )


class NativeWheel(BuildHookInterface):
    def initialize(self, version, build_data):
        root = Path(self.root).resolve().parents[1]
        host, tag = native_target()
        output = subprocess.check_output(
            [
                "cargo",
                "build",
                "--locked",
                "--release",
                "--target",
                host,
                "--bin",
                "glyphry",
                "--message-format=json-render-diagnostics",
            ],
            text=True,
            cwd=root,
        )
        (exe,) = [
            record["executable"]
            for record in map(json.loads, output.splitlines())
            if record["reason"] == "compiler-artifact"
            and record.get("executable")
            and record["target"]["name"] == "glyphry"
        ]
        info = json.loads(subprocess.check_output([exe, "describe"], cwd=root))
        if Version(info["cli"]) != Version(self.metadata.version):
            raise RuntimeError("Mismatched wheel and CLI versions")
        build_data["pure_python"] = False
        build_data["tag"] = f"py3-none-{tag}"
        build_data["force_include"][exe] = "glyphry/bin/glyphry"
