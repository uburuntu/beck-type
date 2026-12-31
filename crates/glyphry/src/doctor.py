"""Report imports under the exact same interpreter isolation as build."""
import importlib
import json
import sys

def version(module):
    try:
        return importlib.import_module(module).__version__
    except (ImportError, AttributeError, OSError):
        return None

print(json.dumps({
    "python": ".".join(map(str, sys.version_info[:3])),
    "fonttools": version("fontTools"),
    "brotli": version("brotli"),
    "uharfbuzz": version("uharfbuzz")
}))
