"""Offline Cyrillic proofs show measured paths and expose missing components."""
import hashlib
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from fontTools.ttLib import TTFont

from toolkit.beck_cli.project import Problem
from toolkit.beck_cli.proof import render
from toolkit.beck_cli.repertoire import PROFILES


VENDOR = Path(__file__).resolve().parents[1] / "vendor"
SOURCE = VENDOR / "plexmono/IBMPlexMono-Regular.ttf"
VARIABLE = VENDOR / "ss3/roman.ttf"


class ProjectProofTests(unittest.TestCase):
    def without(self, letters):
        folder = self.enterContext(TemporaryDirectory())
        path = Path(folder) / "private-build.woff2"
        with TTFont(SOURCE, recalcTimestamp=False) as font:
            for table in font["cmap"].tables:
                if table.isUnicode():
                    for letter in letters:
                        table.cmap.pop(ord(letter), None)
            for record in font["name"].names:
                if record.nameID in (1, 4, 16):
                    record.string = "</strong><script>alert(1)</script>"
            font.flavor = "woff2"
            font.save(path)
        return path

    def test_added_letter_and_missing_combining_mark_have_no_fallback(self):
        before = self.without("Ґ\u0308")
        page = render(before, SOURCE, ["uk", "be"])
        self.assertIn("Ukrainian", page)
        self.assertIn("Belarusian", page)
        self.assertIn("65 / 66 letters", page)
        self.assertIn("Changed letters at default settings · 1", page)
        self.assertIn("Missing U+0490", page)
        self.assertIn("Missing U+0308", page)
        self.assertIn('aria-label="Ґ"', page)
        self.assertEqual(page.count('aria-label="ЇЇ"'), 2)
        self.assertIn("Composed without direct U+0308", page)
        self.assertIn('lang="uk"', page)
        self.assertIn('<path transform="translate(', page)
        self.assertIn("Control", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("default-src 'none'", page)
        self.assertIn(hashlib.sha256(before.read_bytes()).hexdigest(), page)
        for value in (before.name, "<script", " src=", " href=", "url(", "data:font"):
            self.assertNotIn(value, page)

    def test_language_specific_paths_and_variable_weights(self):
        page = render(VARIABLE, VARIABLE, ["bg"])
        self.assertIn("No mapped letter or advance changes", page)
        self.assertIn("Weight 900", page)
        self.assertIn("locl on", page)
        self.assertIn("locl off", page)
        on_a, on_b, off_a, off_b = re.findall('aria-label="бгдпт"(.*?)</svg>', page)[-4:]
        self.assertEqual(on_a, on_b)
        self.assertEqual(off_a, off_b)
        self.assertNotEqual(on_a, off_a)

    def test_unusable_inputs_fail_instead_of_returning_a_specimen(self):
        absent = self.without(PROFILES["uk"]["alphabet"])
        for path, languages, code in (
            (SOURCE, [], "PROOF_LANGUAGE"), (SOURCE, ["<script>"], "PROOF_LANGUAGE"),
            (absent, ["uk"], "PROOF_EMPTY"), (absent.with_suffix(".ttf"), ["uk"], "FONT_MISSING"),
        ):
            with self.subTest(code=code), self.assertRaises(Problem) as error:
                render(path, path, languages)
            self.assertEqual(error.exception.error["code"], code)
