"""Exercise the collection contract independently of any browser or network."""
import argparse
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import types
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from families import COLLECTION, wayline
from toolkit.cli import Family, run
from toolkit.fonts import Fault, ROOT, pinned, sha256
from toolkit.outputs import Outputs


class CollectionTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.args = argparse.Namespace(out=Path(root.name) / "out", command="list",
                                       family=None, profile=None)

    def test_discover_and_plan_both_without_output(self):
        catalog = run(COLLECTION, self.args)
        self.assertEqual([f["id"] for f in catalog["families"]], ["pairwise", "wayline"])
        for family in catalog["families"]:
            self.args.family = family["id"]
            self.args.command = "schema"
            schema = run(COLLECTION, self.args)
            example = json.loads((ROOT / family["example"]).read_text())
            self.assertEqual(set(schema["required"]), set(example))
            self.args.command = "plan"
            plan = run(COLLECTION, self.args)
            self.assertTrue(plan)
        self.args.family = "../../untrusted"
        with self.assertRaisesRegex(Fault, "UNKNOWN_FAMILY"):
            run(COLLECTION, self.args)
        self.assertFalse(self.args.out.exists())

    def test_third_package_and_late_failure(self):
        # No edits to the runner or list of allowed commands for a new family.
        test = Family("test", "Test", "test_family", "example.json", "third")
        bad = Family("broken", "Broken", "bad_family", "example.json", "fourth")

        def render(page):
            return page.outputs.add(page.path, b"third family")

        def fail(page):
            raise Fault("BAD_EXAMPLE")

        self.args.command = "site"
        with patch.dict(sys.modules, {test.module: types.SimpleNamespace(matrix=render),
                                      bad.module: types.SimpleNamespace(matrix=fail)}):
            with self.assertRaisesRegex(Fault, "BAD_EXAMPLE") as exc:
                run((test, bad), self.args)
            self.assertEqual(exc.exception.detail["family"], bad.id)
            self.assertFalse(self.args.out.exists())
            run((test,), self.args)
            self.assertEqual((self.args.out / "site/third/index.html").read_bytes(), b"third family")
            self.assertTrue((self.args.out / "site/.nojekyll").is_file())
            with self.assertRaisesRegex(Fault, "FAMILY_REGISTRY"):
                run((test, test), self.args)

    def test_paths_and_pinned_source(self):
        out = Outputs(self.args.out)
        out.add("test.txt", b"first")
        for path, code in [("test.txt", "OUTPUT_COLLISION"), ("../file", "OUTPUT_PATH"),
                           ("/file", "OUTPUT_PATH")]:
            with self.assertRaisesRegex(Fault, code):
                out.add(path, b"second")
        with self.assertRaisesRegex(Fault, "SOURCE_CHANGED"):
            pinned(ROOT / "examples/reader.json", "0" * 64)
        self.assertFalse(self.args.out.exists())

    def test_profiles_cannot_cross_families(self):
        self.args.command = "build"
        for name, profile in [("pairwise", "wayline"), ("wayline", "reader")]:
            self.args.family = name
            self.args.profile = ROOT / f"examples/{profile}.json"
            with self.assertRaisesRegex(Fault, "PROFILE_SHAPE"):
                run(COLLECTION, self.args)
        for styles in ([], ["Regular"] * 2, ["Other"], ["Bold", 1], "Regular"):
            with self.assertRaisesRegex(Fault, "STYLES"):
                wayline.plan({"version": 1, "family": "wayline", "styles": styles})
        self.assertFalse(self.args.out.exists())

    def test_repeatable_single_style_bundle(self):
        profile = {"version": 1, "family": "wayline", "styles": ["Bold"]}
        first, second = Outputs(self.args.out), Outputs(self.args.out)
        for out in first, second:
            report = wayline.build(profile, out)
            self.assertEqual(sorted(wayline.plan(profile)["outputs"]), sorted(map(str, out.files)))
            self.assertEqual(report["checks_per_format"]["Bold"]["joins"], 9)
        self.assertEqual(first.files, second.files)
        with ZipFile(io.BytesIO(first.files[Path("BeckWayline.zip")])) as z:
            self.assertEqual(set(z.namelist()), {"BeckWayline-Bold.ttf", "BeckWayline-Bold.woff2",
                                                 "manifest.json", "OFL.txt", "USAGE.txt"})
            manifest = json.loads(z.read("manifest.json"))
            for name, digest in manifest["sha256"].items():
                self.assertEqual(digest, sha256(z.read(name)))
            self.assertEqual(z.read("BeckWayline-Bold.ttf"), first.files[Path("BeckWayline-Bold.ttf")])
