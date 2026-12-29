"""Check the independent release gate without requiring external executables."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from qa.release import assets, failures, difference
from toolkit.fonts import sha256


class ReleaseTests(unittest.TestCase):
    def report(self, *messages, subject="Regular.ttf", status="FAIL"):
        items = [dict(severity=status, code="ascent", message=m) for m in messages]
        return {"summary": {"PASS": 1, status: len(items)},
                "results": {subject: {"metrics": [dict(check_id="bounds", subresults=items)]}}}

    def test_match_by_subject_and_evidence(self):
        source = failures(self.report("one\ntwo"))
        self.assertFalse(difference(source, failures(self.report("two\none")))["new"])
        for changed in (self.report("one\nthree"), self.report("one\ntwo", subject="Bold.ttf"),
                        self.report("one\ntwo", "one\ntwo")):
            self.assertEqual(len(difference(source, failures(changed))["new"]), 1)
        self.assertFalse(difference(source, failures(self.report()))["new"])

    def test_tool_errors_never_become_baselines(self):
        for broken in (self.report("panic", status="ERROR"), self.report("abort", status="FATAL"),
                       {"summary": {}, "results": {}}):
            with self.assertRaises(RuntimeError):
                failures(broken)

    def test_stale_downloads_do_not_count(self):
        with TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "fonts").mkdir()
            (site / "fonts/stem-0123456789ab.ttf").write_bytes(b"stale")
            actual = "fonts/stem-" + sha256(b"today")[:12] + ".ttf"
            (site / "index.html").write_text(f'"{actual}"')
            (site / actual).write_bytes(b"today")
            self.assertEqual(assets(site, ["stem"]), {"stem": b"today"})
            (site / actual).write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "digest"):
                assets(site, ["stem"])
