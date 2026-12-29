"""A review may show an intentional difference. A baseline check should catch regressions."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from families.wayline.arrows import add_arrows
from toolkit.fonts import ROOT, read_font, as_bytes

SOURCE = ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf"


class GateTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.candidate = self.directory / "candidate.ttf"

    def gate(self, left, right, *options):
        result = subprocess.run([sys.executable, ROOT / "becktype.py", "diff", left, right, "--out",
                                 self.directory, "--text", "x --> y", "--fail-on-change", *options],
                                capture_output=True, text=True)
        data = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0 if data["ok"] else 1)
        self.assertTrue((self.directory / "diff.html").is_file())
        self.assertTrue((self.directory / "diff.json").is_file())
        return data

    def test_same_enabled_setting_and_feature_removal(self):
        font = read_font(SOURCE.read_bytes())
        add_arrows(font)
        self.candidate.write_bytes(as_bytes(font))
        flags = ("--feature", "ss06", "--both-on")
        result = self.gate(self.candidate, self.candidate, *flags)
        self.assertTrue(result["ok"])
        self.assertEqual(result["summary"]["changed_clusters"], 0)
        result = self.gate(self.candidate, SOURCE, *flags)
        self.assertEqual(result["error"]["code"], "DIFF_MISSING_FEATURE")
        result = self.gate(self.candidate, self.candidate, "--feature", "ss06")
        self.assertEqual(result["error"]["code"], "DIFF_CHANGED")
        self.assertEqual(result["error"]["summary"]["changed_clusters"], 3)

    def test_metric_only_failure(self):
        font = read_font(SOURCE.read_bytes())
        font["hhea"].ascent += 1
        self.candidate.write_bytes(as_bytes(font))
        result = self.gate(SOURCE, self.candidate)
        self.assertEqual(result["error"]["code"], "DIFF_CHANGED")
        self.assertEqual(result["error"]["summary"]["metrics_changed"], ["ascent"])
        self.assertEqual(result["error"]["summary"]["changed_clusters"], 0)
