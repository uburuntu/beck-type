"""An earlier master can supply a missing drawing without undoing later work."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fontTools.misc import plistlib
from fontTools.designspaceLib import DesignSpaceDocument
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

    def designspace(self):
        current, previous = self.root / "sources", self.root / "prior"
        for style, filename in [("Regular", "Regular.ufo"), ("Bold", "masters/Bold.ufo")]:
            for original, folder in [(self.source, current), (self.reference, previous)]:
                shutil.copytree(original, folder / filename)
                (folder / filename / "fontinfo.plist").write_bytes(
                    plistlib.dumps({**self.info, "styleName": style}))
        glyph(previous / "masters/Bold.ufo", "Ghe", "Ґ", width=580)
        source = current / "Probe.designspace"
        source.write_text("""<designspace format="4.1">
          <axes><axis tag="wght" name="Weight" minimum="400" default="400" maximum="700"/></axes>
          <sources>
            <source filename="Regular.ufo">
              <location><dimension name="Weight" xvalue="400"/></location>
            </source>
            <source filename="masters/Bold.ufo">
              <location><dimension name="Weight" xvalue="700"/></location>
            </source>
          </sources>
        </designspace>""")
        return source, previous, self.root / "repair"

    def test_designspace_dry_run_then_recover_both_masters(self):
        source, previous, out = self.designspace()
        before = snapshot(self.root)
        names = ["Regular.ufo", "masters/Bold.ufo"]
        plan = restore(source, previous, "ҐЇ")
        self.assertEqual(plan["blockers"], [])
        self.assertEqual(plan["changed"], [])
        self.assertEqual(list(plan["masters"]), names)
        for master in plan["masters"].values():
            self.assertIsNone(master["out"])
            self.assertEqual([m["glyph"] for m in master["missing"]], ["Ghe", "Yi"])
        self.assertEqual(before, snapshot(self.root))

        result = restore(source, previous, "ҐЇ", out)
        self.assertEqual(result["changed"], names)
        self.assertEqual(result["out"], str(out / source.name))
        self.assertEqual((out / source.name).read_bytes(), source.read_bytes())
        reopened = DesignSpaceDocument.fromfile(result["out"])
        self.assertEqual([Path(s.path) for s in reopened.sources], [out / n for n in names])
        for name in names:
            report = result["masters"][name]
            self.assertEqual(report["changed"], ["Ghe", "Yi"])
            self.assertEqual(report["out"], str(out / name))
            self.assertEqual(report["output_sha256"], tree_sha256(out / name))
            expected = snapshot(source.parent / name)
            for key in ("glyphs/Ghe.glif", "glyphs/Yi.glif", "glyphs/contents.plist"):
                expected[key] = (previous / name / key).read_bytes()
            self.assertEqual(snapshot(out / name), expected)
        self.assertEqual(before, {k: v for k, v in snapshot(self.root).items() if not k.startswith("repair/")})

    def test_designspace_one_conflict_blocks_all_masters(self):
        source, previous, out = self.designspace()
        glyph(source.parent / "masters/Bold.ufo", "Existing", "Ґ")
        before = snapshot(self.root)
        result = restore(source, previous, "ҐЇ", out)
        self.assertEqual(result["blockers"], [
            {"code": "UNICODE_CONFLICT", "codepoint": "U+0490", "master": "masters/Bold.ufo"}])
        self.assertEqual(result["changed"], [])
        self.assertEqual(result["masters"]["Regular.ufo"]["changed"], [])
        self.assertFalse(out.exists())
        self.assertEqual(before, snapshot(self.root))

    def test_designspace_different_glyph_names_and_disabled_exports(self):
        source, previous, out = self.designspace()
        design = DesignSpaceDocument.fromfile(source)
        design.lib["public.skipExportGlyphs"] = ["Yi"]
        design.write(source)
        disabled = restore(source, previous, "Ї", out)
        self.assertEqual([b["code"] for b in disabled["blockers"]], ["EXPORT_DISABLED"] * 2)
        glyph(previous / "masters/Bold.ufo", "Ghe")
        glyph(previous / "masters/Bold.ufo", "Alternate", "Ґ")
        self.assertEqual(restore(source, previous, "Ґ", out)["blockers"], [{"code": "GLYPH_NAMES_DIFFER"}])
        self.assertFalse(out.exists())

    def test_designspace_rejects_bad_master_paths_and_nondefault_layers(self):
        source, previous, out = self.designspace()
        xml = source.read_text()
        for value in ('filename="../Current.ufo"', 'filename="/Regular.ufo"', 'filename="Regular.ufo"',
                      'filename="C:/Bold.ufo"', 'filename="masters/Bold.ufo" layer="sketch"'):
            source.write_text(xml.replace('filename="masters/Bold.ufo"', value))
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "default-layer"):
                restore(source, previous, "Ґ", out)
            self.assertFalse(out.exists())

    def test_designspace_rejects_existing_nested_and_linked_destinations(self):
        source, previous, out = self.designspace()
        link = self.root / "link"
        link.symlink_to(self.root, target_is_directory=True)
        for path in (self.root, self.root / "absent" / "child", self.root / "bad.ufo",
                     source.parent / "new", previous / "new", self.source / "new", link / "new"):
            with self.subTest(out=path), self.assertRaises(ValueError):
                restore(source, previous, "Ґ", path)
        with self.assertRaises(ValueError):
            restore(source.with_name("missing.designspace"), previous, "Ґ", out)
        self.assertFalse(out.exists())

    def test_designspace_rolls_back_a_second_master_write_failure(self):
        source, previous, out = self.designspace()
        before = snapshot(self.root)
        folders = set(self.root.iterdir())
        first = (previous / "Regular.ufo/glyphs/contents.plist").read_bytes()
        with patch("toolkit.beck_cli.restore.plistlib.dumps", side_effect=[first, OSError("second failed")]):
            with self.assertRaisesRegex(ValueError, "second failed"):
                restore(source, previous, "ҐЇ", out)
        self.assertEqual(before, snapshot(self.root))
        self.assertEqual(folders, set(self.root.iterdir()))
