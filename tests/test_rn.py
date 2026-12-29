"""Exercise the contextual r on serialized glyphs and positioning tables."""
import unittest

from families import pairwise as pilot
from families.pairwise.rn import ALT


class ContextualRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {}
        for base in ("inter", "ss3"):
            data, reference, _ = pilot.prepare(base)
            cls.sources[base] = (pilot.read_font(data), reference)

    def test_shorter_tip_same_advance(self):
        for base, retreat in (("inter", 85), ("ss3", 40)):
            font, _ = self.sources[base]
            self.assertEqual(font.getGlyphOrder()[-1], ALT)
            self.assertEqual(font["hmtx"][ALT], font["hmtx"]["r"])
            self.assertEqual(font["glyf"]["r"].xMax - font["glyf"][ALT].xMax, retreat)
            self.assertEqual(font.getBestCmap()[ord("r")], "r")

    def test_only_r_before_n_changes(self):
        for base, (font, shaped) in self.sources.items():
            alternate = font.getGlyphID(ALT)
            for text in ("modern", "rn", "tern", "rnrrnrn", "modem", "r n", "r-n", "rN",
                         "Rn", "rm", "rñ", "řn", "r\u0301n", "r\u0308n"):
                with self.subTest(base=base, text=text):
                    expected = pilot.shape(shaped, text, {"calt": False})
                    for i, (_, cluster, *position) in enumerate(expected):
                        if text.startswith("rn", cluster):
                            expected[i] = (alternate, cluster, *position)
                    self.assertEqual(pilot.shape(shaped, text), expected)

    def test_kerning_unchanged_in_both_directions(self):
        for base, (_, shaped) in self.sources.items():
            # Inter's rn includes +32 units beyond the raw 771-unit advance.
            advance = 803 if base == "inter" else 347
            self.assertEqual(pilot.shape(shaped, "rn")[0][2], advance)
            for prefix in ("_", "T", "V", "W", "y", "e", "r", "a", " ", "("):
                with self.subTest(base=base, prefix=prefix):
                    normal = pilot.shape(shaped, prefix + "rn", {"calt": False})
                    actual = pilot.shape(shaped, prefix + "rn")
                    self.assertEqual([g[1:] for g in normal], [g[1:] for g in actual])
