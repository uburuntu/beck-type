"""Guard the expanded Wayline grammar independently of the Pairwise v2 feature."""
from importlib import import_module
from itertools import product
import unittest

from families import wayline
from families.wayline import arrows, extended
from qa.probes import wire
from toolkit.fonts import as_bytes, read_font

narrow = import_module("families.wayline-narrow")


class ConnectionTests(unittest.TestCase):
    def test_bounded_runs(self):
        with read_font(wayline.project.source_bytes("Regular")) as font:
            extended.install(font)
            data = as_bytes(font)
        # Exhaust all 55,986 possible operator runs through six characters.
        # Space-separated batches keep this inexpensive without splitting runs.
        words = ["".join(word) for n in range(1, 7) for word in product("<>-=!.", repeat=n)]
        batches = [" ".join(words[i:i + 128]) for i in range(0, len(words), 128)]
        wire.verify(data, "short runs", 600, batches)
        for char in ".=-":
            for size in (9, 10, 64):
                shaft = char * size
                result = wire.verify(data, "overlong", 600, ["<" + shaft, shaft + ">", "<" + shaft + ">"])
                self.assertEqual(result["controls"], 3)

    def test_glyphs_and_lookup(self):
        self.assertEqual(len(extended.RULES), 63)
        for token, outputs in arrows.RULES.items():
            self.assertEqual(extended.RULES[token], outputs)
        for project, fit in [(wayline.project, arrows.PLEX), (narrow.project, narrow.DESIGN)]:
            for style in ("Regular", "Bold"):
                source = project.source_bytes(style)
                with read_font(source) as original, read_font(source) as font:
                    arrows.add_arrows(original, fit)
                    extended.install(font, fit)
                    data = as_bytes(font)
                    with read_font(data) as result:
                        self.assertEqual(result.getGlyphOrder()[-11:], list(extended.GLYPHS))
                        self.assertEqual(result.getBestCmap(), original.getBestCmap())
                        for glyph in arrows.GLYPHS:
                            self.assertEqual(result.getGlyphID(glyph), original.getGlyphID(glyph))
                            self.assertEqual(result["glyf"][glyph].coordinates, original["glyf"][glyph].coordinates)
                            self.assertEqual(result["hmtx"][glyph], original["hmtx"][glyph])
                        # Protect the class-based lookup from accidental expansion into
                        # a separate subtable per context, costly on operator-heavy text.
                        gsub = result["GSUB"].table
                        active = next(r.Feature for r in gsub.FeatureList.FeatureRecord if r.FeatureTag == "ss06")
                        index, = active.LookupListIndex
                        context = gsub.LookupList.Lookup[index]
                        self.assertEqual((context.LookupType, [s.Format for s in context.SubTable]), (6, [2]))
                    summary = wire.verify(data, style, fit.cell, list(extended.RULES))
                    self.assertEqual(summary["matching"], 63)

    def test_damaged_contours(self):
        with read_font(wayline.project.source_bytes("Regular")) as font:
            extended.install(font)
            self.assertEqual(extended.check_joins(font, arrows.PLEX), 336)
            dash = font["glyf"][extended.DASH]
            dash.endPtsOfContours[0] += 1
            with self.assertRaisesRegex(ValueError, "WAYLINE_JOIN.*dash"):
                extended.check_joins(font, arrows.PLEX)
            dash.endPtsOfContours[0] -= 1
            rail = font["glyf"][extended.D_MIDDLE].coordinates
            x, y = rail[0]
            rail[0] = x, y + 1
            with self.assertRaisesRegex(ValueError, "WAYLINE_JOIN.*doubleMiddle"):
                extended.check_joins(font, arrows.PLEX)
