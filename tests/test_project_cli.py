"""Exercise the maintainer workflow from a caller's directory, including failures."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from toolkit.beck_cli.project import Problem, digest, encode, filenames, inputs, load, validate
from toolkit.fonts import ROOT


class MaintainerTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.src = self.root / "project"
        self.src.mkdir()
        self.font = self.src / "Regular.ttf"
        self.manifest = self.src / "beck.json"
        shutil.copyfile(ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf", self.font)
        shutil.copyfile(ROOT / "vendor/plexmono/OFL.txt", self.src / "OFL.txt")

    def cli(self, *args, status=0):
        result = subprocess.run([sys.executable, ROOT / "becktype.py", "project", *args],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, status, (result.stdout[:320], result.stderr[-800:]))
        data = json.loads(result.stdout)
        self.assertEqual(data["ok"], status == 0)
        self.assertEqual(data["version"], 1)
        return data

    def project(self, **options):
        p = {"version": 1, "family": "IBM Plex Mono", "license": "OFL.txt",
             "targets": [{"source": "Regular.ttf", "file": "Released.ttf", **options}],
             "checks": {"upem": 1000, "weight": 400, "widths": [0, 600], "features": ["zero"],
                        "cases": [{"id": "zero", "text": "B0B", "feature": "zero", "expect": "change"},
                                  {"id": "plain", "text": "BOB", "feature": "zero", "expect": "same"}]}}
        self.manifest.write_bytes(encode(p))
        return p

    def test_from_another_directory(self):
        self.assertIn("build", self.cli("describe")["commands"])
        self.assertEqual(self.cli("inspect", status=2)["error"]["code"], "USAGE")
        report = self.cli("inspect", self.font, "--language", "uk")["fonts"][0]
        self.assertTrue(report["languages"][0]["complete"])
        self.cli("init", self.font, "--project", self.manifest, "--pin", "--license", self.src / "OFL.txt")
        self.assertEqual(self.cli("init", self.font, "--project", self.manifest, status=1)
                         ["error"]["code"], "OUTPUT_EXISTS")
        self.assertEqual(self.cli("plan", self.manifest)["files"], ["Regular.ttf"])
        self.cli("check", self.manifest)
        self.font.write_bytes(b"broken")
        self.assertEqual(self.cli("check", self.manifest, status=1)["error"]["code"], "SOURCE_CHANGED")
        self.assertEqual(self.cli("inspect", self.font, status=1)["error"]["code"], "FONT_INVALID")

    def test_project_pin_covers_designspace_masters_and_license(self):
        master = self.src / "Regular.ufo"
        master.mkdir()
        (master / "metainfo.plist").write_bytes(b"one")
        design = self.src / "Test.designspace"
        design.write_text('<designspace format="4.1"><sources><source filename="Regular.ufo"/>'
                          '</sources></designspace>')
        report = self.cli("init", design, "--project", self.manifest, "--license", self.src / "OFL.txt", "--pin")
        self.assertEqual(set(report["project"]["pins"]), {"Test.designspace", "Regular.ufo", "OFL.txt"})
        (master / "metainfo.plist").write_bytes(b"two")
        self.assertEqual(self.cli("plan", self.manifest, status=1)["error"]["path"], "Regular.ufo")
        (master / "metainfo.plist").write_bytes(b"one")
        (self.src / "OFL.txt").write_bytes(b"new")
        self.assertEqual(self.cli("plan", self.manifest, status=1)["error"]["path"], "OFL.txt")
        del report["project"]["pins"]["Regular.ufo"]
        self.manifest.write_bytes(encode(report["project"]))
        self.assertEqual(self.cli("plan", self.manifest, status=1)["error"]["code"], "INPUT_SET_CHANGED")

    def test_replay_and_decoded_exports(self):
        self.project(web=["woff", "woff2"])
        self.assertEqual(self.cli("check", self.manifest, status=1)["error"]["code"], "ARTIFACTS_REQUIRED")
        first = self.cli("build", self.manifest, "--out", "a")
        again = self.cli("build", self.manifest, "--out", "b")
        archive = self.root / "a/fonts.zip"
        self.assertEqual(first["archive_sha256"], again["archive_sha256"])
        self.assertEqual(digest(archive.read_bytes()), first["archive_sha256"])
        with ZipFile(archive) as bundle:
            info = json.loads(bundle.read("build.json"))
            self.assertEqual(set(bundle.namelist()), {"Released.ttf", "Released.woff", "Released.woff2",
                                                       "LICENSE.txt", "build.json"})
            self.assertEqual(bundle.read("LICENSE.txt"), (self.src / "OFL.txt").read_bytes())
            for name, sha in info["members"].items():
                self.assertEqual(digest(bundle.read(name)), sha)
        self.assertEqual(self.cli("build", self.manifest, "--out", "a", status=1)["error"]["code"],
                         "OUTPUT_EXISTS")
        reports = self.cli("check", self.manifest, "--artifacts", "a", "--baseline", "b")["fonts"]
        self.assertEqual(len(reports), 3)
        self.assertTrue(all(r["comparison"]["ok"] and len(r["cases"]) == 2 for r in reports))
        self.cli("compare", self.font, "a/Released.woff2")
        shutil.copyfile(self.font, self.root / "a/Released.woff2")
        (self.root / "a/Released.woff").unlink()
        report = self.cli("check", self.manifest, "--artifacts", "a", status=1)
        self.assertEqual([i["code"] for f in report["fonts"] for i in f["issues"]],
                         ["FONT_MISSING", "FORMAT_MISMATCH"])

    def test_metadata_change_can_be_gated_separately(self):
        after = self.root / "After.ttf"
        with TTFont(self.font, recalcTimestamp=False) as candidate:
            candidate["head"].fontRevision += 0.5
            candidate.save(after)
        delta = self.cli("compare", self.font, after)
        self.assertEqual(delta["changed_tables"], ["head"])
        self.assertFalse(delta["byte_equal"])
        for policy, code in (("tables", "TABLES_CHANGED"), ("bytes", "BYTES_CHANGED")):
            self.assertEqual(self.cli("compare", self.font, after, "--match", policy, status=1)["code"], code)
        self.project()
        self.cli("check", self.manifest, "--match", "tables", status=2)

    def test_real_regressions_block_publication(self):
        p = self.project()
        p["checks"]["languages"] = ["uk"]
        self.manifest.write_bytes(encode(p))
        with TTFont(self.font) as f:
            for table in f["cmap"].tables:
                if table.isUnicode():
                    table.cmap.pop(ord("ґ"), None)
            for item in f["GSUB"].table.FeatureList.FeatureRecord:
                if item.FeatureTag == "zero":
                    item.Feature.LookupListIndex = []
            f["hmtx"].metrics["A"] = (601, 0)
            f.save(self.src / "changed.ttf")
        (self.src / "changed.ttf").replace(self.font)
        result = self.cli("build", self.manifest, "--out", "failed", status=1)
        self.assertFalse((self.root / "failed").exists())
        self.assertEqual({i["code"] for i in result["fonts"][0]["issues"]},
                         {"LANGUAGE_INCOMPLETE", "EXPECTED_CHANGE", "WIDTH_UNEXPECTED"})
        self.assertNotIn("B0B", str(result))

    def test_require_only_reviewed_additions(self):
        before = self.root / "Before.ttf"
        with TTFont(self.font) as f:
            for table in f["cmap"].tables:
                if table.isUnicode():
                    for c in "ҐґЇї":
                        table.cmap.pop(ord(c), None)
            f.save(before)
        self.cli("compare", before, self.font, "--expect-additions", "ҐґЇї")
        report = self.cli("compare", before, self.font, "--expect-additions", "ҐґA", status=1)
        self.assertEqual(report["code"], "ADDITIONS_MISMATCH")
        self.assertEqual(report["additions"]["missing"], ["U+0041"])
        self.assertEqual(report["additions"]["unexpected"], ["U+0407", "U+0457"])


    def test_project_rejects_misconfiguration(self):
        p = self.project()
        t = p["targets"][0]
        for change in ({"file": "../x.ttf"}, {"file": "X.TTF"}, {"variable": False}, {"license": "x"},
                       {"source": "/x.ttf"}, {"web": ["woff", "woff"]}, {"web": ["woff3"]},
                       {"checks": {"weight": True}}, {"checks": {"languages": ["cyrl"]}},
                       {"checks": {"cases": [p["checks"]["cases"][0]]}},
                       {"source": "Test.glyphs"}, {"source": "Test.ufo", "instance": "Test"},
                       {"source": "Test.ufo", "variable": True}):
            with self.subTest(change=change), self.assertRaises(Problem):
                validate({**p, "targets": [{**t, **change}]})
        with self.assertRaises(Problem):
            validate({**p, "targets": [t, {**t, "file": "released.ttf"}]})
        self.manifest.write_text('{"version":1,"version":1}', encoding="utf8")
        with self.assertRaisesRegex(Problem, "JSON_INVALID"):
            load(self.manifest)
        (self.src / "link.ttf").symlink_to(self.root / "private.ttf")
        with self.assertRaisesRegex(Problem, "PATH_ESCAPE"):
            inputs(self.src, {"targets": [{"source": "link.ttf"}]})

    def test_projects_load(self):
        examples = ROOT / "qa/projects"
        controls = json.loads((examples / "controls.json").read_text())
        self.assertEqual(set(controls), {"fira-code", "fira-variant", "jetbrains-mono", "roboto-mono"})
        for name, record in controls.items():
            p, _ = load(examples / (name + ".json"))
            self.assertEqual({file for t in p["targets"] for file in filenames(t)}, set(record["outputs"]))
            for t in p["targets"]:
                self.assertEqual(t["sha256"], record["inputs"][t["source"]])
            for rule in p.get("glyphs", {}).get("append", []):
                self.assertEqual(rule["sha256"], record["inputs"][rule["path"]])
