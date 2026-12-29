"""Exercise the actual dev worker and listener in an isolated checkout."""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from toolkit.dev import Preview, ROOT


class DevelopmentTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for path in ("becktype.py", "families/__init__.py"):
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, self.root / path)
        shutil.copytree(ROOT / "toolkit", self.root / "toolkit",
                        ignore=shutil.ignore_patterns("__pycache__"))
        self.family = self.root / "families/pulse"
        self.family.mkdir()
        (self.family / "family.json").write_text(json.dumps({
            "id": "pulse", "name": "Pulse", "route": "pulse", "example": "families/pulse/example.json"}))
        (self.family / "example.json").write_text("{}")
        (self.family / "__init__.py").write_text('''from pathlib import Path
from .feature import NAME
def matrix(page):
    with open("builds.txt", "a") as f:
        f.write("x")
    return page.render(Path(__file__).with_name("lab.html"), {"name": NAME})
''')
        self.feature = self.family / "feature.py"
        self.feature.write_text("NAME = 'one'")
        self.template = self.family / "lab.html"
        self.template.write_text("<p>Test</p><script>/*assets.js*/data=/*DATA*/null</script>")

    def test_feature_edits_templates_cache_and_recovery(self):
        preview = Preview("pulse", self.root)
        self.assertEqual(preview.refresh()["mode"], "build")
        self.assertIn(b'"one"', preview.html)
        self.assertIsNone(preview.refresh())
        warm = Preview("pulse", self.root)
        self.assertEqual(warm.refresh()["mode"], "cache")
        self.assertEqual(warm.html, preview.html)
        (self.root / "families/other.py").write_text("unused")
        self.assertIsNone(warm.refresh())

        self.template.write_text("/*assets.js*/ /*assets.js*/")
        failure = warm.refresh()
        self.assertTrue(failure["error"])
        self.assertIn("TEMPLATE_SLOT", failure["message"])
        self.assertEqual(warm.html, preview.html)
        self.assertIsNone(warm.refresh())
        self.template.write_text("<h1>New</h1> /*assets.js*/ data=/*DATA*/null")
        self.assertEqual(warm.refresh()["mode"], "render")
        self.assertIn(b"<h1>New", warm.html)
        self.assertEqual((self.root / "builds.txt").read_text(), "x")

        old = self.feature.stat()
        self.feature.write_text("NAME = 'two'")
        os.utime(self.feature, ns=(old.st_atime_ns, old.st_mtime_ns))
        self.assertEqual(warm.refresh()["mode"], "build")
        self.assertIn(b'"two"', warm.html)
        self.assertEqual((self.root / "builds.txt").read_text(), "xx")
        warm.folder.joinpath("proof.html").write_bytes(b"truncated")
        self.assertEqual(Preview("pulse", self.root).refresh()["mode"], "build")

    def test_cold_error_and_repair(self):
        self.feature.unlink()
        preview = Preview("pulse", self.root)
        self.assertTrue(preview.refresh()["error"])
        self.assertEqual(preview.html, b"")
        self.feature.write_text("NAME = 'fixed'")
        self.assertEqual(preview.refresh()["message"], "")
        self.assertIn(b'"fixed"', preview.html)

    def test_http_only_exposes_proof_and_status(self):
        cmd = [sys.executable, "becktype.py", "dev", "--family", "pulse", "--port", "0"]
        with subprocess.Popen(cmd, cwd=self.root, stdout=subprocess.PIPE, text=True) as process:
            try:
                url = json.loads(process.stdout.readline())["url"]
                self.assertTrue(url.startswith("http://127.0.0.1:"))
                self.assertEqual(json.loads(process.stdout.readline())["mode"], "build")
                conn = HTTPConnection(url.split("/")[2], timeout=5)
                self.addCleanup(conn.close)
                for path, status, marker in [
                    ("/", 200, b'"one"'), ("/__beck/status", 200, b'"revision"'),
                    ("/../vendor/", 404, b"404"), ("/families/pulse/feature.py", 404, b"404")
                ]:
                    conn.request("GET", path)
                    result = conn.getresponse()
                    self.assertEqual(result.status, status)
                    body = result.read()
                    self.assertIn(marker, body)
                    if path == "/":
                        self.assertEqual(result.getheader("Cache-Control"), "no-store")
                        self.assertIn(b"location.reload()", body)
                conn.request("GET", "/", headers={"Host": "example.org"})
                self.assertEqual(conn.getresponse().status, 403)
            finally:
                process.terminate()
