"""Check a small template against actual shaping and every individual switch."""
import json
from pathlib import Path
import unittest

from families import pairwise
from families.pairwise import extended
from toolkit.fonts import Fault, ROOT, read_font
from toolkit.instances import check_tables, instance, template
from toolkit.outputs import Outputs


class InstanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw, cls.program, cls.reference = extended.prepare_template()
        cls.profile = json.loads((ROOT / "examples/extended.json").read_bytes())

    def test_independent_switches_and_names(self):
        original = read_font(self.raw)
        forms = extended.catalog()["forms"]
        for key, (_, _, target) in forms.items():
            settings = {k: key == k for k in forms}
            output = instance(self.raw, self.program, settings)
            info = pairwise.plan(dict(self.profile, choices=settings))
            extended.verify(output, self.reference, info)
            with read_font(output) as font:
                for name in (1, 3, 4, 6):
                    self.assertIn("X" + info["id"], font["name"].getDebugName(name))
                for k, entry in extended.catalog()["features"].items():
                    cp = ord(entry["glyph"])
                    self.assertEqual(font.getBestCmap()[cp], target if k == key else original.getBestCmap()[cp])
                for table in ("GSUB", "GPOS", "glyf", "hmtx"):
                    self.assertEqual(font.getTableData(table), original.getTableData(table))
        blank = instance(self.raw, self.program, dict.fromkeys(forms, False))
        self.assertEqual(blank, self.raw)

    def test_reject_bad_profiles_and_damaged_templates(self):
        for updates, code in [({"base": "ss3"}, "FEATURE_BASE"), ({"text": "secret"}, "PROFILE_SHAPE"),
                              ({"version": 3.0}, "PROFILE_VERSION"), ({"choices": {}}, "CHOICES"),
                              ({"choices": dict(self.profile["choices"], spurred_G=1)}, "EXPECTED_BOOLEAN")]:
            out = Outputs("unused")
            with self.assertRaisesRegex(Fault, code):
                pairwise.build(dict(self.profile, **updates), out)
            self.assertFalse(out.files)
        corrupt = self.raw[:-5] + b"wrong"
        with self.assertRaisesRegex(Fault, "INSTANCE_TEMPLATE"):
            instance(corrupt, self.program, self.profile["choices"])
        with self.assertRaisesRegex(Fault, "INSTANCE_CHECKSUM"):
            check_tables(corrupt)
        with self.assertRaisesRegex(Fault, "INSTANCE_CHOICES"):
            instance(self.raw, self.program, {"a": 1})

    def test_replay_always_includes_every_choice(self):
        cat = extended.catalog()
        for passage in [cat["fitting"]["sample"], *cat["replay"]]:
            for form in cat["features"].values():
                self.assertIn(form["glyph"], passage, form["title"])

    def test_collisions_have_both_keys(self):
        glyph = {"zero": "zero.slash"}
        with self.assertRaisesRegex(Fault, "INSTANCE_CONFLICT") as exc:
            template(read_font(self.raw), dict.fromkeys(list(self.program["writes"]), glyph), "X")
        self.assertEqual(exc.exception.detail["character"], ord("0"))
        self.assertEqual(exc.exception.detail["features"], ["barred_I", "tailed_l"])

    def test_cli_source_and_template_match(self):
        out = Outputs("unused")
        choices = dict(reversed(list(self.profile["choices"].items())))
        report = pairwise.build(dict(self.profile, choices=choices), out)
        stem = "BeckPairwiseX" + report["id"]
        self.assertEqual(out.files[Path(stem + ".ttf")], instance(self.raw, self.program, choices))
        self.assertEqual(json.loads(out.files[Path(stem + ".json")]), self.profile)
        self.assertTrue(out.files[Path(stem + ".woff2")].startswith(b"wOF2"))
        self.assertEqual(out.files[Path("inter-OFL.txt")], (ROOT / "vendor/inter/OFL.txt").read_bytes())
