"""Shape exported Signal fonts with and without each independent stylistic set."""
from itertools import product
from pathlib import Path
import unittest

import uharfbuzz as hb

from families.signal.marks import CELL, FEATURES, LEVELS, SEGMENTS, glyphs_for, install, verify
from toolkit.fonts import as_bytes, read_font, shape


SOURCE = Path(__file__).resolve().parents[1] / "vendor" / "plexmono"
ALL = dict.fromkeys(FEATURES.values(), True)
EXAMPLES = {"ss07": "[####------]", "ss08": "[1235786421]", "ss09": "(+)"}


class SignalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = []
        for weight in ("Regular", "Bold"):
            data = (SOURCE / f"IBMPlexMono-{weight}.ttf").read_bytes()
            font = read_font(data)
            install(font)
            exported = as_bytes(font)
            cls.sources.append((exported, hb.Font(hb.Face(data)), hb.Font(hb.Face(exported))))

    def assert_token(self, font, result, text, tag):
        expected = [(font.getGlyphID(name), i, CELL, 0, 0, 0)
                    for i, name in enumerate(glyphs_for(text))]
        self.assertEqual(shape(result, text, {tag: True}), expected, text)

    def test_sets_are_independent_and_preserve_plex(self):
        self.assertEqual(FEATURES, {"bars": "ss07", "sparks": "ss08", "status": "ss09"})
        for data, original, result in self.sources:
            font = read_font(data)
            for tag, token in [*EXAMPLES.items(), ("ss09", "(-)"), ("ss09", "(!)")]:
                self.assert_token(font, result, token, tag)
                self.assertEqual(shape(result, token), shape(original, token))
                other = {key: key != tag for key in ALL}
                self.assertEqual(shape(result, token, other), shape(original, token))
            mixed = "a g ß 0 2 " + "".join(EXAMPLES.values())
            for tag in ["ss01", "ss02", "ss03", "ss04", "ss05", "zero", "sups", "frac"]:
                self.assertEqual(shape(result, mixed, {tag: True}), shape(original, mixed, {tag: True}))
            for tag in ["ss01", "ss02", "ss03", "ss04", "ss05", "zero"]:
                token = "[0123456789]"
                text = "a g ß 0 " + token
                combined = shape(result, text, {**ALL, tag: True})
                self.assertEqual(combined[:-12], shape(original, text, {tag: True})[:-12])
                self.assertEqual([font.getGlyphName(g[0]) for g in combined[-12:]], list(glyphs_for(token)))

    def test_all_1024_progress_patterns(self):
        for data, original, result in self.sources:
            font = read_font(data)
            for cells in product("#-", repeat=10):
                token = "[" + "".join(cells) + "]"
                if "-#" in token:
                    self.assertEqual(shape(result, token, ALL), shape(original, token), token)
                else:
                    self.assert_token(font, result, token, "ss07")

    def test_every_slope_and_final_dot(self):
        self.assertEqual(LEVELS, tuple(range(25, 674, 72)))
        for data, _, result in self.sources:
            font = read_font(data)
            for i, j in product(range(10), repeat=2):
                self.assert_token(font, result, f"[{i}{j}{i}{j}{i}{j}{i}{j}{i}{j}]", "ss08")

    def test_touching_marks_and_malformed_runs(self):
        tokens = [*EXAMPLES.values(), "(-)", "(!)"]
        controls = ["[###]", "[---------]", "[-----------]", "[-#########]", "[###### ---]",
                    "[123456789]", "[12345678901]", "[1234567.89]", "[123456789x]", "[1234567890",
                    "(!", "(?)", "(+ )", "(-1)", "(+-)", "[###---](url)", "ordinary prose 10:04"]
        for data, original, result in self.sources:
            font = read_font(data)
            for token in tokens:
                for bad in (token[0] + token, token + token[-1]):
                    self.assertEqual(shape(result, bad, ALL), shape(original, bad), bad)
            for control in controls:
                self.assertEqual(shape(result, control, ALL), shape(original, control), control)
            expected = [name for token in tokens for name in glyphs_for(token)]
            for prefix in ("", "sync", "сеть"):
                run = shape(result, prefix + "".join(tokens), ALL)
                self.assertEqual([font.getGlyphName(g[0]) for g in run[len(prefix):]], expected)

    def test_geometry_survives_woff2_and_detects_corruption(self):
        for data, _, _ in self.sources:
            font = read_font(data)
            self.assertEqual(verify(font), {"outlines": 119, "segments": 100, "badge_joins": 6})
            font.flavor = "woff2"
            decoded = read_font(as_bytes(font))
            self.assertEqual(verify(decoded), verify(font))
            points = decoded["glyf"][SEGMENTS[0][9]].coordinates
            x, y = points[0]
            points[0] = x, y + 1
            with self.assertRaisesRegex(ValueError, "SIGNAL_OUTLINE"):
                verify(decoded)
