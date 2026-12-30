"""Generate a project in a separate checkout and use it through the actual CLI."""
import base64
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from toolkit.fonts import Fault, ROOT, read_font
from toolkit.outputs import Outputs
from toolkit.scaffold import scaffold
from toolkit.starter import choices


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.parent = self.root / "families"
        self.parent.mkdir()
        self.folder = self.parent / "my-font"
        self.vendor = self.root / "vendor/plexmono"
        shutil.copytree(ROOT / "vendor/plexmono", self.vendor)

    def cli(self, *args, cwd=None):
        result = subprocess.run([sys.executable, "-B", "becktype.py", *args],
                                cwd=cwd or self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_end_to_end_in_isolated_checkout(self):
        shutil.copy(ROOT / "becktype.py", self.root)
        shutil.copy(ROOT / "families/__init__.py", self.parent)
        shutil.copytree(ROOT / "toolkit", self.root / "toolkit", ignore=shutil.ignore_patterns("__pycache__"))
        for filename in ("pyproject.toml", "uv.lock", "families/release.py", "families/release.json",
                         "families/requirements.py", "families/cover/__init__.py", "families/cover/monogram.html"):
            (self.root / filename).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / filename, self.root / filename)
        source = self.cli("inspect", "--from", "plexmono")
        self.assertEqual(source["choices"], choices())
        created = self.cli("new", "my-font", "--from", "plexmono")
        self.assertEqual(created["feature"]["character"], "0")
        self.assertEqual(created["edit"], "families/my-font/catalog.json")
        self.assertTrue((self.root / created["guide"]).is_file())
        another = self.cli("new", "field-book", "--character", "a")
        self.assertEqual(another["feature"]["glyph"], "a.alt01")
        self.assertEqual(self.cli("inspect", "--family", "field-book")["choices"], source["choices"])
        self.assertTrue(all((self.root / file).is_file() for file in created["files"]))
        self.assertEqual(created["family"], json.loads((self.folder / "family.json").read_text()))
        entry = next(f for f in self.cli("list")["families"] if f["id"] == "my-font")
        self.assertEqual(entry, dict(created["family"], module="families.my-font"))
        family = ("--family", "my-font")
        example = json.loads((self.root / entry["example"]).read_text())
        self.assertEqual(set(self.cli("schema", *family)["oneOf"][0]["required"]), set(example))
        self.assertEqual(self.cli("inspect", *family)["source"], created["source"])
        plan = self.cli("plan", *family)
        self.assertEqual(self.cli("check", *family)["fonts"], 2)
        out = self.root / "dist"
        self.assertFalse(out.exists())
        build = self.cli("build", *family)
        self.assertEqual([Path(f["path"]).name for f in build["files"]], plan["outputs"])
        self.assertEqual(build, self.cli("build", *family))
        payload = (out / "BeckMyFontB-Regular.ttf").read_bytes()
        saved = json.loads((out / "BeckMyFontB.json").read_text())
        self.assertEqual(saved, plan["profile"])
        self.assertEqual(saved["version"], 2)
        self.assertEqual(saved["binding"]["character"], "0")
        self.assertEqual(build, self.cli("build", *family, "--profile", str(out / "BeckMyFontB.json")))
        self.assertEqual((out / "BeckMyFontB-OFL.txt").read_bytes(), (self.vendor / "OFL.txt").read_bytes())
        for ext in ("ttf", "woff2"):
            font = read_font((out / f"BeckMyFontB-Regular.{ext}").read_bytes())
            self.assertEqual(font["name"].getBestFamilyName(), "Beck My Font B")
            self.assertIn("SIL OPEN FONT LICENSE", font["name"].getDebugName(13))
            self.assertEqual(font.getBestCmap()[ord("0")], "zero.alt01")
            self.assertEqual(font.getBestCmap()[ord("O")], "O")
        release = self.cli("release", *family)
        self.assertEqual(release["adapter"]["id"], "my-font")
        result = self.cli("rebuild", release["files"][0]["path"], "--sha256", release["sha256"])
        self.assertTrue(result["identical"])
        self.cli("proof", *family)
        self.assertIn(base64.b64encode(payload), (out / "my-font.html").read_bytes())
        with ZipFile(self.root / release["files"][0]["path"]) as bundle:
            self.assertEqual(bundle.read("comparison.html"), (out / "my-font.html").read_bytes())
            self.assertIn(b"comparison.html", bundle.read("README.md"))
            self.assertEqual(json.loads(bundle.read("profile.json")), saved)
            # Recompile using the bundled sources alone, without checkout templates.
            fresh = self.root / "clean source"
            for name in bundle.namelist():
                if name.startswith("compiler/") or name == "profile.json":
                    bundle.extract(name, fresh)
        rebuilt = self.cli("release", *family, "--profile", "../profile.json", cwd=fresh / "compiler")
        self.assertEqual(rebuilt["sha256"], release["sha256"])
        (self.folder / "example.json").write_text(json.dumps(dict(example, alternate=False)))
        self.cli("proof", *family)
        self.assertIn(b'"selected":0', (out / "my-font.html").read_bytes())
        self.cli("site", *family)
        site = out / "site/my-font"
        for letter, glyph in (("A", "zero"), ("B", "zero.alt01")):
            path, = (site / "fonts").glob(f"BeckMyFont{letter}-Regular-*.ttf")
            self.assertIn(path.name, (site / "index.html").read_text())
            self.assertEqual(read_font(path.read_bytes()).getBestCmap()[48], glyph)
            if letter == "B":
                self.assertEqual(path.read_bytes(), payload)

    def test_every_advertised_choice_builds_both_variants(self):
        for i, choice in enumerate(choices()):
            with self.subTest(choice=choice["character"]):
                result = scaffold(self.root, f"trial-{i}", "plexmono", choice["character"])
                self.assertEqual(result["feature"], choice)
                project = runpy.run_path(str(self.parent / f"trial-{i}/__init__.py"))["project"]
                self.assertEqual(project.catalog, choice)
                self.assertEqual(project.matrix()["fonts"], 2)
        with self.assertRaisesRegex(Fault, "UNKNOWN_CHARACTER") as failure:
            scaffold(self.root, "unsupported", "plexmono", "b")
        self.assertIn("a", failure.exception.detail["supported"])
        self.assertFalse((self.parent / "unsupported").exists())

    def test_catalog_repair_reports_the_field_and_location(self):
        scaffold(self.root, "my-font", "plexmono", "a")
        cat = self.folder / "catalog.json"
        feature = json.loads(cat.read_text())
        for content, key, detail in [("{", "line", 1),
                                     (json.dumps(dict(feature, control="aa")), "case", "control"),
                                     (json.dumps(dict(feature, sample="moon")), "case", "sample")]:
            cat.write_text(content)
            with self.assertRaises(Fault) as error:
                runpy.run_path(str(self.folder / "__init__.py"))
            self.assertEqual(error.exception.detail[key], detail)
            self.assertEqual(error.exception.detail["path"], "families/my-font/catalog.json")

    def test_saved_selection_follows_only_its_binding(self):
        from toolkit.adapters import SourceAdapter
        scaffold(self.root, "my-font", "plexmono", "g")
        def project():
            return runpy.run_path(str(self.folder / "__init__.py"))["project"]
        original = project()
        recipe = original.release_recipe(json.loads((self.folder / "example.json").read_bytes()))
        profile = recipe["profile"]
        self.assertEqual(profile["binding"]["source_sha256"], original.source["sha256"])
        path = self.folder / "catalog.json"
        path.write_text(json.dumps(dict(original.catalog, sample="g and ğ", control="ğ")))
        out = Outputs(".")
        project().build(profile, out)
        for ext in ("ttf", "woff2"):
            font = read_font(out.files[Path("BeckMyFontB-Regular." + ext)])
            self.assertEqual(font.getBestCmap()[ord("ğ")], "gbreve")
        for field in ("glyph", "source_sha256", "tag", "character"):
            stale = dict(profile, binding={**profile["binding"], field: "changed"})
            with self.assertRaisesRegex(Fault, "PROFILE_BINDING"):
                original.plan(stale)
        path.write_text(json.dumps(next(c for c in choices() if c["character"] == "a")))
        updated = project()
        with self.assertRaisesRegex(Fault, "PROFILE_BINDING"):
            updated.release_recipe(profile)
        current = updated.release_recipe(json.loads((self.folder / "example.json").read_bytes()))
        a, b = [SourceAdapter.from_dict(item["adapter"]) for item in (recipe, current)]
        self.assertFalse(a.migrate({"u0067.ss02": True}, b)["compatible"])

    def test_reject_paths_collisions_and_existing_files(self):
        for name in ("", "../escape", "/tmp/escape", "a.b", "bad\\x", "a--b", "a_", "2b", "Å",
                     "Upper", "a" * 33, "aux", "x\n", None):
            with self.subTest(name=name), self.assertRaisesRegex(Fault, "FAMILY_ID"):
                scaffold(self.root, name, "plexmono")
        for slug in ("challenge", "workbench", "survey-pike", "saltmarsh-ledger"):
            with self.assertRaisesRegex(Fault, "FAMILY_EXISTS"):
                scaffold(self.root, slug, "plexmono")
        with self.assertRaisesRegex(Fault, "RESERVED_NAME"):
            scaffold(self.root, "my-plex", "plexmono")
        with self.assertRaisesRegex(Fault, "UNKNOWN_SOURCE"):
            scaffold(self.root, "my-font", "../plexmono")
        self.assertEqual(list(self.parent.iterdir()), [])
        scaffold(self.root, "my-font", "plexmono")
        edited = self.folder / "catalog.json"
        edited.write_text("local edits")
        for name in ("my-font", "myfont"):
            with self.assertRaisesRegex(Fault, "FAMILY_EXISTS"):
                scaffold(self.root, name, "plexmono")
        self.assertEqual(edited.read_text(), "local edits")

    def test_no_following_links_or_partial_registration(self):
        other = self.root / "outside"
        other.mkdir()
        self.folder.symlink_to(other, target_is_directory=True)
        with self.assertRaisesRegex(Fault, "FAMILY_EXISTS"):
            scaffold(self.root, "my-font", "plexmono")
        self.folder.unlink()
        real_open = Path.open

        def fail_manifest(path, *args, **kwargs):
            if path.name == "family.json":
                raise OSError("No space")
            return real_open(path, *args, **kwargs)

        with patch.object(Path, "open", fail_manifest), self.assertRaisesRegex(OSError, "No space"):
            scaffold(self.root, "my-font", "plexmono")
        self.assertFalse(self.folder.exists())
        self.parent.rmdir()
        self.parent.symlink_to(other, target_is_directory=True)
        with self.assertRaisesRegex(Fault, "FAMILIES_PATH"):
            scaffold(self.root, "my-font", "plexmono")
        self.assertEqual(list(other.iterdir()), [])

    def test_source_digests_checked_before_writes(self):
        for path in (self.vendor / "OFL.txt", self.vendor / "IBMPlexMono-Regular.ttf"):
            original = path.read_bytes()
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(Fault, "SOURCE_CHANGED"):
                scaffold(self.root, "my-font", "plexmono")
            self.assertFalse(self.folder.exists())
            path.write_bytes(original)

    def test_bad_profile_and_feature_edits(self):
        scaffold(self.root, "my-font", "plexmono")
        profile = json.loads((self.folder / "example.json").read_text())
        build = runpy.run_path(str(self.folder / "__init__.py"))["build"]
        out = Outputs(self.root / "dist")
        for changes, code in [({"family": "elsewhere"}, "PROFILE_FAMILY"), ({"version": True}, "PROFILE_VERSION"),
                              ({"alternate": 1}, "EXPECTED_BOOLEAN"), ({"extra": True}, "PROFILE_SHAPE")]:
            with self.assertRaisesRegex(Fault, code):
                build(dict(profile, **changes), out)
        catalog = self.folder / "catalog.json"
        feature = json.loads(catalog.read_text())
        for changes, code in [({"control": "0"}, "FEATURE_FIXTURE"), ({"glyph": "missing"}, "UNKNOWN_GLYPH"),
                              ({"tag": "ss04"}, "SUBSTITUTION")]:
            catalog.write_text(json.dumps(dict(feature, **changes)))
            with self.assertRaisesRegex(Fault, code):
                runpy.run_path(str(self.folder / "__init__.py"))["build"](profile, out)
        self.assertEqual(out.files, {})
        # A second supported alternate requires only family-local data edits.
        catalog.write_text(json.dumps(dict(feature, label="Single-storey g", proof="ag", character="g",
                                           glyph="g.alt01", tag="ss02", positive="gag")))
        runpy.run_path(str(self.folder / "__init__.py"))["build"](profile, out)
        font = read_font(out.files[Path("BeckMyFontB-Regular.ttf")])
        self.assertEqual(font.getBestCmap()[ord("g")], "g.alt01")
        self.assertEqual(font.getBestCmap()[ord("0")], "zero")
