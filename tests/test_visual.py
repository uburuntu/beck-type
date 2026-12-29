"""Visual release checks with real geometry, metric and substitution controls."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from families import wayline
from qa import visual
from toolkit.fonts import as_bytes, read_font, sha256


class VisualTests(unittest.TestCase):
    def test_drawings_metrics_and_metadata(self):
        raw = wayline.project.source_bytes("Regular")
        with read_font(raw) as font:
            # The same text measured without the feature must expose its absence.
            wayline.arrows.add_arrows(font)
            original = as_bytes(font)
            sample = visual.measure(original, "-->", {"ss06": True})
            plain = visual.measure(original, "-->", {})
            self.assertIn("glyph 2 · outline", visual.changes(plain, sample))
            font["name"].setName("Without effect", 1, 3, 1, 1033)
            self.assertEqual(sample, visual.measure(as_bytes(font), "-->", {"ss06": True}))
            name = wayline.arrows.RIGHT
            points = font["glyf"][name].coordinates
            x, y = points[0]
            points[0] = (x - 1, y)
            changed = visual.measure(as_bytes(font), "-->", {"ss06": True})
            self.assertEqual(visual.changes(sample, changed), ["glyph 2 · outline"])
            width, bearing = font["hmtx"][name]
            font["hmtx"][name] = (width + 1, bearing)
            shifted = visual.measure(as_bytes(font), "-->", {"ss06": True})
            self.assertEqual(visual.changes(changed, shifted), ["glyph 2 · x advance 600 → 601"])
            self.assertEqual(visual.measure(as_bytes(font), "-->", {}), plain)

    def test_active_assets_only_and_exact_repro(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            family = root / "pairwise"
            (family / "fonts").mkdir(parents=True)
            raw = wayline.project.source_bytes("Regular")
            # A valid but different font in this slot should fail the drawing check.
            name = f"fonts/inter-0000-{sha256(raw)[:12]}.ttf"
            (family / name).write_bytes(raw)
            (family / "fonts/inter-0000-abcdef123456.ttf").write_bytes(b"stale")
            data = {"bank": {"inter": {"0000": name}}}
            (family / "index.html").write_text("const data=" + json.dumps(data) + ";")
            with redirect_stdout(io.StringIO()):
                code = visual.main(["--site", tmp, "--out", tmp, "--case", "inter-0000"])
            self.assertEqual(code, 1)
            diff = json.loads((root / "changes.json").read_text())
            self.assertEqual(diff["errors"], ["inter-0000"])
            self.assertEqual(diff["sha256"]["inter-0000"], sha256(raw))
            proof = (root / "index.html").read_text()
            self.assertIn("qa/visual.py --case inter-0000", proof)
            self.assertIn("Overlay", proof)
            self.assertNotIn("<script", proof)

    def test_candidate_and_approved_review_are_separate(self):
        base = visual.load(visual.BASELINE)
        self.assertEqual(set(base["samples"]), set(visual.CASES))
        candidate = deepcopy(base)
        original = candidate["samples"]["ss3-1111"]
        original["line"][1] += 1
        changed = candidate["samples"]
        self.assertEqual(visual.compare(changed, base)["ss3-1111"]["state"], "unexpected")
        self.assertEqual(visual.compare(changed, candidate, base)["ss3-1111"]["state"], "unexpected")
        candidate["reason"] = "Correct the descent for this weight"
        review = visual.compare(changed, candidate, base)
        self.assertEqual(review["ss3-1111"]["state"], "review")
        self.assertEqual(review["ss3-0000"]["state"], "match")
        self.assertEqual(json.loads(visual.baseline_bytes(changed, candidate["reason"])), candidate)
        del changed["ss3-1111"]
        self.assertEqual(visual.compare(changed, base)["ss3-1111"]["state"], "unexpected")

    def test_proposing_does_not_accept(self):
        before = visual.BASELINE.read_bytes()
        candidate = visual.load(visual.BASELINE)["samples"]
        candidate["inter-1111"]["text"] = "<script>unsafe()</script>"
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), patch.object(
                visual, "capture", return_value=(candidate, {})):
            args = ["--out", tmp]
            self.assertEqual(visual.main([*args, "--propose", "New label"]), 1)
            proposed = Path(tmp) / "proposal.json"
            self.assertEqual(visual.BASELINE.read_bytes(), before)
            self.assertEqual(visual.load(proposed)["samples"], candidate)
            previous = str(visual.BASELINE)
            reason = visual.load(proposed)["reason"]
            with patch.object(visual, "BASELINE", proposed):
                proposed.write_bytes(visual.baseline_bytes(candidate, json.loads(before)["reason"]))
                self.assertEqual(visual.main([*args, "--previous", previous]), 1)
                report = json.loads((Path(tmp) / "changes.json").read_bytes())
                self.assertIn("BASELINE_REASON_REQUIRED", report["errors"])
                proposed.write_bytes(visual.baseline_bytes(candidate, reason))
                self.assertEqual(visual.main([*args, "--previous", previous]), 0)
            proof = (Path(tmp) / "index.html").read_text()
            self.assertIn("&lt;script&gt;", proof)
            self.assertNotIn("<script>", proof)
