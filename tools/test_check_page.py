"""Run with the same optional browser environment as check_page.py."""

import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from check_page import ORIGIN, PUBLIC, check, snapshot, sync_playwright


class PageTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in PUBLIC:
            (self.root / name).touch()
        (self.root / "page").mkdir()

    def kit(self, *names):
        report = {"preview_sha256": dict.fromkeys(names, "0" * 64)}
        (self.root / "report.json").write_text(json.dumps(report))
        return snapshot(self.root)

    def test_private_files_and_links(self):
        (self.root / "base.ttf").touch()
        (self.root / "page/ok.css").touch()
        (self.root / "alias").symlink_to("page")
        (self.root / "page/f.css").symlink_to("../font.css")
        for name in ["../a", "/a", "page//a", "base.ttf", "page/f.css", "alias/ok.css"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.kit(name)
        (self.root / "font.css").unlink()
        (self.root / "font.css").symlink_to("base.ttf")
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.kit()

    def test_initial_requests(self):
        entry = self.root / "index.html"
        entry.write_text('<link rel="stylesheet" href="page/new.css?v=2"><p>Sample</p>')
        (self.root / "page/new.css").write_text("body {color: green}")
        with (
            sync_playwright() as pw,
            pw.chromium.launch(executable_path=os.getenv("GLYPHRY_CHROMIUM")) as browser,
        ):
            good = check(browser, self.kit("page/new.css"), 1440, 900, False)
            self.assertEqual(good["loaded"], ["index.html", "page/new.css"])
            self.assertEqual(good["errors"] + good["blocked"], [])
            with entry.open("a") as fp:
                fp.write('<img src="https://offsite.invalid/a.svg">')
                fp.write('<script src="missing.js"></script>')
                fp.write('<script>new WebSocket("wss://offsite.invalid/")</script>')
                fp.write('<script>throw Error("oops")</script>')
            bad = check(browser, self.kit(), 390, 844, True)
            self.assertCountEqual(
                bad["blocked"],
                [
                    ORIGIN + "page/new.css?v=2",
                    ORIGIN + "missing.js",
                    "https://offsite.invalid/a.svg",
                    "wss://offsite.invalid/",
                ],
            )
            self.assertIn("oops", str(bad["errors"]))


if __name__ == "__main__":
    unittest.main()
