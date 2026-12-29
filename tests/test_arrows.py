"""Shape real compiled fonts, including all retained Plex stylistic sets."""
import io
import unittest
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from families.wayline.arrows import (
    BLOCKERS, CELL, FEATURE, GLYPHS, MIDDLE, RULES, add_arrows, check_joins,
)


VENDOR = Path(__file__).resolve().parents[1] / "vendor" / "plexmono"


def shape(font, text, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return [(g.codepoint, g.cluster, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


class ArrowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = []
        for weight in ("Regular", "Bold"):
            raw = (VENDOR / f"IBMPlexMono-{weight}.ttf").read_bytes()
            font = TTFont(io.BytesIO(raw), recalcTimestamp=False)
            add_arrows(font)
            out = io.BytesIO()
            font.save(out)
            cls.sources.append((TTFont(out), hb.Font(hb.Face(raw)), hb.Font(hb.Face(out.getvalue()))))

    def test_only_exact_tokens_in_default_latin_and_cyrillic_runs(self):
        self.assertEqual(FEATURE, "ss06")
        self.assertEqual(set(RULES), {"-->", "---->", "<-->"})
        for font, original, result in self.sources:
            for token, expected in RULES.items():
                for prefix, suffix in [("", ""), ("a", "b"), ("Я", "Б"), ("(", ")"), ("[plan]", "[test]"), (" ", ".")]:
                    text = prefix + token + suffix
                    off = shape(original, text)
                    self.assertEqual(shape(result, text), off)
                    self.assertEqual(shape(result, text, ss06=False), off)
                    on = shape(result, text, ss06=True)
                    self.assertEqual([g[1:] for g in on], [(i, CELL, 0, 0) for i in range(len(text))])
                    ids = [g[0] for g in off]
                    ids[len(prefix):len(prefix) + len(token)] = [font.getGlyphID(n) for n in expected]
                    self.assertEqual([g[0] for g in on], ids, text)

    def test_invalid_or_partial_operator_runs_stay_literal(self):
        self.assertEqual(set(BLOCKERS), set("<>-=!"))
        controls = {"a-b", "- >", "->", "---", "--->", "----->", "<-", "<->", "<---",
                    "<--->", "<---->", "<!--", "<!-->", "=>", "[text](url)", "-->-->", "--><-->"}
        for token in RULES:
            for char in BLOCKERS:
                controls.update((char + token, token + char))
        controls.difference_update(RULES)  # "<" followed by "-->" is a valid complete token.
        for _, original, result in self.sources:
            for text in controls:
                self.assertEqual(shape(result, text, ss06=True), shape(original, text), text)

    def test_upstream_features_survive_and_compose(self):
        for font, original, result in self.sources:
            records = font["GSUB"].table.FeatureList.FeatureRecord
            params = next(r.Feature.FeatureParams for r in records if r.FeatureTag == FEATURE)
            self.assertEqual(font["name"].getDebugName(params.UINameID), "Wayline arrows")
            for tag, text in [("ss01", "a"), ("ss02", "g"), ("ss03", "0"), ("ss04", "0"),
                              ("ss05", "ß"), ("zero", "0"), ("sups", "2")]:
                active = {tag: True}
                before = shape(original, text, **active)
                self.assertNotEqual(before, shape(original, text), tag)
                self.assertEqual(shape(result, text, **active), before)
                pair = shape(result, text + "-->a", ss06=True, **active)
                self.assertEqual(pair[:1], before)
                self.assertEqual([font.getGlyphName(g[0]) for g in pair[1:4]], list(RULES["-->"]))

    def test_joins_survive_web_compression(self):
        for font, _, _ in self.sources:
            self.assertEqual(font.getGlyphOrder()[-4:], list(GLYPHS))
            self.assertTrue(set(GLYPHS).isdisjoint(font.getBestCmap().values()))
            self.assertEqual(check_joins(font), 9)
            web = TTFont(io.BytesIO(font.reader.file.getvalue()))
            web.flavor = "woff2"
            out = io.BytesIO()
            web.save(out)
            decoded = TTFont(out)
            self.assertEqual(check_joins(decoded), 9)
            # A one-unit displacement at the first edge must fail the gate.
            points = decoded["glyf"][MIDDLE].coordinates
            x, y = points[0]
            points[0] = x, y + 1
            with self.assertRaisesRegex(ValueError, "WAYLINE_JOIN.*join 1"):
                check_joins(decoded)
