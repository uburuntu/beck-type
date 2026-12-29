"""Exercise the public adapter commands with real profiles and source fonts."""
from contextlib import chdir, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from families import collection, pairwise
from toolkit.adapters import SourceAdapter
from toolkit.cli import main
from toolkit.fonts import ROOT, read_font, sha256


EXAMPLES = ROOT / "examples"
READER = EXAMPLES / "reader.json"


class MigrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def cli(self, *args, error=None):
        argv = ["becktype.py", *map(str, args)]
        with chdir(self.folder), patch.object(sys, "argv", argv), redirect_stdout(StringIO()) as stdout:
            status = main(collection)
        self.assertEqual(status, int(error is not None), stdout.getvalue())
        report = json.loads(stdout.getvalue())
        self.assertIs(report["ok"], error is None)
        if error:
            self.assertEqual(report["error"]["code"], error)
            return report["error"]
        return report

    def test_portable_documents_and_pins(self):
        report = self.cli("adapters", "--out", "docs")
        self.assertEqual(set(report["adapters"]), {"inter", "ss3", "inter10", "reading", "coding"})
        for item in report["files"]:
            path = self.folder / item["path"]
            data = path.read_bytes()
            self.assertEqual(sha256(data), item["sha256"])
            adapter = SourceAdapter.from_dict(json.loads(data))
            self.assertEqual(adapter.to_dict(), report["adapters"][path.stem])
            self.assertEqual(path.stem, adapter.id)
        self.assertEqual({p.stem for p in (self.folder / "docs").glob("*.json")}, set(report["adapters"]))
        (self.folder / "roman.ttf").write_bytes(b"changed")
        with patch.object(pairwise, "vendor", return_value=self.folder):
            self.cli("adapters", "--out", "bad", error="SOURCE_CHANGED")
        self.assertFalse((self.folder / "bad").exists())

    def test_preview_and_round_trip_glyphs(self):
        source = json.loads(READER.read_bytes())
        path = self.folder / "profile.json"
        original = json.dumps(source, sort_keys=True).encode()
        path.write_bytes(original)
        preview = self.cli("migrate", "--profile", path, "--to", "ss3")
        self.assertEqual(list(self.folder.iterdir()), [path])
        self.assertEqual(preview["preserved"], sorted(source["choices"]))
        self.assertTrue(preview["before"]["tags"]["cv05"])
        self.assertFalse(preview["after"]["tags"]["cv04"])
        self.assertFalse(preview["changes"]["tailed_l"]["after"]["active"])
        self.cli("migrate", "--profile", path, "--to", "ss3", "--out", ".", error="MIGRATION_OVERWRITE")
        current = path
        for target, names in (("ss3", ["uniA7AE", "l", "a", "zero.0s"]),
                              ("inter", ["I.1", "l.ss02", "a", "zero.slash"])):
            report = self.cli("migrate", "--profile", current, "--to", target, "--out", target)
            current = self.folder / target / "profile.json"
            self.assertEqual(json.loads(current.read_bytes()), dict(source, base=target))
            self.assertEqual(report["profile"], json.loads(current.read_bytes()))
            self.cli("build", "--profile", current, "--out", target)
            for ext in ("ttf", "woff2"):
                font, = current.parent.glob("*." + ext)
                cmap = read_font(font.read_bytes()).getBestCmap()
                self.assertEqual([cmap[ord(c)] for c in "Ila0"], names)
        self.assertEqual(path.read_bytes(), original)

    def test_reading_and_coding_share_only_zero(self):
        extended = json.loads((EXAMPLES / "extended.json").read_bytes())
        upgrade = pairwise.migrate(extended, "reading")
        self.assertEqual(upgrade["defaults"], dict(display_size=False, open_spacing=False))
        self.assertEqual(pairwise.migrate(upgrade["profile"], "inter10")["profile"], extended)
        reading = upgrade["profile"]
        for slash in (True, False):
            reading["choices"] = dict.fromkeys(reading["choices"], False)
            reading["choices"]["slashed_zero"] = slash
            report = pairwise.migrate(reading, "coding")
            self.assertEqual(report["preserved"], ["slashed_zero"])
            self.assertEqual(report["after"]["axes"], {"wght": 400, "wdth": 100})
            self.assertIs(report["after"]["tags"]["ss02"], not slash)
            self.assertIsNone(report["contextual"]["rn"]["after"])
            self.assertEqual(pairwise.migrate(report["profile"], "reading")["profile"], reading)

    def test_refuse_loss_and_invalid_commands_without_output(self):
        for name, target, missing in [("adaptive-reading", "inter10", ["open_spacing"]),
                                      ("adaptive-coding", "reading", ["alternate_quotes", "heavier"]),
                                      ("mixer", "inter", None)]:
            err = self.cli("migrate", "--profile", EXAMPLES / (name + ".json"), "--to", target,
                           "--out", "out", error="MIGRATION_UNSUPPORTED")
            self.assertEqual(err.get("unsupported"), missing)
        self.cli("migrate", "--profile", READER, "--to", "unknown", "--out", "out", error="UNKNOWN_ADAPTER")
        self.cli("migrate", "--profile", READER, "--out", "out", error="MIGRATION_USAGE")
        self.cli("build", "--to", "ss3", "--out", "out", error="TARGET_UNUSED")
        self.assertEqual(list(self.folder.iterdir()), [])
