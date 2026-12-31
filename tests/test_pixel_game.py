"""Synthetic controls for the independent game-font probe, without upstream files."""

from unittest import TestCase

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from qa.pixel_game import GAME_TEXT, compare, gaps


def fixture():
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder([".notdef", "space", "block", "empty"])
    builder.setupCharacterMap({ord(c): "space" if c == " " else "block" for c in GAME_TEXT})
    pen = TTGlyphPen(None)
    pen.moveTo((0, 0))
    pen.lineTo((0, 500))
    pen.lineTo((400, 500))
    pen.lineTo((400, 0))
    pen.closePath()
    empty = TTGlyphPen(None).glyph()
    builder.setupGlyf({".notdef": empty, "space": empty, "block": pen.glyph(), "empty": empty})
    builder.setupHorizontalMetrics({name: (500, 0) for name in builder.font.getGlyphOrder()})
    return builder.font


class PixelGameTests(TestCase):
    def test_two_missing_capitals_and_space(self):
        source = fixture()
        for char in "ОП":
            del source.getBestCmap()[ord(char)]
        self.assertEqual(list(gaps(source)), ["О", "П"])
        repaired = fixture()
        self.assertEqual(list(gaps(repaired)), [])
        compare(source, repaired)
        repaired["hmtx"]["space"] = (0, 0)
        self.assertEqual(list(gaps(repaired)), [" "])

    def test_mapped_but_unusable(self):
        font = fixture()
        font.getBestCmap()[ord("Ё")] = "empty"
        font.getBestCmap()[ord("О")] = ".notdef"
        self.assertEqual(list(gaps(font)), ["Ё", "О"])

    def test_repair_cannot_lose_existing_mapping_metrics_or_drawing(self):
        source = fixture()
        changed = fixture()
        del changed.getBestCmap()[ord("ё")]
        with self.assertRaisesRegex(ValueError, "Lost mapping U\\+0451"):
            compare(source, changed)
        changed = fixture()
        changed["hmtx"]["block"] = (501, 0)
        with self.assertRaisesRegex(ValueError, "horizontal metrics"):
            compare(source, changed)
        changed = fixture()
        changed["glyf"]["block"].coordinates[0] = (10, 0)
        with self.assertRaisesRegex(ValueError, "drawing"):
            compare(source, changed)
