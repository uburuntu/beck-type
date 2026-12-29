import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from families import pairwise as pilot
from toolkit.outputs import Outputs


CHOICES = dict(barred_I=True, tailed_l=True, single_storey_a=True, slashed_zero=True)
PROFILE = dict(version=1, base="inter", choices=CHOICES)


class ProfileTests(unittest.TestCase):
    def test_strict_profile(self):
        self.assertEqual(pilot.validate(PROFILE), ("inter", CHOICES))
        for bad, code in [
            ([], "PROFILE_SHAPE"),
            (dict(PROFILE, sample="private"), "PROFILE_SHAPE"),
            (dict(PROFILE, version=True), "PROFILE_VERSION"),
            (dict(PROFILE, base="missing"), "UNKNOWN_BASE"),
            (dict(PROFILE, choices={}), "CHOICES"),
            (dict(PROFILE, choices=dict(CHOICES, typo=False)), "CHOICES"),
            (dict(PROFILE, choices=dict(CHOICES, tailed_l=1)), "EXPECTED_BOOLEAN"),
        ]:
            with self.subTest(code=code, bad=bad), self.assertRaises(pilot.Fault) as exc:
                pilot.validate(bad)
            self.assertEqual(exc.exception.detail["code"], code)

    def test_cli_json_errors_leave_no_output(self):
        invalid = dict(PROFILE, choices=dict(CHOICES, tailed_l="true"))
        with tempfile.TemporaryDirectory() as root:
            path, out = Path(root) / "profile.json", Path(root) / "out"
            for content, code in [("{", "JSONDecodeError"), (json.dumps(invalid), "EXPECTED_BOOLEAN")]:
                path.write_text(content, encoding="utf8")
                run = subprocess.run([sys.executable, str(pilot.ROOT / "becktype.py"), "build", "--profile", path,
                                      "--out", out], capture_output=True, text=True)
                self.assertEqual(run.returncode, 1)
                self.assertEqual(run.stderr, "")
                report = json.loads(run.stdout)
                self.assertIs(report["ok"], False)
                self.assertEqual(report["error"]["code"], code)
                self.assertFalse(out.exists())
            self.assertEqual(report["error"]["path"], "choices.tailed_l")

    def test_adapter_polarity(self):
        self.assertEqual(pilot.resolve("inter", CHOICES), dict(cv08=True, cv05=True, cv11=True, zero=True))
        self.assertEqual(pilot.resolve("ss3", CHOICES), dict(cv01=True, cv04=False, cv02=True, cv19=True))
        straight = dict(CHOICES, tailed_l=False)
        self.assertFalse(pilot.resolve("inter", straight)["cv05"])
        self.assertTrue(pilot.resolve("ss3", straight)["cv04"])


class FontTests(unittest.TestCase):
    def test_exported_glyphs_and_controls(self):
        expected = {
            "inter": (["I.1", "l.ss02", "a.1", "zero.slash"], "l"),
            "ss3": (["uniA7AE", "l", "a.a", "zero.0s"], "l.a"),
        }
        for base, (on, straight) in expected.items():
            prepared = pilot.prepare(base)
            raw, reference, _ = prepared
            for tail in (True, False):
                choices = dict(CHOICES, tailed_l=tail)
                data = pilot.compile_profile(base, choices, prepared)
                cmap = pilot.read_font(data).getBestCmap()
                self.assertEqual([cmap[ord(c)] for c in "Ila0"], on if tail else [on[0], straight, *on[2:]])
            for feature, case in pilot.FORMS.items():
                tag = pilot.BASES[base]["forms"][feature][0]
                control = case["control"]
                self.assertEqual(pilot.shape(reference, control), pilot.shape(reference, control, {tag: True}))
            with self.assertRaises(pilot.Fault) as exc:
                pilot.verify(raw, reference, pilot.resolve(base, CHOICES), base)
            self.assertEqual(exc.exception.detail["code"], "SHAPE_MISMATCH")

    def test_bad_control_is_rejected(self):
        with patch.dict(pilot.FORMS["slashed_zero"], control="0"), self.assertRaises(pilot.Fault) as exc:
            pilot.prepare("ss3")
        self.assertEqual(exc.exception.detail, dict(code="FEATURE_FIXTURE", base="ss3",
                         feature="slashed_zero", case="control", text="0"))

    def test_repeat_builds_match(self):
        with tempfile.TemporaryDirectory() as root:
            first, second = Path(root) / "first", Path(root) / "second"
            for folder in (first, second):
                out = Outputs(folder)
                pilot.build(dict(PROFILE, base="ss3"), out)
                out.publish()
            files = {p.name: p.read_bytes() for p in first.iterdir()}
            self.assertEqual({Path(name).suffix for name in files}, {".woff2", ".ttf", ".txt", ".json"})
            self.assertEqual(files, {p.name: p.read_bytes() for p in second.iterdir()})
