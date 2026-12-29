"""Offline run comparisons using the pinned mono source and small controlled edits."""
import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib.scaleUpem import scale_upem

from families.wayline.arrows import add_arrows
from toolkit.diff import diff_fonts
from toolkit.fonts import Fault, ROOT, as_bytes, read_font
from toolkit.outputs import Outputs


SOURCE = ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf"


class DiffTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.folder = Path(root.name)
        self.edited = self.folder / "edited.ttf"
        self.out = Outputs(self.folder / "reports")
        self.font = read_font(SOURCE.read_bytes())
        self.addCleanup(self.font.close)

    def compare(self, text, *, feature=None, same=False):
        self.edited.write_bytes(as_bytes(self.font))
        before = self.edited if same else SOURCE
        result = diff_fonts(before, self.edited, self.out, text=text, feature=feature)
        report = json.loads(self.out.files[Path("diff.json")])
        self.assertEqual(report["summary"], result["summary"])
        return report

    def test_arrow_feature_staged_reproducibly(self):
        add_arrows(self.font)
        text = "--> ----> <-->\na-b -> -->!"
        report = self.compare(text, feature="ss06", same=True)
        summary = report["summary"]
        self.assertTrue(report["after"]["feature_present"])
        for key in ("changed_clusters", "glyph_changes", "outline_changes"):
            self.assertEqual(summary[key], 12, key)
        self.assertEqual(summary["position_changes"], 0)
        self.assertEqual(summary["width_changes"], 0)
        self.assertFalse(any(g["changes"] for g in report["lines"][1]["clusters"]))
        first = report["lines"][0]["clusters"][0]
        self.assertEqual(first["before"][0]["glyph"], "hyphen")
        self.assertEqual(first["after"][0]["glyph"], "wayline.start")
        self.assertEqual(first["after"][0]["advance"], [600, 0])
        self.assertFalse(self.out.folder.exists())
        retry = Outputs(self.out.folder)
        result = diff_fonts(self.edited, self.edited, retry, text=text, feature="ss06")
        self.assertEqual(self.out.files, retry.files)
        self.assertEqual(len(result["files"]), 2)
        self.assertEqual(retry.files[Path("diff.html")].count(base64.b64encode(self.edited.read_bytes())), 1)

    def test_composite_outline_and_metrics_without_renaming(self):
        # Moving the base e should also affect the composite é.
        points = self.font["glyf"]["e"].coordinates
        x, y = points[0]
        points[0] = x + 10, y
        self.font["hmtx"]["A"] = 650, self.font["hmtx"]["A"][1]
        self.font["hhea"].ascent += 10
        report = self.compare("eé\nAV")
        summary = report["summary"]
        self.assertEqual(summary["metrics_changed"], ["ascent"])
        self.assertEqual(summary["glyph_changes"], 0)
        self.assertEqual(summary["outline_changes"], 2)
        self.assertEqual(summary["advance_changes"], 1)
        self.assertEqual(summary["width_changes"], 1)
        self.assertEqual(report["lines"][1]["clusters"][0]["changes"], ["advance"])
        self.assertEqual(report["lines"][1]["clusters"][1]["changes"], [])

    def test_realign_ligature_then_check_offset(self):
        addOpenTypeFeaturesFromString(self.font, """
            feature ss20 { sub f i by fi; pos A <35 -45 0 0>; } ss20;
        """)
        line = self.compare("fi A", feature="ss20")["lines"][0]
        ligature, space, letter = line["clusters"]
        self.assertEqual((ligature["start"], ligature["end"]), (0, 2))
        self.assertIn("cluster", ligature["changes"])
        self.assertEqual(space["changes"], [])
        self.assertEqual(letter["changes"], ["offset"])
        self.assertEqual(letter["after"][0]["offset"], [35, -45])

    def test_units_per_em_and_missing_feature(self):
        scale_upem(self.font, 2000)
        report = self.compare("eé A fi", feature="ss99")
        self.assertFalse(report["after"]["feature_present"])
        self.assertEqual(report["summary"]["changed_clusters"], 0)
        self.assertEqual(report["summary"]["metrics_changed"], [])
        self.assertEqual(report["summary"]["width_changes"], 0)

    def test_untrusted_strings_and_blank_lines(self):
        sample = "</pre><script>alert(1)</script>"
        for name_id in (1, 4, 16):
            self.font["name"].setName("<img src=x>", name_id, 3, 1, 0x409)
        report = self.compare(sample + "\r\n\n\t🐈")
        self.assertEqual([line["text"] for line in report["lines"]], [sample, "", "    🐈"])
        self.assertEqual(report["summary"]["missing_after"], 1)
        html = self.out.files[Path("diff.html")].decode()
        self.assertNotIn(sample, html)
        self.assertNotIn("<img src=x>", html)
        self.assertIn("&lt;img src=x&gt;", html)
        self.assertIn("&lt;/pre&gt;&lt;script&gt;", html)
        self.assertEqual(html.count("data:font/ttf;base64,"), 2)

    def test_invalid_tag_and_font_leave_no_artifacts(self):
        with self.assertRaisesRegex(Fault, "DIFF_FEATURE"):
            diff_fonts(SOURCE, SOURCE, self.out, feature='a";b')
        self.edited.write_bytes(b"Invalid font")
        with self.assertRaisesRegex(Fault, "DIFF_FONT"):
            diff_fonts(SOURCE, self.edited, self.out)
        self.assertEqual(self.out.files, {})
