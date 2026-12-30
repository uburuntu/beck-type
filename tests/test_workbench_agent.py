"""Exercise the portable Node runner from an empty directory, without a browser."""
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from toolkit.fonts import ROOT, read_font, sha256
from toolkit.outputs import archive
from toolkit.workbench import presets, runner


@unittest.skipUnless(shutil.which("node"), "The headless workbench needs Node.js 18+")
class AgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = runner()

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "beck.cjs").write_bytes(self.program)

    def command(self, *args, error=None):
        result = subprocess.run(["node", "beck.cjs", *args], cwd=self.root, text=True,
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, int(error is not None), (result.stdout + result.stderr)[:500])
        report = json.loads(result.stdout)
        self.assertEqual(report["ok"], error is None)
        if error:
            self.assertEqual(report["error"]["code"], error)
            self.assertTrue(report["error"]["message"])
        return report

    def build(self, source, dest, *args):
        result = self.command("build", "--from", source, "--out", dest, *args)
        files = {}
        for item in result["files"]:
            path = self.root / item["path"]
            self.assertEqual(path.parent, self.root / dest)
            raw = path.read_bytes()
            self.assertEqual(len(raw), item["bytes"])
            self.assertEqual(sha256(raw), item["sha256"])
            files[path.name] = raw
        stem = result["name"].replace(" ", "")
        kit = files.pop(stem + ".zip")
        self.assertEqual(set(files), {"README.txt", "OFL.txt", "proof.html", stem + ".beck",
                                      stem + "-Regular.ttf", stem + "-Regular.woff2"})
        self.assertEqual(files["OFL.txt"], (ROOT / "vendor/plexmono/OFL.txt").read_bytes())
        self.assertEqual(kit, archive(files, stored=True))
        with ZipFile(BytesIO(kit)) as z:
            self.assertIsNone(z.testzip())
        project = json.loads(files[stem + ".beck"])
        self.assertEqual(list(project["edits"]), result["edited"])
        for ext in ("ttf", "woff2"):
            with read_font(files[stem + "-Regular." + ext]) as font:
                self.assertEqual(font["name"].getBestFamilyName(), result["name"])
                for char, edit in project["edits"].items():
                    name = font.getBestCmap()[ord(char)]
                    coords = font["glyf"][name].getCoordinates(font["glyf"])[0]
                    self.assertEqual(list(map(list, coords)), edit["points"])
                    self.assertEqual(font["hmtx"][name][0], 600)
                self.assertEqual(font.getBestCmap()[ord("O")], "O")
        return project, kit

    def test_presets_and_discovery(self):
        self.assertEqual(runner(), self.program)
        info = self.command("list")
        self.assertEqual(info["briefs"], ["tide"])
        self.assertEqual(len(info["glyphs"]), 95)
        self.assertEqual(set(info["alternates"]), set("ag0ß"))
        self.assertEqual({row["id"] for row in info["presets"]}, {"original", *presets()})
        for slug, preset in presets().items():
            with self.subTest(slug=slug):
                project, _ = self.build(slug, slug)
                self.assertEqual(project, preset["project"])
                char = preset["focus"]
                view = self.command("inspect", char, "--from", slug)
                self.assertEqual(view["variant"], project["edits"][char]["variant"])
                self.assertEqual([[p["x"], p["y"]] for p in view["points"]], project["edits"][char]["points"])

    def test_edit_and_replay(self):
        view = self.command("inspect", "g", "--variant", "g=1")
        self.assertEqual(view["points"][0], dict(index=0, x=505, y=17, onCurve=True))
        project, kit = self.build("original", "draft", "--name", "Field Book",
                                  "--variant", "g=1", "--point", "g:0=495,17",
                                  "--point", "g:1=495,-90", "--variant", "a=1")
        self.assertEqual(project["edits"]["g"]["points"][:2], [[495, 17], [495, -90]])
        self.assertEqual(project["edits"]["a"]["variant"], 1)
        path = "draft/FieldBook.beck"
        self.assertEqual(self.build(path, "replay"), (project, kit))
        reset = self.command("inspect", "g", "--from", path, "--variant", "g=0")
        self.assertEqual(reset["edited"], ["a"])
        self.assertEqual(reset["variant"], 0)

    def test_reject_invalid_input_before_writes(self):
        project = {**presets()["survey-pike"]["project"], "source": "mismatched"}
        (self.root / "wrong.beck").write_text(json.dumps(project))
        (self.root / "bad.beck").write_text("invalid JSON")
        for code, args in [
            ("USAGE", ["--from", "original", "--bad", "flag"]),
            ("UNKNOWN_SOURCE", ["--from", "missing"]),
            ("UNKNOWN_BRIEF", ["--from", "original", "--brief", "__proto__"]),
            ("PROJECT_READ", ["--from", "missing.beck"]),
            ("INVALID_PROJECT", ["--from", "bad.beck"]),
            ("INVALID_PROJECT", ["--from", "wrong.beck"]),
            ("INVALID_PROJECT", ["--from", "original", "--name", "Plex"]),
            ("UNKNOWN_GLYPH", ["--from", "original", "--variant", "ü=1"]),
            ("UNKNOWN_VARIANT", ["--from", "original", "--variant", "a=2"]),
            ("UNKNOWN_POINT", ["--from", "original", "--point", "g:850=35,45"]),
            ("INVALID_PROJECT", ["--from", "original", "--point", "g:0=603,50"]),
        ]:
            with self.subTest(args=args):
                self.command("build", "--out", "output", *args, error=code)
                self.assertFalse((self.root / "output").exists())
        self.command("build", "--from", "original", error="USAGE")

    def test_collision_preserves_existing_kit(self):
        folder = self.root / "used"
        folder.mkdir()
        path = folder / "SurveyPike.zip"
        path.write_bytes(b"Keep this")
        self.command("build", "--from", "survey-pike", "--out", "used", error="OUTPUT_EXISTS")
        self.assertEqual(path.read_bytes(), b"Keep this")
        self.assertEqual(list(folder.iterdir()), [path])
