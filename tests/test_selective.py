"""Exercise every subset of Signal as installed on the two Plex sources."""
from itertools import combinations
import unittest

import uharfbuzz as hb

from families.signal import marks, project
from toolkit.fonts import as_bytes, read_font, shape, woff2


EXAMPLES = {"bars": "[###-------]", "sparks": "[0456217890]", "status": "(!)"}
DRAWINGS = {
    "bars": {marks.OPEN, marks.CLOSE, *marks.FILLS.values()},
    "sparks": {marks.OPEN, marks.CLOSE, *marks.DOTS, *(name for row in marks.SEGMENTS for name in row)},
    "status": {marks.LEFT, marks.RIGHT, *marks.BADGES.values()},
}
ALL = dict.fromkeys(marks.FEATURES.values(), True)


def tags(font):
    return {record.FeatureTag for record in font["GSUB"].table.FeatureList.FeatureRecord}


class SelectiveSignalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.regular = project.source_bytes("Regular")

    def test_each_subset_changes_only_its_tokens(self):
        for raw in (self.regular, project.source_bytes("Bold")):
            original = hb.Font(hb.Face(raw))
            for size in range(1, 4):
                for keys in combinations(EXAMPLES, size):
                    font = read_font(raw)
                    with self.subTest(weight=font["OS/2"].usWeightClass, keys=keys):
                        before = tags(font)
                        count = len(font.getGlyphOrder())
                        marks.install(font, keys=keys)
                        data = as_bytes(font)
                        exported = read_font(data)
                        result = hb.Font(hb.Face(data))
                        self.assertEqual(tags(exported), before | {marks.FEATURES[k] for k in keys})
                        drawings = set().union(*(DRAWINGS[k] for k in keys))
                        self.assertCountEqual(exported.getGlyphOrder()[count:], drawings)
                        self.assertEqual(marks.verify(exported, keys=reversed(keys)), {
                            "outlines": len(drawings), "segments": 100 if "sparks" in keys else 0,
                            "badge_joins": 6 if "status" in keys else 0,
                        })
                        text = "".join(EXAMPLES.values()) + " [###---] [123] (x)"
                        unchanged = shape(original, text)
                        self.assertEqual(shape(result, text), unchanged)
                        expected = unchanged.copy()
                        for key in keys:
                            token = EXAMPLES[key]
                            for i, name in enumerate(marks.glyphs_for(token), text.index(token)):
                                expected[i] = (exported.getGlyphID(name), *unchanged[i][1:])
                        self.assertEqual(shape(result, text, ALL), expected)

    def test_order_and_default_are_deterministic(self):
        def build(**kwargs):
            font = read_font(self.regular)
            marks.install(font, **kwargs)
            return as_bytes(font)

        self.assertEqual(build(), build(keys=reversed(marks.FEATURES)))
        selected = ("bars", "sparks")
        data = build(keys=selected)
        self.assertEqual(data, build(keys=reversed(selected)))
        woff2(data, lambda decoded: marks.verify(read_font(decoded), selected))

    def test_only_selected_inputs_and_tags_can_block_installation(self):
        font = read_font(self.regular)
        for table in font["cmap"].tables:
            if table.isUnicode():
                table.cmap.pop(ord("0"), None)
        with self.assertRaisesRegex(ValueError, "SIGNAL_SOURCE"):
            marks.install(font, ["sparks"])
        marks.install(font, ["status"])
        marks.install(font, ["bars"])
        self.assertEqual(marks.verify(font, ["bars", "status"])["outlines"], 9)
        before = as_bytes(font)
        with self.assertRaisesRegex(ValueError, "SIGNAL_CONFLICT.*ss07"):
            marks.install(font, ["bars"])
        self.assertEqual(as_bytes(font), before)

    def test_reject_invalid_selection_before_drawing(self):
        font = read_font(self.regular)
        before = as_bytes(font)
        for keys in (None, (), "bars", ("bars", "bars"), ("sparks", "misspelled"), (["status"],)):
            for operation in (marks.install, marks.verify):
                with self.subTest(keys=keys, operation=operation.__name__):
                    with self.assertRaisesRegex(ValueError, "SIGNAL_SELECTION"):
                        operation(font, keys=keys)
        self.assertEqual(as_bytes(font), before)
