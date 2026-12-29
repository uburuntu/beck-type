"""A variable source must become a deterministic static instance before drawing."""
import unittest
from unittest.mock import patch

from families import wayline
from toolkit.fonts import Fault, read_font
from toolkit.static import StaticFamily


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.family = StaticFamily(wayline.__file__, source="inconsolata", feature={},
                                   description="", install=None, verify=None)

    def test_freeze_style_axes(self):
        for style, weight in [("Regular", 400), ("Bold", 700)]:
            blob = self.family.source_bytes(style)
            self.assertEqual(blob, self.family.source_bytes(style))
            with read_font(blob) as font:
                self.assertNotIn("fvar", font)
                self.assertEqual(font["OS/2"].usWeightClass, weight)
                self.assertEqual(font["hmtx"]["zero"][0], 500)

    def test_reject_invalid_axis_locations(self):
        spec = self.family.styles["Regular"]
        for coords in (None, {"wght": 400}, {"wght": 400, "wdth": 3000},
                       {"wght": True, "wdth": 100}, {"wght": 400, "wdth": 100, "opsz": 1}):
            with self.subTest(coords=coords), patch.dict(spec, axes=coords):
                with self.assertRaisesRegex(Fault, "SOURCE_AXES"):
                    self.family.source_bytes("Regular")
