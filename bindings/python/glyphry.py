"""Local process adapter for a trusted Glyphry binary."""

import json
import subprocess
from os import PathLike


class GlyphryError(RuntimeError):
    """A CLI diagnostic or an unexpected comparison. Read report for details."""

    def __init__(self, status, report):
        self.status = status
        self.report = report
        fallback = "incomplete sketch" if report.get("complete") is False else "comparison did not match"
        super().__init__(report.get("error", fallback))


def invoke(command: str, *args: str | PathLike[str], binary: str | PathLike[str] = "glyphry") -> dict | list[dict]:
    """Run one JSON command without a shell. Pass each argument separately."""
    result = subprocess.run([binary, command, *args], capture_output=True)
    if result.returncode:
        report = json.loads(result.stdout or result.stderr)
        raise GlyphryError(result.returncode, report)
    value = json.loads(result.stdout)
    if command == "propose" and isinstance(value, list) and all(isinstance(v, dict) for v in value):
        return value
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object from Glyphry")
    return value


def describe(binary: str | PathLike[str] = "glyphry") -> dict:
    """Query the available commands and check the process protocol."""
    info = invoke("describe", binary=binary)
    protocol = info.get("protocol") if isinstance(info, dict) else None
    if isinstance(protocol, bool) or protocol != 1:
        raise ValueError("Unsupported Glyphry protocol")
    return info
