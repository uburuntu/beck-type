"""Local process adapter for the Glyphry CLI."""

import json
import subprocess
from os import PathLike


def describe(binary: str | PathLike[str] = "glyphry") -> dict:
    """Query a trusted Glyphry executable. Process errors propagate to the caller."""
    info = json.loads(subprocess.check_output([binary, "describe"]))
    if info.get("protocol") != 1:
        raise ValueError("Unsupported Glyphry protocol")
    return info
