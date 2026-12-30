"""Compare actual glyphs and public properties across desktop and web builds."""
from io import BytesIO
import json
from pathlib import Path
import unittest

from fontTools.ttLib import TTFont
from fontTools.ttLib.reorderGlyphs import reorderGlyphs

from toolkit.beck_cli.compare import compare


VENDOR = Path(__file__).resolve().parents[1] / "vendor"
STATIC = VENDOR / "plexmono/IBMPlexMono-Regular.ttf"
VARIABLE = VENDOR / "inconsolata/Inconsolata[wdth,wght].ttf"


class ProjectComparisonTests(unittest.TestCase):
    def pair(self, path=STATIC):
        return [self.enterContext(TTFont(path, recalcTimestamp=False)) for _ in range(2)]

    def test_web_and_renumbered_glyphs(self):
        before, after = self.pair()
        order = after.getGlyphOrder().copy()
        i, j = order.index("a"), order.index("b")
        order[i], order[j] = order[j], order[i]
        reorderGlyphs(after, order)
        after["post"].formatType = 3.0  # No stored glyph names.
        after["head"].modified += 10
        after.flavor = "woff2"
        stream = BytesIO()
        after.save(stream)
        with TTFont(BytesIO(stream.getvalue()), recalcTimestamp=False) as web:
            report = compare(before, web)
            self.assertNotEqual(before.getGlyphID("a"), web.getGlyphID(web.getBestCmap()[ord("a")]))
            self.assertEqual(web.flavor, "woff2")
        self.assertTrue(report["ok"], report)
        self.assertEqual(sum(report["counts"].values()), 0)
        self.assertEqual(report["before"], len(before.getBestCmap()))
        self.assertEqual(json.loads(json.dumps(report)), report)

    def test_additions_require_opt_in_and_removals_always_fail(self):
        before, after = self.pair()
        for table in after["cmap"].tables:
            if table.isUnicode():
                table.cmap[0xE001] = "a"
        blocked = compare(before, after)
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["examples"]["added"], [{"codepoint": "U+E001"}])
        allowed = compare(before, after, allow_additions=True)
        self.assertTrue(allowed["ok"])
        self.assertEqual(allowed["counts"]["added"], 1)
        removed = compare(after, before, allow_additions=True)
        self.assertFalse(removed["ok"])
        self.assertEqual(removed["examples"]["removed"], blocked["examples"]["added"])

    def test_one_unit_and_changed_public_properties(self):
        before, after = self.pair()
        glyph = after["glyf"]["A"]
        x, y = glyph.coordinates[0]
        glyph.coordinates[0] = x, y + 1
        after["hmtx"]["zero"] = 601, after["hmtx"]["zero"][1]
        after["name"].setName("Test", 1, 3, 1, 1033)
        after["hhea"].ascent += 1
        del after["GSUB"]
        report = compare(before, after, allow_additions=True)
        self.assertEqual(report["code"], "FONT_CHANGED")
        self.assertGreater(report["counts"]["outlines"], 5)  # Includes composites.
        self.assertTrue(all(len(items) <= 5 for items in report["examples"].values()))
        self.assertEqual(report["examples"]["outlines"][0], {"codepoint": "U+0041", "at": {}})
        self.assertEqual(report["examples"]["advances"], [
            {"codepoint": "U+0030", "at": {}, "before": 600, "after": 601},
        ])
        self.assertEqual(report["examples"]["names"][0]["after"], "Test")
        self.assertEqual(report["examples"]["metrics"][0]["field"], "hhea.ascent")
        self.assertGreater(report["counts"]["features"], 0)

    def test_variable_master_change_at_one_endpoint_and_axis_range(self):
        before, after = self.pair(VARIABLE)
        master = next(v for v in after["gvar"].variations["A"] if v.axes == {"wght": (0, 1, 1)})
        x, y = master.coordinates[0]
        master.coordinates[0] = x, y - 1
        width = next(a for a in after["fvar"].axes if a.axisTag == "wdth")
        width.maxValue -= 1
        report = compare(before, after)
        self.assertFalse(report["ok"])
        self.assertEqual(report["examples"]["axes"][0]["field"], "wdth")
        self.assertEqual(report["locations"], [{}, {"wght": 200}, {"wght": 900}])
        self.assertEqual(report["examples"]["outlines"][0], {"codepoint": "U+0041", "at": {"wght": 900}})

    def test_named_instances_are_compared_and_sampled(self):
        before, after = self.pair(VARIABLE)
        for font in (before, after):
            font["fvar"].instances = font["fvar"].instances[:2]
        after["fvar"].instances.reverse()
        after["fvar"].instances[0].coordinates["wght"] = 350
        report = compare(before, after)
        self.assertFalse(report["ok"])
        self.assertEqual(report["counts"]["instances"], 1)
        self.assertEqual(report["examples"]["instances"][0]["field"], "UltraCondensed Light")
        self.assertIn({"wght": 300, "wdth": 50}, report["locations"])
        self.assertIn({"wght": 350, "wdth": 50}, report["locations"])
