"""An earlier master can supply a missing drawing without undoing later work."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fontTools.misc import plistlib
from fontTools.ufoLib import UFOReader

from toolkit.beck_cli.project import inputs
from toolkit.beck_cli.restore import restore, tree_sha256


TRIANGLE = ('<contour><point x="0" y="0" type="line"/><point x="100" y="0" type="line"/>'
            '<point x="50" y="150" type="line"/></contour>')
COMPOSITE = '<component base="I"/><component base="dots" yOffset="200"/>'


def glyph(root, name, chars="", outline=TRIANGLE, width=500):
    directory = root / "glyphs"
    index = directory / "contents.plist"
    contents = plistlib.loads(index.read_bytes()) if index.exists() else {}
    contents[name] = name + ".glif"
    index.write_bytes(plistlib.dumps(contents))
    codes = "".join(f'<unicode hex="{ord(c):04X}"/>' for c in chars)
    (directory / contents[name]).write_text(
        f'<glyph name="{name}" format="2"><advance width="{width}"/>{codes}'
        f'<outline>{outline}</outline><anchor x="50" y="100" name="top"/></glyph>')


def snapshot(root):
    return {f.relative_to(root).as_posix(): f.read_bytes() for f in root.rglob("*") if f.is_file()}


class RestoreTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.source = self.root / "Current.ufo"
        self.reference = self.root / "Earlier.ufo"
        self.out = self.root / "Recovered.ufo"
        (self.source / "glyphs").mkdir(parents=True)
        self.info = {"familyName": "Probe", "styleName": "Regular", "unitsPerEm": 1000}
        for filename, data in [("metainfo", {"formatVersion": 3}), ("fontinfo", self.info),
                               ("layercontents", [["foreground", "glyphs"]])]:
            (self.source / f"{filename}.plist").write_bytes(plistlib.dumps(data))
        glyph(self.source, "A", "A")
        glyph(self.source, "I", "І")
        glyph(self.source, "dots")
        shutil.copytree(self.source, self.reference)
        glyph(self.reference, "Yi", "Ї", COMPOSITE)
        glyph(self.reference, "Ghe", "Ґ")
        glyph(self.source, "A", "A", width=620)
        (self.source / "features.fea").write_text("# Only in the current master\n")

    def blocked(self, chars, code):
        result = restore(self.source, self.reference, chars, self.out)
        self.assertIn(code, [b["code"] for b in result["blockers"]], result)
        self.assertEqual(result["changed"], [])
        self.assertFalse(self.out.exists())

    def test_plan_and_repair_preserve_both_inputs_and_existing_files(self):
        before, reference = snapshot(self.source), snapshot(self.reference)
        plan = restore(self.source, self.reference, "ҐЇ")
        self.assertEqual(plan["blockers"], [])
        self.assertEqual([m["codepoint"] for m in plan["missing"]], ["U+0490", "U+0407"])
        self.assertEqual(plan["changed"], [])
        self.assertIsNone(plan["out"])
        self.assertEqual(set(self.root.iterdir()), {self.source, self.reference})
        report = restore(self.source, self.reference, "ҐЇ", self.out)
        self.assertEqual(report["changed"], ["Ghe", "Yi"])
        self.assertEqual(report["output_sha256"], tree_sha256(self.out))
        self.assertEqual(report["source_sha256"], inputs(
            self.root, {"targets": [{"source": self.source.name}]})[self.source.name])
        self.assertEqual(snapshot(self.source), before)
        self.assertEqual(snapshot(self.reference), reference)
        expected = {**before, **{k: reference[k] for k in (
            "glyphs/Ghe.glif", "glyphs/Yi.glif", "glyphs/contents.plist")}}
        self.assertEqual(snapshot(self.out), expected)
        with UFOReader(self.out) as reader:
            self.assertEqual(reader.getGlyphSet().getComponentReferences()["Yi"], ["I", "dots"])

    def test_all_or_nothing_for_conflicts_and_missing_drawings(self):
        self.blocked("ҐA", "UNICODE_CONFLICT")
        self.blocked("ҐЯ", "REFERENCE_MISSING")
        glyph(self.reference, "Other", "Ґ")
        self.blocked("Ґ", "REFERENCE_AMBIGUOUS")
        glyph(self.reference, "Yi", "Її")
        self.blocked("Ї", "MULTIPLE_UNICODES")
        glyph(self.reference, "Yi", "Ї", "")
        self.blocked("Ї", "BLANK_GLYPH")
        (self.source / "glyphs/yi.glif").write_text("unindexed")
        self.blocked("Ї", "FILENAME_CONFLICT")
        glyph(self.source, "Yi")
        self.blocked("Ї", "GLYPH_CONFLICT")

    def test_family_master_and_scale_must_agree(self):
        for key, value in (("familyName", "Other"), ("styleName", "Bold"), ("unitsPerEm", 2048)):
            with self.subTest(field=key):
                (self.source / "fontinfo.plist").write_bytes(plistlib.dumps({**self.info, key: value}))
                self.blocked("Ґ", "MASTER_MISMATCH")

    def test_component_closure_and_cycles(self):
        glyph(self.source, "dots", width=510)
        self.blocked("ҐЇ", "COMPONENT_CHANGED")
        glyph(self.reference, "Yi", "Ї", '<component base="Ghe"/>')
        self.blocked("Ї", "COMPONENT_MISSING")
        self.assertEqual(restore(self.source, self.reference, "ЇҐ")["blockers"], [])
        glyph(self.reference, "Ghe", "Ґ", '<component base="Yi"/>')
        self.blocked("ЇҐ", "COMPONENT_CYCLE")
        glyph(self.reference, "Ghe", "Ґ", '<component base="missing"/>')
        self.blocked("Ґ", "REFERENCE_COMPONENT_MISSING")

    def test_surviving_composite_needs_its_lost_base(self):
        glyph(self.source, "survivor", outline='<component base="Ghe"/>')
        self.blocked("Ї", "COMPONENT_MISSING")
        self.assertEqual(restore(self.source, self.reference, "Ґ")["blockers"], [])

    def test_no_group_kerning_or_export_merges(self):
        (self.reference / "groups.plist").write_bytes(plistlib.dumps({"letters": ["Ghe"]}))
        self.blocked("Ґ", "GROUP_REVIEW")
        (self.source / "kerning.plist").write_bytes(plistlib.dumps({"A": {"Yi": -20}}))
        self.blocked("Ї", "KERNING_REVIEW")
        (self.reference / "lib.plist").write_bytes(plistlib.dumps({"public.skipExportGlyphs": ["Yi"]}))
        (self.source / "kerning.plist").write_bytes(plistlib.dumps({}))
        self.blocked("Ї", "EXPORT_DISABLED")

    def test_invalid_requests_links_and_occupied_paths(self):
        for chars in ("", "ҐҐ", "\n"):
            with self.subTest(chars=chars), self.assertRaises(ValueError):
                restore(self.source, self.reference, chars)
        self.out.mkdir()
        for out in (self.source, self.reference, self.out, self.root / "other" / "New.ufo"):
            with self.subTest(out=out), self.assertRaises(ValueError):
                restore(self.source, self.reference, "Ґ", out)
        self.assertTrue(self.out.is_dir())
        (self.reference / "link").symlink_to(self.source / "fontinfo.plist")
        with self.assertRaisesRegex(ValueError, "symbolic links"):
            restore(self.source, self.reference, "Ґ")

    def test_no_partial_output_after_write_failure(self):
        with patch("toolkit.beck_cli.restore.plistlib.dumps", side_effect=OSError("write failed")):
            with self.assertRaisesRegex(ValueError, "write failed"):
                restore(self.source, self.reference, "Ґ", self.out)
        self.assertFalse(self.out.exists())
