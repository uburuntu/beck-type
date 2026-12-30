"""Required Cyrillic letters should survive canonical normalization."""
from io import BytesIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont

from toolkit.beck_cli.normalization import normalization
from toolkit.beck_cli.repertoire import coverage


VENDOR = Path(__file__).resolve().parents[1] / "vendor"
SOURCE = VENDOR / "plexmono/IBMPlexMono-Regular.ttf"
VARIABLE = VENDOR / "ss3/roman.ttf"


class NormalizationTests(unittest.TestCase):
    def setUp(self):
        self.font = self.enterContext(TTFont(SOURCE, recalcTimestamp=False))

    def remove(self, characters):
        for table in self.font["cmap"].tables:
            if table.isUnicode():
                for char in characters:
                    table.cmap.pop(ord(char), None)

    def test_required_letters_only_in_requested_order(self):
        self.remove("Ѝѝ\u0300")
        languages = ["be", "ru", "uk", "bg", "sr-Cyrl"]
        reports = normalization(self.font, languages)
        self.assertTrue(all(r["ok"] for r in reports))
        self.assertEqual([r["language"] for r in reports], languages)
        self.assertEqual([r["checked"] for r in reports], [6, 4, 4, 2, 0])
        self.assertEqual(json.loads(json.dumps(reports)), reports)
        self.assertEqual(normalization(self.font, []), [])
        with self.assertRaises(ValueError):
            normalization(self.font, ["unknown"])

    def test_shaper_recomposes_despite_missing_marks_in_desktop_and_web(self):
        self.remove("\u0308\u0306")
        gaps = coverage(self.font, "uk")["review"]["optional_missing"]
        self.assertTrue({"U+0308", "U+0306"} <= {item["codepoint"] for item in gaps})
        report, = normalization(self.font, ["uk"])
        self.assertTrue(report["ok"])
        self.assertEqual(report["locations"], [{}])
        self.assertEqual({item["character"]: item["missing"] for item in report["composed_without_direct_marks"]},
                         {"Ї": ["U+0308"], "ї": ["U+0308"], "Й": ["U+0306"], "й": ["U+0306"]})
        stream = BytesIO()
        self.font.flavor = "woff2"
        self.font.save(stream)
        with TTFont(BytesIO(stream.getvalue())) as web:
            self.assertEqual(normalization(web, ["uk"]), [report])
            self.assertEqual(web.flavor, "woff2")

    def test_missing_letter_and_mark_fail_with_precise_evidence(self):
        self.remove("ї\u0308")
        uk, ru = normalization(self.font, ["uk", "ru"])
        self.assertFalse(uk["ok"])
        self.assertTrue(ru["ok"])
        issue, = uk["issues"]
        self.assertEqual(issue["code"], "NORMALIZATION_GLYPH_MISSING")
        self.assertEqual((issue["character"], issue["codepoint"], issue["decomposition"]), ("ї", "U+0457", "ї"))
        self.assertEqual(issue["nfc"][0]["gid"], 0)
        self.assertEqual(issue["nfd"][-1]["gid"], 0)
        self.assertEqual(uk["composed_without_direct_marks"], [{"character": "Ї", "missing": ["U+0308"]}])

    def test_matching_notdef_glyphs_still_fail(self):
        name = self.font.getBestCmap()[ord("Ї")]
        addOpenTypeFeaturesFromString(self.font, f"feature ccmp {{ sub {name} by .notdef; }} ccmp;")
        report, = normalization(self.font, ["uk"])
        issue, = report["issues"]
        self.assertEqual(issue["nfc"], issue["nfd"])
        self.assertEqual(issue["code"], "NORMALIZATION_GLYPH_MISSING")

    def test_real_variations_and_named_instances(self):
        with TTFont(VARIABLE) as font:
            report, = normalization(font, ["uk"])
        self.assertTrue(report["ok"])
        self.assertEqual(report["checked"], 32)
        self.assertEqual({x.get("wght", 200) for x in report["locations"]}, set(range(200, 901, 100)))

    def test_each_position_component_and_glyph_selection_affect_the_result(self):
        nominal = {"gid": 23, "advance": [600, 0], "offset": [0, 0]}
        for change in ({"gid": 24}, {"advance": [599, 0]}, {"advance": [600, 1]},
                       {"offset": [1, 0]}, {"offset": [0, -1]}):
            with self.subTest(change=change), patch("toolkit.beck_cli.normalization._run",
                    side_effect=[[nominal], [{**nominal, **change}], [nominal], [nominal]]):
                report, = normalization(self.font, ["bg"])
                self.assertFalse(report["ok"])
                issue, = report["issues"]
                self.assertEqual(issue["code"], "NORMALIZATION_MISMATCH")
                self.assertEqual(issue["at"], {})
