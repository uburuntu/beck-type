"""Labeled node construction, interaction with native alternates and invalid runs."""
from importlib import import_module
from itertools import product
import re
import unittest

import uharfbuzz as hb

from families import wayline
from families.wayline import arrows, extended, nodes
from toolkit.fonts import as_bytes, read_font, shape, woff2
from toolkit.opentype import bounded_span


narrow = import_module("families.wayline-narrow")
FAMILIES = [(wayline.project, arrows.PLEX), (narrow.project, narrow.DESIGN)]


class SpanTests(unittest.TestCase):
    def test_unambiguous_delimiters_and_edge_coverage(self):
        left, body, right = {"L": "left"}, {"a": "a.alt"}, {"R": "right"}
        self.assertTrue(list(bounded_span(left, body, right, 1)))
        for spec in [(left, {}, right, 2), (left, body, left, 2), (body, body, right, 2),
                     (left, body, body, 1), (left, body, right, 0), (left, body, right, 1.5),
                     (left, body, right, True)]:
            with self.assertRaises(ValueError):
                list(bounded_span(*spec))
        for edge in [{}, {"b": "b.alt"}, {"a": "a.wrong"}]:
            with self.assertRaises(ValueError):
                list(bounded_span(left, body, right, 2, edge=edge))

    def test_invalid_source_rejected_before_drawing(self):
        for project, design in FAMILIES:
            with read_font(project.source_bytes("Regular")) as font:
                old_order = list(font.getGlyphOrder())
                font["hmtx"][font.getBestCmap()[ord("A")]] = (1, 1)
                with self.assertRaisesRegex(ValueError, "label cells"):
                    nodes.install(font, design)
                self.assertEqual(font.getGlyphOrder(), old_order)

    def test_every_short_run_and_length_boundary(self):
        # Include repeated delimiters, touching spans, invalid punctuation and
        # interior spaces. Group batches with a character outside the grammar.
        words = ["".join(s) for n in range(1, 7) for s in product("[]a !", repeat=n)]
        for n in range(1, 15):
            for left, right in product((" ", "B"), repeat=2):
                words.append("[" + left + "a" * max(n - 2, 0) + right + "]")
            words.append("[B" + " " * n + "C]")
        words += ["[A][B][C]", "[ab][def][ghi]]", "[[a][abc][123456789012]", "[a_[b]c]"]
        label = re.compile(r"(?<!\[)\[(?:[a-zA-Z0-9]|[a-zA-Z0-9][a-zA-Z0-9 ]{0,10}[a-zA-Z0-9])\](?!\])")
        for project, design in FAMILIES:
            with read_font(project.source_bytes("Regular")) as font:
                nodes.install(font, design)
                shaped = hb.Font(hb.Face(as_bytes(font)))
                for start in range(0, len(words), 256):
                    batch = "|".join(words[start:start + 256])
                    expected = list(shape(shaped, batch))
                    for match in label.finditer(batch):
                        for i in range(*match.span()):
                            expected[i] = (font.getGlyphID(nodes.glyph(batch[i])), *expected[i][1:])
                    actual = shape(shaped, batch, {"ss10": True})
                    if expected != actual:
                        i = next(i for i, (a, b) in enumerate(zip(actual, expected)) if a != b)
                        self.fail(f"{project.name}: {batch[max(0,i-14):i+15]!r} at {i}, "
                                  f"expected {expected[i]}, got {actual[i]}")

    def test_outlines_and_alternates_roundtrip(self):
        for project, design in FAMILIES:
            for style in ("Regular", "Bold"):
                with self.subTest(family=project.name, style=style):
                    source = project.source_bytes(style)
                    with read_font(source) as font:
                        extended.install(font, design)
                        nodes.install(font, design)
                        old_order = list(font.getGlyphOrder())
                        with self.assertRaisesRegex(ValueError, "already in use"):
                            nodes.install(font, design)
                        self.assertEqual(font.getGlyphOrder(), old_order)
                        ttf = as_bytes(font)
                    decoded = []
                    woff2(ttf, decoded.append)
                    for data in [ttf, *decoded]:
                        with read_font(data) as result:
                            self.check_geometry(result, design)
                            self.check_alternates(source, data, result, design.cell)

    def check_geometry(self, font, design):
        info = nodes.frame(design, font["OS/2"].usWeightClass)
        self.assertEqual(info.bottom + info.top, 2 * design.axis)
        self.assertLessEqual(info.top, font["hhea"].ascent)
        self.assertGreaterEqual(info.bottom, font["hhea"].descent)
        for name in nodes.glyphs(design):
            g = font["glyf"][name]
            self.assertEqual(font["hmtx"][name], (design.cell, g.xMin))
            self.assertEqual((g.yMin, g.yMax), (info.bottom, info.top))
            # Each rail reaches full thickness at the seam. Its overhang
            # enters the next cell with a chamfer on each side.
            for edge, sign, cap in ((0, -1, "["), (design.cell, 1, "]")):
                actual = sorted((sign * (x - edge), y) for x, y in g.coordinates if sign * (x - edge) >= 0)
                expected = []
                if name != nodes.glyph(cap):
                    for y in (info.bottom, info.top - info.stroke):
                        o = design.overlap
                        expected.extend([(0, y), (o, y + o), (o, y + info.stroke - o), (0, y + info.stroke)])
                self.assertEqual(actual, sorted(expected), name)
            if name in (nodes.glyph("["), nodes.glyph("]")):
                continue
            # Letter ink must stay in the aperture. Space contributes only rails.
            label = g.coordinates[g.endPtsOfContours[1] + 1:]
            self.assertEqual(not label, name == nodes.glyph(" "))
            for x, y in label:
                self.assertTrue(0 < x < design.cell, name)
                self.assertTrue(info.bottom + info.stroke + 65 <= y <= info.top - info.stroke - 65, name)

    def check_alternates(self, source, data, font, cell):
        native = hb.Font(hb.Face(source))
        output = hb.Font(hb.Face(data))
        tags = ("ss01", "ss02", "ss03", "ss04", "zero") if cell == 600 else ("ss02", "zero")
        sample = "[ag0]-->[j0]"
        for tag in tags:
            old = shape(native, sample, {tag: True})
            self.assertNotEqual(old, shape(native, sample))
            self.assertEqual(old, shape(output, sample, {tag: True}))
            framed = shape(output, sample, {tag: True, "ss10": True, "ss06": True})
            self.assertEqual([row[1:] for row in old], [row[1:] for row in framed])
            expected = []
            for i, (orig, default) in enumerate(zip(old, shape(native, sample))):
                if 5 <= i < 8:
                    expected.append(arrows.RULES["-->"][i-5])
                elif orig[0] == default[0]:
                    expected.append(nodes.glyph(sample[i]))
                else:
                    expected.append("wayline.node." + font.getGlyphName(orig[0]))
            self.assertEqual([font.getGlyphName(row[0]) for row in framed], expected)
