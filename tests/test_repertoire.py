"""A Cyrillic code block, one language's alphabet and shaping are distinct checks."""
from io import BytesIO
import json
from pathlib import Path
import unittest

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

from toolkit.beck_cli.repertoire import PROFILES, coverage


VENDOR = Path(__file__).resolve().parents[1] / "vendor"
PLEX = VENDOR / "plexmono" / "IBMPlexMono-Regular.ttf"


def cff_probe(cff2):
    """A cubic outline and a blank glyph, both with positive advance."""
    builder = FontBuilder(1000, isTTF=False)
    names = [".notdef", "ink", "blank"]
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap({ord("Ё"): "ink", ord("ё"): "blank"})
    strings = {}
    for name in names:
        pen = T2CharStringPen(None if cff2 else 500, None, CFF2=cff2)
        if name == "ink":
            pen.moveTo((0, 0))
            pen.curveTo((0, 300), (300, 300), (300, 0))
            pen.closePath()
        strings[name] = pen.getCharString()
    builder.setupNameTable({"familyName": "Probe", "styleName": "Regular"})
    if cff2:
        builder.setupFvar([("wght", 100, 400, 900, "Weight")], [])
        builder.setupCFF2(strings)
    else:
        builder.setupCFF("Probe", {}, strings, {})
    builder.setupHorizontalMetrics({name: (500, 0) for name in names})
    builder.setupHorizontalHeader()
    builder.setupOS2()
    builder.setupPost()
    stream = BytesIO()
    builder.save(stream)
    return TTFont(stream)


class RepertoireTests(unittest.TestCase):
    def test_alphabets_have_both_cases_and_language_specific_letters(self):
        russian = {chr(code) for code in range(0x410, 0x430)} | {"Ё"}
        expected = {
            "ru": russian,
            "uk": russian - set("ЁЪЫЭ") | set("ҐЄІЇ"),
            "be": russian - set("ИЩЪ") | set("ІЎ"),
            "bg": russian - set("ЁЫЭ"),
            "sr-Cyrl": russian - set("ЁЙЩЪЫЬЭЮЯ") | set("ЂЈЉЊЋЏ"),
        }
        for language, upper in expected.items():
            with self.subTest(language=language):
                alphabet = PROFILES[language]["alphabet"]
                self.assertCountEqual(alphabet, upper | {c.lower() for c in upper})
        with TTFont(PLEX) as font, self.assertRaisesRegex(ValueError, "Unknown repertoire"):
            coverage(font, "sr-Latn")

    def test_real_static_variable_and_decoded_web_fonts(self):
        for source in (PLEX, VENDOR / "inter" / "roman.ttf"):
            with TTFont(source, recalcTimestamp=False) as font:
                self.assertTrue(font["glyf"][font.getBestCmap()[ord("Ё")]].isComposite())
                reports = {key: coverage(font, key) for key in PROFILES}
                self.assertEqual(json.loads(json.dumps(reports)), reports)
                for key, result in reports.items():
                    self.assertTrue(result["complete"], result)
                    self.assertEqual(result["covered"], len(PROFILES[key]["alphabet"]))
                    self.assertEqual(result["missing"], [])
                if source == PLEX:
                    encoded = BytesIO()
                    font.flavor = "woff2"
                    font.save(encoded)
                    with TTFont(encoded) as web:
                        self.assertEqual(coverage(web, "uk"), reports["uk"])

    def test_unmapped_notdef_blank_and_unchanged_control(self):
        with TTFont(PLEX) as font:
            cmap = font.getBestCmap()
            del cmap[ord("Ґ")]
            cmap[ord("ґ")] = ".notdef"
            cmap[ord("Ї")] = cmap[ord(" ")]
            result = coverage(font, "uk")
            self.assertFalse(result["complete"])
            self.assertEqual((result["required"], result["covered"]), (66, 63))
            self.assertEqual(result["missing"][0], {
                "character": "Ґ", "codepoint": "U+0490",
                "name": "CYRILLIC CAPITAL LETTER GHE WITH UPTURN", "reason": "unmapped",
            })
            self.assertEqual([(m["character"], m["reason"]) for m in result["missing"]],
                             [("Ґ", "unmapped"), ("Ї", "blank"), ("ґ", "notdef")])
            self.assertTrue(coverage(font, "ru")["complete"])

    def test_review_flags_are_separate_from_required_letters(self):
        with TTFont(PLEX) as font:
            for char in "Иʼ\u0306ѝ":
                del font.getBestCmap()[ord(char)]
            result = coverage(font, "be")
            self.assertTrue(result["complete"])
            self.assertEqual(result["review"]["decompositions"]["Ў"], "У\u0306")
            self.assertEqual({m["codepoint"] for m in result["review"]["optional_missing"]},
                             {"U+0418", "U+0306"})
            for key, char in [("uk", "ʼ"), ("bg", "ѝ")]:
                review = coverage(font, key)["review"]
                self.assertIn(char, [m["character"] for m in review["optional_missing"]])
            for key in ("bg", "sr-Cyrl"):
                self.assertIn("locl", coverage(font, key)["review"]["guidance"])

    def test_no_cyrillic_or_no_unicode_map(self):
        with TTFont(VENDOR / "inconsolata" / "Inconsolata[wdth,wght].ttf") as font:
            result = coverage(font, "ru")
            self.assertEqual(result["covered"], 0)
            self.assertEqual(len(result["missing"]), 66)
            del font["cmap"]
            self.assertEqual(coverage(font, "ru")["missing"], result["missing"])

    def test_cff_and_cff2_blank_outlines(self):
        for cff2 in (False, True):
            with self.subTest(cff2=cff2), cff_probe(cff2) as font:
                result = coverage(font, "ru")
                self.assertEqual(result["covered"], 1)
                gaps = {m["character"]: m["reason"] for m in result["missing"]}
                self.assertNotIn("Ё", gaps)
                self.assertEqual(gaps["ё"], "blank")
