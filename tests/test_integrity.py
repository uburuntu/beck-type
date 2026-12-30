"""Check release containers independently of the font compiler."""
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZipFile, ZipInfo

from toolkit import integrity
from toolkit.fonts import Fault, sha256
from toolkit.outputs import archive


FONT = "vendor/demo/Test[wdth,wght].ttf"
LICENSE = "vendor/demo/OFL.txt"


def files():
    return {
        "README.md": b"Read me", "FEATURES.md": b"Features", "features.json": b"[]",
        "specimen.html": b"<html></html>", "profile.json": b"{}", "adapter.json": b'{"id":"demo","version":1}',
        "compiler/becktype.py": b"raise Exception('Must never run')", "compiler/pyproject.toml": b"project",
        "compiler/uv.lock": b"lock", "compiler/" + FONT: b"donor", "compiler/" + LICENSE: b"license",
        "fonts/Demo.ttf": b"font bytes", "fonts/Demo.woff2": b"web bytes",
    }


def manifest(contents):
    index = {k: {"sha256": sha256(v), "bytes": len(v)} for k, v in contents.items()}
    return {"format": "beck-type.release", "version": 1, "family": "demo", "name": "Demo",
            "font_version": "0.100", "files": index,
            "adapter": {"id": "demo", "version": 1, "sha256": index["adapter.json"]["sha256"]},
            "compiler": {"name": "Tool", "version": "1", "dependencies": {},
                         "sha256": integrity.compiler_digest(index)},
            "sources": [{"name": "Demo 1", "url": "https://example.org", "path": FONT, "license": LICENSE,
                         "sha256": sha256(b"donor"), "license_sha256": sha256(b"license")}]}


def bundle(contents, record=None):
    data = json.dumps(manifest(contents) if record is None else record).encode()
    return archive({**contents, "manifest.json": data}, stored=True)


class IntegrityTests(unittest.TestCase):
    def reject(self, data, code, path=None, expected=None):
        with self.assertRaises(Fault) as fault:
            integrity.verify(data, expected)
        self.assertEqual(fault.exception.detail["code"], "RELEASE_" + code)
        if path is not None:
            self.assertEqual(fault.exception.detail["path"], path)

    def test_round_trip_and_external_digest(self):
        parts = files()
        data = bundle(parts)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "release.zip"
            path.write_bytes(data)
            record, payload = integrity.read(path, sha256(data))
            self.assertEqual(record, manifest(parts))
            self.assertEqual(json.loads(payload.pop("manifest.json")), record)
            self.assertEqual(payload, parts)
            self.assertEqual(list(path.parent.iterdir()), [path])
            with patch.object(integrity, "MAX_SIZE", len(data) - 1):
                with self.assertRaisesRegex(Fault, "RELEASE_LIMIT"):
                    integrity.read(path)
        self.reject(bundle({**parts, "fonts/Demo.ttf": b"changed"}), "DIGEST", "archive", sha256(data))

    def test_members_and_hashes(self):
        parts = files()
        record = manifest(parts)
        for name in ("fonts/Demo.ttf", "compiler/uv.lock", "compiler/" + LICENSE, "profile.json"):
            self.reject(bundle({**parts, name: b"changed"}, record), "DIGEST", name)
        self.reject(bundle({**parts, "unlisted": b"?"}, record), "FILES", "unlisted")
        for missing in ("README.md", "fonts/Demo.woff2", "compiler/" + LICENSE):
            self.reject(bundle({k: v for k, v in parts.items() if k != missing}), "FILES")
        record["files"]["adapter.json"]["bytes"] = True
        self.reject(bundle(parts, record), "DIGEST", "adapter.json")

    def test_manifest_cross_references(self):
        parts = files()
        for field, path in (("compiler", "compiler/"), ("adapter", "adapter.json")):
            record = manifest(parts)
            record[field]["sha256"] = "0" * 64
            self.reject(bundle(parts, record), "DIGEST", path)
        record = manifest(parts)
        record["sources"][0]["license_sha256"] = sha256(b"other")
        self.reject(bundle(parts, record), "DIGEST", "compiler/" + LICENSE)
        for field, invalid in (("version", True), ("sources", [None]), ("family", "../demo"),
                               ("adapter", {"id": "other", "version": 1})):
            self.reject(bundle(parts, {**manifest(parts), field: invalid}), "MANIFEST")

    def test_malformed_json(self):
        for data in (b"[]", b"{", b'{"id":1,"id":2}', b'{"n":NaN}', b'{"n":1e999}', b'{"id":"\xff"}'):
            self.reject(bundle({**files(), "profile.json": data}), "JSON", "profile.json")
        self.reject(archive({**files(), "manifest.json": b'{"id":1,"id":2}'}, stored=True),
                    "JSON", "manifest.json")

    def test_nonportable_paths(self):
        for name in ("../escape", "bad/../file", "/root", "C:/test", "one//two", "bad\\path", "con.txt",
                     "readme.md", "bad/.", "a.", "file:stream", "README.md/foo", "compiler"):
            self.reject(bundle({**files(), name: b"unexpected"}), "PATH")

    def test_duplicate_link_and_archive_integrity(self):
        data = bundle(files())
        for altered in (data.replace(b"font bytes", b"Font bytes"), data[:-3], b"prefix" + data,
                        data + b"trailing", archive(files())):
            self.reject(altered, "ARCHIVE")
        for path, error in (("README.md", "PATH"), ("link", "ARCHIVE")):
            stream = BytesIO(data)
            with ZipFile(stream, "a") as z, warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                info = ZipInfo(path)
                info.external_attr = 0o120777 << 16
                z.writestr(info, b"../../outside")
            self.reject(stream.getvalue(), error)

    def test_limits(self):
        data = bundle(files())
        with patch.object(integrity, "MAX_FILES", 5):
            self.reject(data, "LIMIT")
        with patch.object(integrity, "MAX_JSON", 5):
            self.reject(data, "LIMIT")
