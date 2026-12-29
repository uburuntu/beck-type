"""Check the independent release gate without requiring external executables."""
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import uharfbuzz as hb

from families import signal, wayline
from families.pairwise import studies
from qa.release import (assets, audit_studies, check_mixture, difference, failures, mixer_assets,
                        study_templates, witnesses)
from toolkit.fonts import as_bytes, read_font, sha256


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

    def test_mixer_rejects_wrong_slot_and_missing_weights(self):
        with TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "fonts").mkdir()
            bank = {"Regular": {}, "Bold": {}}
            for style, row in bank.items():
                for i in range(16):
                    key = f"{i:04b}"
                    raw = (style + key).encode()
                    row[key] = f"fonts/plexmono-{style}-{key}-{sha256(raw)[:12]}.ttf"
                    (site / row[key]).write_bytes(raw)

            def load():
                page = "const data=" + json.dumps({"mixer": {"bank": bank}}) + ";"
                (site / "index.html").write_text(page)
                return mixer_assets(site)

            self.assertEqual(load()["1010"]["Bold"], b"Bold1010")
            bank["Bold"]["0101"] = bank["Regular"]["0101"]
            with self.assertRaisesRegex(ValueError, "plexmono-Bold-0101"):
                load()
            del bank["Bold"]
            with self.assertRaisesRegex(ValueError, "both weights"):
                load()

    def test_mixer_requires_installed_defaults(self):
        source = wayline.project.source_bytes("Regular")
        with read_font(source) as arrows, read_font(source) as marks:
            wayline.arrows.add_arrows(arrows)
            signal.marks.install(marks)
            arrows_only = as_bytes(arrows)
            reference = list(witnesses(source, arrows_only, as_bytes(marks)))
        check_mixture(source, "Regular", "0000", reference)
        # The table exists, but an opt-in ss06 is not an active arrow by default.
        with self.assertRaisesRegex(RuntimeError, "Regular 1000"):
            check_mixture(arrows_only, "Regular", "1000", reference)

    def test_studies_require_exact_slots_and_ordered_edits(self):
        specs = studies.metadata()

        def prepared(study, prefix, *, sources):
            raw = f"{study}/{prefix}".encode()
            writes = {key: [i] for i, key in enumerate(specs[study]["keys"][2:])}
            return raw, {"writes": writes}, None

        with TemporaryDirectory() as tmp, patch.object(studies, "prepare_template", prepared):
            site = Path(tmp)
            (site / "fonts").mkdir()
            for study, spec in specs.items():
                spec["features"] = dict.fromkeys(spec["keys"])
                bank = spec["bank"] = {}
                for prefix in studies.PREFIXES:
                    raw, program, _ = prepared(study, prefix, sources={})
                    path = f"fonts/adaptive-{study}-{prefix}-{sha256(raw)[:12]}.ttf"
                    (site / path).write_bytes(raw)
                    bank[prefix] = {"source": path, "program": program}

            def load():
                page = "const data=" + json.dumps({"studies": specs}) + ";"
                (site / "index.html").write_text(page)
                return list(study_templates(site))

            self.assertEqual(len(load()), 8)
            reading = specs["reading"]
            reading["features"] = dict.fromkeys(reversed(reading["keys"]))
            with self.assertRaisesRegex(ValueError, "profiles for reading"):
                load()
            reading["features"] = dict.fromkeys(reading["keys"])
            bank = specs["coding"]["bank"]
            original = bank["01"]["source"]
            bank["01"]["source"] = bank["10"]["source"]
            with self.assertRaisesRegex(ValueError, "adaptive-coding-01"):
                load()
            bank["01"]["source"] = original
            program = bank["11"]["program"]
            program["writes"] = dict(reversed(program["writes"].items()))
            with self.assertRaisesRegex(ValueError, "program mismatch for adaptive-coding-11"):
                load()
            del bank["11"]
            with self.assertRaisesRegex(ValueError, "profiles for coding"):
                load()

    def test_study_spacing_regression_is_not_its_own_baseline(self):
        # Give each axis instance a unique inherited failure. Extra spacing
        # introduces a new finding even in the tracked shaping reference.
        def templates(folder):
            for study, spec in studies.metadata().items():
                for prefix in studies.PREFIXES:
                    data = f"{study}-{prefix}".encode()
                    program = {"writes": dict.fromkeys(spec["keys"][2:])}
                    yield study, prefix, spec, data, program, hb.Font(hb.Face(data))

        def scan(folder, files, target):
            study, prefix = files["Regular.ttf"].decode().split("-")
            if study == "reading":
                return Counter([prefix[0]] + (["spacing"] if prefix[1] == "1" else []))
            return Counter([prefix])

        with (patch("qa.release.study_templates", templates), patch("qa.release.scan", scan),
              patch("qa.release.instance", lambda data, *args: data), patch.object(studies, "verify")):
            results = dict(audit_studies(Path(), Path(), Path()))
        self.assertEqual(len(results), 16)
        for name, row in results.items():
            tracked = name.startswith(("adaptive-reading-01-", "adaptive-reading-11-"))
            self.assertEqual(row, {"shared_messages": 1, "new": ["spacing"] if tracked else []}, name)
