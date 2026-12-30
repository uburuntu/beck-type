"""Release from source even when previous outputs or an untrusted snapshot exist."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from families import collection
from families.release import compiler_inputs
from toolkit import integrity, releases
from toolkit.cli import main
from toolkit.fonts import ROOT, Fault, sha256
from toolkit.outputs import archive


class BundleTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.profile = ROOT / "examples/adaptive-coding.json"

    def cli(self, *args, code=None):
        output = StringIO()
        with patch.object(sys, "argv", ["beck", *map(str, args)]), redirect_stdout(output):
            result = main(collection)
        report = json.loads(output.getvalue())
        self.assertEqual(result, int(code is not None), report)
        if code:
            self.assertEqual(report["error"]["code"], code)
        return report

    def make(self):
        report = self.cli("release", "--profile", self.profile, "--out", self.folder / "original")
        path, pin = (Path(entry["path"]) for entry in report["files"])
        self.assertEqual(pin.read_text(), f'{sha256(path.read_bytes())}  {path.name}\n')
        return report, path

    def test_reordered_input_and_rebuild_are_identical(self):
        first, path = self.make()
        original = path.read_bytes()
        manifest, files = integrity.verify(original, first["sha256"])
        self.assertEqual(manifest["adapter"]["id"], "coding")
        self.assertEqual(manifest["compiler"]["sha256"], integrity.compiler_digest(manifest["files"]))
        self.assertEqual(files["fonts/inconsolata-OFL.txt"], (ROOT / "vendor/inconsolata/OFL.txt").read_bytes())
        self.assertEqual(json.loads(files["profile.json"]), json.loads(self.profile.read_bytes()))
        self.assertEqual({k for k in files if k.startswith("compiler/vendor/") and k.endswith(".ttf")},
                         {"compiler/" + manifest["sources"][0]["path"]})
        self.assertFalse(any(".git/" in k or "__pycache__" in k or "dist/" in k for k in files))
        reordered = self.folder / "a private filename.json"
        reordered.write_text(json.dumps(json.loads(self.profile.read_bytes()), sort_keys=True))
        second = self.cli("release", "--profile", reordered, "--out", self.folder / "new")
        self.assertEqual(original, Path(second["files"][0]["path"]).read_bytes())
        self.assertNotIn(reordered.name.encode(), original)
        check = self.cli("verify", path, "--sha256", first["sha256"])
        self.assertTrue(check["pinned"])
        self.assertEqual(check["fonts"], first["fonts"])
        built = self.cli("rebuild", path, "--out", self.folder / "rebuilt")
        self.assertTrue(built["identical"])
        self.assertEqual(original, Path(built["files"][0]["path"]).read_bytes())

    def test_foreign_code_is_never_loaded_and_failure_writes_nothing(self):
        _, path = self.make()
        manifest, files = integrity.read(path)
        name = "compiler/becktype.py"
        files[name] = b"raise AssertionError('never execute a supplied compiler')"
        manifest["files"][name] = {"bytes": len(files[name]), "sha256": sha256(files[name])}
        manifest["compiler"]["sha256"] = integrity.compiler_digest(manifest["files"])
        files["manifest.json"] = json.dumps(manifest).encode()
        path.write_bytes(archive(files, stored=True))
        # Internal consistency passes for a repacked snapshot. Identity and reproduction must fail.
        self.assertFalse(self.cli("verify", path)["pinned"])
        self.cli("verify", path, "--sha256", "f" * 64, code="RELEASE_DIGEST")
        dest = self.folder / "wrong"
        result = self.cli("rebuild", path, "--out", dest, code="RELEASE_MISMATCH")
        self.assertEqual(result["error"]["path"], name)
        self.assertTrue(result["error"]["compiler_changed"])
        self.assertFalse(dest.exists())

    def test_input_contract_and_cli_usage(self):
        self.cli("verify", code="RELEASE_USAGE")
        self.cli("verify", "sample.zip", "--family", "signal", code="RELEASE_USAGE")
        self.cli("verify", "sample.zip", "--out", "unexpected", code="RELEASE_USAGE")
        self.cli("rebuild", "sample.zip", "--profile", self.profile, code="RELEASE_USAGE")
        self.cli("build", "--sha256", "a" * 64, code="DIGEST_UNUSED")
        self.cli("release", "--profile", ROOT / "examples/mixer.json", "--family", "signal",
                 "--out", self.folder / "bad", code="PROFILE_SHAPE")
        self.assertFalse((self.folder / "bad").exists())
        for extra in ("../example.txt", "/dev/null", "no-such-input.py"):
            with self.subTest(extra=extra), self.assertRaisesRegex(Fault, "RELEASE_INPUT"):
                releases.assemble(collection()[0], json.loads(self.profile.read_bytes()),
                                  compiler_inputs("pairwise") | {extra})

    def test_canonical_static_styles(self):
        for name in ("signal", "wayline", "wayline-narrow"):
            family = next(f for f in collection() if f.id == name)
            module = __import__(family.module, fromlist=["project"])
            example = json.loads((ROOT / family.example).read_bytes())
            descriptor = module.project.release_recipe(example)
            self.assertEqual(descriptor, module.project.release_recipe(
                dict(example, styles=list(reversed(example["styles"])))))
            self.assertEqual(len(descriptor["sources"]), 1 if name == "wayline-narrow" else 2)
            self.assertEqual([*descriptor["adapter"]["contracts"]], [v["id"] for v in descriptor["features"]])
