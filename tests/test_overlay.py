"""Geometry checks on the actual static SVG paths emitted by the diff proof."""
import unittest
from xml.etree import ElementTree

from fontTools.pens.boundsPen import BoundsPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib.scaleUpem import scale_upem

from toolkit.fonts import ROOT, as_bytes, read_font
from toolkit.overlay import overlay


SOURCE = (ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf").read_bytes()


def glyph(name, advance=(600, 0), offset=(0, 0)):
    return {"glyph": name, "advance": advance, "offset": offset}


def proof(before, after, text="--"):
    group = {"before": before, "after": after, "changes": ["outline"]}
    return {"before": {"upem": 1000}, "after": {"upem": 1000}, "lines": [
        {"text": "match", "clusters": [{"changes": []}]},
        {"text": text, "clusters": [group]},
    ]}


def bounds(path):
    pen = BoundsPen(None)
    parse_path(path.attrib["d"], pen)
    return pen.bounds


class OverlayTests(unittest.TestCase):
    def test_shared_origin_and_offsets_with_overhang(self):
        sample = proof([glyph("hyphen")] * 2, [
            glyph("hyphen", (720, 110), (-410, -500)), glyph("hyphen", offset=(90, 30)),
        ])
        root = ElementTree.fromstring(overlay(sample, [SOURCE, SOURCE]))
        self.assertIn("Line 2", root.findtext("h2"))
        svg = root.find(".//svg")
        before, after = svg.findall("g")
        x, y, w, h = map(float, svg.attrib["viewBox"].split())
        base = bounds(before[0])
        for path, dx, dy in [(before[1], 600, 0), (after[0], -410, 500), (after[1], 810, -140)]:
            x0, y0, x1, y1 = bounds(path)
            self.assertEqual((x0, y0), (base[0] + dx, base[1] + dy))
            self.assertTrue(x < x0 < x1 < x + w and y < y0 < y1 < y + h)

    def test_same_scale_for_composites_and_safe_label(self):
        with read_font(SOURCE) as font:
            scale_upem(font, 2000)
            larger = as_bytes(font)
        text = '"><script>alert(1)</script>'
        report = proof([glyph("eacute")], [glyph("eacute", (1200, 0))], text)
        report["after"]["upem"] = 2000
        svg = ElementTree.fromstring(overlay(report, [SOURCE, larger])).find(".//svg")
        self.assertEqual(svg.attrib["aria-label"], text)
        self.assertIsNone(svg.find(".//script"))
        before, after = svg.findall("g")
        self.assertEqual(bounds(before[0]), bounds(after[0]))

    def test_no_overlay_for_matches_blank_or_excessive_runs(self):
        report = proof([glyph("space")], [glyph("space")], " ")
        self.assertEqual(overlay(report, [SOURCE, SOURCE]), "")
        report["lines"].pop()
        self.assertEqual(overlay(report, []), "")
        self.assertEqual(overlay(proof([glyph("a")] * 129, []), [SOURCE, SOURCE]), "")
        self.assertEqual(overlay(proof([], [], "x" * 129), []), "")
