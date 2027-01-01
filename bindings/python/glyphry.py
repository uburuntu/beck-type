"""Local process adapter for a trusted Glyphry binary."""

import json
import os
import subprocess
import sys
from os import PathLike
from pathlib import Path


def _runtime(binary):
    # The private wheel installs this module as glyphry/__init__.py.
    # Leave source imports and explicitly selected binaries on the native path.
    if binary is not None or __package__ != "glyphry":
        return binary if binary is not None else "glyphry", None
    # Resolving the interpreter symlink would escape the installed environment.
    return Path(__file__).parent / "bin" / "glyphry", dict(os.environ, GLYPHRY_PYTHON=sys.executable)


def main():
    """Wheel entry point. Preserve the CLI's streams, signals and exit status."""
    exe, env = _runtime(None)
    os.execve(exe, [str(exe), *sys.argv[1:]], env)


class GlyphryError(RuntimeError):
    """A CLI diagnostic or an unexpected comparison. Read report for details."""

    def __init__(self, status, report):
        self.status = status
        self.report = report
        fallback = "incomplete sketch" if report.get("complete") is False else "comparison did not match"
        super().__init__(report.get("error", fallback))


def invoke(
    command: str, *args: str | PathLike[str], binary: str | PathLike[str] | None = None
) -> dict | list[dict]:
    """Run one JSON command without a shell. Pass each argument separately."""
    exe, env = _runtime(binary)
    result = subprocess.run([exe, command, *args], check=False, capture_output=True, env=env)
    if result.returncode:
        report = json.loads(result.stdout or result.stderr)
        raise GlyphryError(result.returncode, report)
    value = json.loads(result.stdout)
    if command == "propose" and isinstance(value, list) and all(isinstance(v, dict) for v in value):
        return value
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object from Glyphry")  # noqa: TRY004 - preserve adapter API
    return value


def describe(binary: str | PathLike[str] | None = None) -> dict:
    """Query the available commands and check the process protocol."""
    info = invoke("describe", binary=binary)
    protocol = info.get("protocol") if isinstance(info, dict) else None
    if isinstance(protocol, bool) or protocol != 1:
        raise ValueError("Unsupported Glyphry protocol")
    return info
