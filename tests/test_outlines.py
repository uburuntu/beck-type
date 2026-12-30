"""Inspect the actual browser compiler's TrueType output with fontTools and HarfBuzz."""
import base64
import json
import shutil
import string
import subprocess
import unittest

from fontTools.ttLib.sfnt import calcChecksum
import uharfbuzz as hb

from toolkit.fonts import ROOT, read_font, sha256, shape
from toolkit.outlines import outline_source
from toolkit.starter import source_files, source_spec


class OutlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = outline_source()
        cls.raw, cls.license = source_files(ROOT, source_spec(ROOT))
        cls.original = read_font(cls.raw)
        cls.template = base64.b64decode(cls.source["font"])

    def compile(self, edits, name="Beck Grove"):
        if not shutil.which("node"):
            self.skipTest("The browser compiler requires Node.js")
        script = """
          const {compileOutlines} = require('./toolkit/outlines.js');
          const [source, project] = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
          process.stdout.write(compileOutlines(source, project));
        """
        project = dict(version=1, source=self.source["sha256"], name=name, edits=edits)
        return subprocess.check_output(["node", "-e", script], cwd=ROOT,
                                       input=json.dumps([self.source, project]).encode())

    def edit(self, char, variant, move=True):
        points = [p[:2] for p in self.source["glyphs"][char][variant]["points"]]
        if move:
            # Change a side bearing and a y coordinate, including off-curve points.
            for point in points:
                point[0] -= 5
            points[0][1] += 12
        return dict(variant=variant, points=points)

    def test_pinned_template_keeps_original_mapping_and_layout(self):
        self.assertEqual(sha256(self.raw), self.source["sha256"])
        self.assertEqual(sha256(self.template), self.source["templateSha256"])
        self.assertEqual(self.license.decode(), self.source["license"])
        self.assertEqual(set(self.source["glyphs"]), set(string.ascii_letters + string.digits + "ß" + string.punctuation))
        font = read_font(self.template)
        self.assertEqual(font.getBestCmap(), self.original.getBestCmap())
        for tag in ("glyf", "loca", "hmtx"):
            self.assertTrue(font.reader[tag].startswith(self.original.reader[tag]), tag)
        for tag in ("GSUB", "GDEF", "GPOS", "fpgm", "prep", "cvt ", "gasp", "hhea"):
            self.assertEqual(font.reader[tag], self.original.reader[tag], tag)
        self.assertNotIn("DSIG", font)

    def test_names_license_and_checksums(self):
        for family in ("B", "Beck Grove", "B" * 32):
            data = self.compile({}, name=family)
            self.assertEqual(calcChecksum(data), 0xB1B0AFBA)
            font = read_font(data)
            for tag, entry in font.reader.tables.items():
                raw = font.reader[tag]
                if tag == "head":
                    raw = raw[:8] + bytes(4) + raw[12:]
                self.assertEqual(calcChecksum(raw), entry.checkSum, tag)
            ps = family.replace(" ", "") + "-Regular"
            names = {1: family, 2: "Regular", 3: f"0.100;NONE;{ps}", 4: family + " Regular", 6: ps,
                     13: self.license.decode().replace("\r\n", "\n").rstrip()}
            for field, value in names.items():
                self.assertEqual(font["name"].getDebugName(field), value)
            self.assertEqual(font["OS/2"].achVendID, "NONE")
            self.assertEqual(font.getBestCmap(), self.original.getBestCmap())

    def test_native_alternates_and_edited_neighbor(self):
        expected = {"a": "a.alt01", "g": "g.alt01", "ß": "germandbls.alt01", "0": "zero.alt01"}
        edits = {c: self.edit(c, 1, move=False) for c in expected}
        edits["c"] = self.edit("c", 0)
        data = self.compile(edits)
        self.assertEqual(data, self.compile(dict(reversed(list(edits.items())))))
        font = read_font(data)
        self.assertEqual(calcChecksum(data), 0xB1B0AFBA)
        expected["c"] = "c.edit"
        text = "acgß0 für áàâäå ğ ć ç ĥ B 123 O"
        before = shape(hb.Font(hb.Face(self.raw)), text)
        after = shape(hb.Font(hb.Face(data)), text)
        self.assertEqual(len(before), len(text))
        for char, original, result in zip(text, before, after, strict=True):
            self.assertEqual(result[1:], original[1:], char)
            if char in expected:
                self.assertEqual(result[0], font.getGlyphID(expected[char]))
                self.assertEqual(result[2:], (600, 0, 0, 0))
            else:
                self.assertEqual(result, original, char)
        self.assertTrue(font.reader["glyf"].startswith(self.original.reader["glyf"]))
        edits["0"] = self.edit("0", 2, move=False)
        self.assertEqual(read_font(self.compile(edits)).getBestCmap()[ord("0")], "zero.alt02")

    def test_every_slot_round_trips_points_contours_metrics_and_maps(self):
        for variant in range(3):
            edits = {c: self.edit(c, variant) for c, variants in self.source["glyphs"].items()
                     if variant < len(variants)}
            data = self.compile(edits)
            font = read_font(data)
            self.assertEqual(calcChecksum(data), 0xB1B0AFBA)
            for char, edit in edits.items():
                drawing = self.source["glyphs"][char][variant]
                name = font.getBestCmap()[ord(char)]
                for table in font["cmap"].tables:
                    cp = ord(char) if table.isUnicode() else char.encode("mac_roman")[0]
                    self.assertEqual(table.cmap[cp], name)
                glyph = font["glyf"][name]
                coords, ends, flags = glyph.getCoordinates(font["glyf"])
                self.assertEqual([list(p) for p in coords], edit["points"], char)
                self.assertEqual(ends, drawing["ends"], char)
                self.assertEqual(list(flags), [p[2] for p in drawing["points"]], char)
                self.assertEqual(coords.calcBounds(), (glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax))
                self.assertEqual(font["hmtx"][name], (600, glyph.xMin))
