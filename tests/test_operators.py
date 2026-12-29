"""Offline checks of the independent operator probes, no prebuilt files needed."""
from contextlib import redirect_stderr
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from families.wayline.arrows import add_arrows
from qa.probes import upstream, wire
from toolkit.fonts import ROOT, as_bytes, read_font


class OperatorProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf"
        with read_font(source.read_bytes()) as font:
            add_arrows(font)
            cls.raw = as_bytes(font)

    def test_generator_and_matching(self):
        lines = wire.corpus()
        self.assertEqual((len(lines), len(set(lines))), (5_000, 4_944))
        result = wire.verify(self.raw, "regular", 600, lines)
        self.assertEqual(result, {"cell": 600, "matching": 164, "controls": 4_836})

    def test_crossed_width_and_unexpected_match_are_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "SUBSTITUTION"):
            wire.verify(self.raw, "wrong width", 500, ["x --> y"])
        with self.assertRaisesRegex(ValueError, "expected changes"):
            upstream.compare(self.raw, "unexpected match", ["-->", "->"], ("ss06",), [])

    def test_reject_incomplete_weights(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            with self.assertRaises(FileNotFoundError):
                list(wire.builds(folder))
            for style in wire.STYLES:
                (folder / f"BeckWayline-{style}.ttf").touch()
            self.assertEqual(len(list(wire.builds(folder))), 2)
            (folder / "BeckWaylineNarrow-Regular.ttf").touch()
            with self.assertRaises(FileNotFoundError):
                list(wire.builds(folder))

    def test_require_network_opt_in_and_reject_changed_sources(self):
        with patch.object(upstream.subprocess, "check_output", return_value=b"changed") as curl:
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                upstream.main([])
            curl.assert_not_called()
            for key in upstream.SOURCES:
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "digest mismatch"):
                    upstream.fetch(key)
