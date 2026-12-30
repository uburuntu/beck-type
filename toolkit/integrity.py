"""Verify a release as data. Never extract, import or run a bundled compiler."""
from io import BytesIO
import json
import math
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile, ZIP_STORED

from .fonts import Fault, sha256
from .outputs import archive
from .scaffold import valid_id

MAX_SIZE = 64 * 1024 * 1024
MAX_FILES = 512
MAX_PATH = 255
MAX_JSON = 2 * 1024 * 1024
REQUIRED = {"README.md", "FEATURES.md", "features.json", "specimen.html", "profile.json", "adapter.json",
            "compiler/becktype.py", "compiler/pyproject.toml", "compiler/uv.lock"}


def compiler_digest(index):
    """Cover compiler code, templates and lock separately from the upstream inputs."""
    compiler = {k: v for k, v in index.items() if k.startswith("compiler/") and not k.startswith("compiler/vendor/")}
    return sha256(json.dumps(compiler, sort_keys=True, separators=(",", ":")).encode())


def _check_path(path, seen):
    parts = path.split("/")
    if (len(path) > MAX_PATH or any(
            not re.fullmatch(r"[-A-Za-z0-9_.,\[\] ]+", p) or p.endswith((".", " ")) or p.startswith(" ")
            or re.fullmatch(r"(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", p) for p in parts)):
        raise Fault("RELEASE_PATH", path=path[:MAX_PATH])
    # A file cannot also be an enclosing directory, even on case-insensitive systems.
    key = path.lower()
    if key in seen or any(k.startswith(key + "/") or key.startswith(k + "/") for k in seen):
        raise Fault("RELEASE_PATH", path=path)
    seen.add(key)


def _unpack(data):
    # Canonical archives have an uncommented 22-byte end record, no ZIP64,
    # and 46 bytes of directory metadata per path. Bound the central directory
    # before ZipFile constructs a Python object per member.
    if data[-22:-18] != b"PK\x05\x06" or data[-42:-38] == b"PK\x06\x07" or data[-2:] != b"\0\0":
        raise Fault("RELEASE_ARCHIVE")
    if int.from_bytes(data[-10:-6], "little") > MAX_FILES * (46 + MAX_PATH):
        raise Fault("RELEASE_LIMIT")
    files, seen, total = {}, set(), 0
    path = None
    try:
        with ZipFile(BytesIO(data)) as z:
            if len(z.infolist()) > MAX_FILES:
                raise Fault("RELEASE_LIMIT")
            for member in z.infolist():
                path = member.orig_filename
                _check_path(path, seen)
                total += member.file_size
                if total > MAX_SIZE or (path.endswith(".json") and member.file_size > MAX_JSON):
                    raise Fault("RELEASE_LIMIT", path=path)
                if member.compress_type != ZIP_STORED or member.file_size != member.compress_size or member.flag_bits:
                    raise Fault("RELEASE_ARCHIVE", path=path)
                files[path] = z.read(member)
    except (BadZipFile, ValueError, NotImplementedError, EOFError) as exc:
        raise Fault("RELEASE_ARCHIVE", path=path) from exc
    # Also rejects non-regular modes, variable timestamps, extra fields and hidden bytes.
    if archive(files, stored=True) != data:
        raise Fault("RELEASE_ARCHIVE")
    return files


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def _number(value):
    n = float(value)
    if not math.isfinite(n):
        raise ValueError("Non-finite number")
    return n


def _json(files, path, kind):
    try:
        obj = json.loads(files[path].decode("utf8"), object_pairs_hook=_object,
                         parse_float=_number, parse_constant=_number)
    except (ValueError, RecursionError) as exc:
        raise Fault("RELEASE_JSON", path=path) from exc
    if not isinstance(obj, kind):
        raise Fault("RELEASE_JSON", path=path)
    return obj


def _check_files(files):
    missing = REQUIRED.union({"manifest.json"}) - files.keys()
    if missing:
        raise Fault("RELEASE_FILES", path=min(missing))
    ttf = {k[:-4] for k in files if k.startswith("fonts/") and k.endswith(".ttf")}
    web = {k[:-6] for k in files if k.startswith("fonts/") and k.endswith(".woff2")}
    if not ttf or ttf != web:
        raise Fault("RELEASE_FILES", path=min(ttf ^ web, default="fonts/"))
    manifest = _json(files, "manifest.json", dict)
    index = manifest.get("files")
    if (manifest.get("format") != "beck-type.release" or type(manifest.get("version")) is not int
            or manifest["version"] != 1 or not valid_id(manifest.get("family")) or not isinstance(index, dict)):
        raise Fault("RELEASE_MANIFEST", path="manifest.json")
    mismatch = (files.keys() - {"manifest.json"}) ^ index.keys()
    if mismatch:
        raise Fault("RELEASE_FILES", path=min(mismatch))
    for name, entry in sorted(index.items()):
        if (not isinstance(entry, dict) or type(entry.get("bytes")) is not int
                or entry["bytes"] != len(files[name]) or entry.get("sha256") != sha256(files[name])):
            raise Fault("RELEASE_DIGEST", path=name)
    return manifest


def _strings(record, *keys):
    return isinstance(record, dict) and all(isinstance(record.get(k), str) and record[k] for k in keys)


def _check_metadata(manifest, files):
    index = manifest["files"]
    compiler, sources = manifest.get("compiler"), manifest.get("sources")
    if (not _strings(manifest, "name", "font_version") or not _strings(compiler, "name", "version")
            or not isinstance(compiler.get("dependencies"), dict) or not isinstance(sources, list) or not sources):
        raise Fault("RELEASE_MANIFEST", path="manifest.json")
    if compiler.get("sha256") != compiler_digest(index):
        raise Fault("RELEASE_DIGEST", path="compiler/")
    for source in sources:
        if not _strings(source, "name", "url", "path", "license"):
            raise Fault("RELEASE_MANIFEST", path="manifest.json")
        for field, digest in (("path", "sha256"), ("license", "license_sha256")):
            path = "compiler/" + source[field]
            if not path.startswith("compiler/vendor/") or path not in index:
                raise Fault("RELEASE_FILES", path=path)
            if source.get(digest) != index[path]["sha256"]:
                raise Fault("RELEASE_DIGEST", path=path)
    for path in index:
        if path.endswith(".json"):
            kind = {"features.json": list, "adapter.json": dict, "profile.json": dict}.get(path, (list, dict))
            value = _json(files, path, kind)
            if path == "adapter.json":
                adapter = manifest.get("adapter")
                if (not _strings(adapter, "id") or type(adapter.get("version")) is not int
                        or adapter["id"] != value.get("id") or type(value.get("version")) is not int
                        or adapter["version"] != value["version"]):
                    raise Fault("RELEASE_MANIFEST", path=path)
                if adapter.get("sha256") != index[path]["sha256"]:
                    raise Fault("RELEASE_DIGEST", path=path)


def verify(data, expected=None):
    """Check integrity. Supply a trusted whole-archive digest to pin its identity."""
    if len(data) > MAX_SIZE:
        raise Fault("RELEASE_LIMIT")
    if expected is not None and (not isinstance(expected, str) or expected.lower() != sha256(data)):
        raise Fault("RELEASE_DIGEST", path="archive")
    files = _unpack(data)
    manifest = _check_files(files)
    _check_metadata(manifest, files)
    return manifest, files


def read(path, expected=None):
    """Bound the read even if the file changes size while open."""
    with Path(path).open("rb") as stream:
        return verify(stream.read(MAX_SIZE + 1), expected)
