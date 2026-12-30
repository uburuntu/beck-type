"""Glyphs 3 source checks use the optional compiler dependencies."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from toolkit.beck_cli.glyphs import layer_widths, prepare
from toolkit.beck_cli.project import Problem

try:
    import openstep_plist as plist
except ImportError:
    plist = None


class BuildToolsTests(unittest.TestCase):
    def test_missing_parser_reports_build_extra(self):
        with patch.dict(sys.modules, {"openstep_plist": None}), self.assertRaisesRegex(Problem, "BUILD_TOOLS_MISSING"):
            layer_widths(Path("sample.glyphs"), [600])


@unittest.skipUnless(plist, "Install toolkit[build] to read Glyphs sources")
class GlyphsTests(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        self.source = folder / "sample.glyphs"
        self.dest = folder / "prepared.glyphs"
        self.files = [folder / "one.fea", folder / "two.fea"]
        self.files[0].write_text("# comment\nsub a by a.alt; # second comment\n")
        self.files[1].write_text("sub b by b.alt;")
        self.data = {
            ".formatVersion": 3, "familyName": "Example",
            "fontMaster": [{"id": "L"}, {"id": "B"}],
            "instances": [{"name": "Light"}, {"name": "Medium"}, {"name": "Bold"}],
            "features": [{"tag": "calt", "code": "sub b' a by b.alt;"}, {"tag": "ss01", "code": ""}],
            "glyphs": [{"glyphname": name, "layers": [{"layerId": key, "width": 600}
                                                       for key in ("L", "B")]}
                       for name in ("a", "b", "a.alt", "b.alt")],
        }
        self.data["glyphs"].append({"glyphname": "skip", "export": 0})
        self.save()

    def save(self):
        self.source.write_text(plist.dumps(self.data))

    def edit(self, tag="calt"):
        prepare(self.source, self.dest, exclude_instances=["Medium"],
                family="New Example", features=self.files, tag=tag)

    def test_widths_include_auxiliary_layers_and_require_all_masters(self):
        layers = self.data["glyphs"][0]["layers"]
        layers.append({"layerId": "extra", "associatedMasterId": "L", "width": 600})
        for layer in self.data["glyphs"][1]["layers"]:
            layer["width"] = "0"
        self.save()
        report = layer_widths(self.source, [0, 600])
        self.assertTrue(report["ok"])
        self.assertEqual((report["checked"], report["layers"], report["masters"]), (4, 9, 2))
        layers[-1]["width"] = 0
        self.data["glyphs"][2]["layers"].pop()
        self.data["glyphs"][3]["layers"][0]["width"] = 601
        self.save()
        report = layer_widths(self.source, [0, 600])
        self.assertFalse(report["ok"])
        self.assertEqual([(i["glyph"], i["code"]) for i in report["issues"]], [
            ("a", "LAYER_MISMATCH"), ("a.alt", "LAYER_MISSING"),
            ("b.alt", "LAYER_WIDTH"), ("b.alt", "LAYER_MISMATCH"),
        ])

    def test_custom_feature_and_instance_modify_only_requested_records(self):
        original = self.source.read_bytes()
        self.edit()
        self.assertEqual(self.source.read_bytes(), original)
        self.data["familyName"] = "New Example"
        self.data["instances"][1]["exports"] = 0
        self.data["features"][0]["code"] += "\nsub a by a.alt;\nsub b by b.alt;"
        self.assertEqual(plist.loads(self.dest.read_text(), use_numbers=True), self.data)
        with self.assertRaisesRegex(Problem, "OUTPUT_EXISTS"):
            self.edit()

    def test_unsupported_or_ambiguous_edits_leave_no_partial_file(self):
        for tag, code in (("calt", "FEATURE_TARGET"), ("ss02", "FEATURE_TARGET")):
            self.data["features"][0]["disabled"] = 1
            self.save()
            with self.assertRaisesRegex(Problem, code):
                self.edit(tag)
        for rule, code in (("# comment", "FEATURE_EMPTY"), ("lookup abc;", "FEATURE_SYNTAX"),
                           ("sub a' b by a.alt;", "FEATURE_SYNTAX"), ("sub a by NULL;", "FEATURE_SYNTAX"),
                           ("sub [a b] by [a.alt b.alt];", "FEATURE_SYNTAX"),
                           ("sub a by a.alt; include(other.fea);", "FEATURE_SYNTAX"),
                           ("sub b by skip;", "FEATURE_GLYPH"), ("sub a by b.alt;", "FEATURE_CONFLICT")):
            self.files[1].write_text(rule)
            with self.subTest(rule=rule), self.assertRaisesRegex(Problem, code):
                self.edit("ss01")
        self.data["instances"].append({"name": "Medium"})
        self.save()
        with self.assertRaisesRegex(Problem, "INSTANCE_UNKNOWN"):
            self.edit()
        self.assertFalse(self.dest.exists())

    def test_invalid_sources_and_empty_checks_never_pass(self):
        with self.assertRaisesRegex(Problem, "WIDTHS_INVALID"):
            layer_widths(self.source, [])
        self.data["glyphs"][0]["layers"][1]["layerId"] = "L"
        self.save()
        with self.assertRaisesRegex(Problem, "GLYPHS_INVALID"):
            layer_widths(self.source, [600])
        self.data[".formatVersion"] = 2
        self.save()
        with self.assertRaisesRegex(Problem, "GLYPHS_VERSION"):
            self.edit()
        self.source.write_text("{invalid")
        with self.assertRaisesRegex(Problem, "GLYPHS_INVALID"):
            layer_widths(self.source, [600])
