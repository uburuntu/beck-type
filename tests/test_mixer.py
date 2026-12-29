"""Composition must change actual text in the exported file, in either selection order."""
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import uharfbuzz as hb

from families import pairwise, wayline
from families.pairwise import mono
from families.requirements import select
from toolkit.fonts import ROOT, Fault, as_bytes, read_font, shape
from toolkit.mixer import Mixer, Package
from toolkit.outputs import Outputs


class MixerTests(unittest.TestCase):
    def test_canonical_order_and_duplicate_errors(self):
        expected = mono.plan(mono.recipe("Regular", mono.IDS))
        for ordering in permutations(mono.IDS):
            self.assertEqual(mono.plan(mono.recipe("Regular", ordering)), expected)
        self.assertEqual(list(expected["contracts"]), list(mono.IDS))
        self.assertEqual(expected["id"], "1111")
        p = mono.recipe("Regular", mono.IDS)
        for edited, code in [
            (dict(p, style="Light"), "STYLES"), (dict(p, base="inter"), "FEATURE_BASE"),
            (dict(p, features=[{}, "status"]), "UNKNOWN_FEATURE"),
            (dict(p, features=["signal.sparks"] * 2), "DUPLICATE_FEATURE"),
            (dict(p, features="signal.status"), "FEATURE_LIST"),
            (dict(p, text="private"), "PROFILE_SHAPE"), (dict(p, version=2.0), "PROFILE_VERSION"),
        ]:
            with self.subTest(code=code), self.assertRaisesRegex(Fault, code):
                pairwise.build(edited, Outputs("unused"))

    def test_conflicts_fail_before_install(self):
        calls = []
        def hook(*args):
            calls.append(args)
        first = Package(1, select("wayline.arrows"), hook)
        other = Package(1, {"another.feature": next(iter(first.probes.values()))}, hook)
        with self.assertRaisesRegex(Fault, "DUPLICATE_FEATURE"):
            Mixer(first, first, cell=600)
        mixer = Mixer(first, other, cell=600)
        with self.assertRaisesRegex(Fault, "TAG_CONFLICT") as exc:
            mixer.resolve(["another.feature", "wayline.arrows"])
        self.assertEqual(exc.exception.detail["tag"], "ss06")
        source = wayline.project.source_bytes("Regular")
        with self.assertRaisesRegex(Fault, "FEATURE_CELL"):
            Mixer(first, cell=500).compose(source, ["wayline.arrows"])
        with self.assertRaisesRegex(Fault, "FEATURE_CONFLICT"):
            mixer.compose(as_bytes(mono.MIXER.compose(source, ["wayline.arrows"])), ["another.feature"])
        with self.assertRaisesRegex(Fault, "OCCUPIED_DEFAULT"):
            mixer.compose(as_bytes(mono.MIXER.compose(source, ["signal.bars"], defaults=True)),
                          ["wayline.arrows"], defaults=True)
        self.assertEqual(calls, [])

    def test_static_install_preserves_default_and_toggles_independently(self):
        raw = mono.SOURCE.source_bytes("Regular")
        text = "a-->[1357975310] (+) [#######---]"
        original = shape(hb.Font(hb.Face(raw)), text)
        font = mono.MIXER.compose(raw, mono.IDS)
        mixed = hb.Font(hb.Face(as_bytes(font)))
        self.assertEqual(shape(mixed, text), original)
        for key, (tag, *_) in mono.MIXER.probes.items():
            changed = shape(mixed, text, {tag: True})
            self.assertNotEqual(changed, original)
            self.assertEqual({i: g[0] for i, g in enumerate(changed) if g != original[i]},
                             mono.substitutions(font, text, [key]))
            self.assertEqual([g[1:] for g in changed], [g[1:] for g in original])

    def test_binary_identity_and_decoded_web_font_for_both_weights(self):
        for style in mono.STYLES:
            first, second = Outputs("."), Outputs(".")
            profile = mono.recipe(style, mono.IDS)
            info = pairwise.build(profile, first)
            pairwise.build(mono.recipe(style, reversed(mono.IDS)), second)
            self.assertEqual(first.files, second.files)
            stem = info["stem"]
            self.assertEqual(json.loads(first.files[Path(stem + ".json")]), profile)
            self.assertEqual(first.files[Path("plexmono-OFL.txt")], mono.license_data())
            data = first.files[Path(stem + ".ttf")]
            self.assertEqual(read_font(data)["name"].getBestFamilyName(), "Beck Pairwise M1111")
            with self.assertRaisesRegex(Fault, "MIX_DEFAULT"):
                off = mono.plan(mono.recipe(style, []))
                off["family"] = info["family"]
                mono.verify(data, mono.SOURCE.source_bytes(style), off)

    def test_real_cli_rejects_unsupported_and_rebuilds_saved_mix(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "artifacts"
            def run(*args, success=True):
                cmd = [sys.executable, ROOT / "becktype.py", *args, "--out", out]
                result = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0 if success else 1, result.stdout)
                return json.loads(result.stdout)
            for params, code in [(("typo",), "UNKNOWN_FEATURE"),
                                 (("signal.bars", "--weight", "100"), "WEIGHT_UNAVAILABLE"),
                                 (("wayline.arrows", "--family", "signal"), "MIX_UNSUPPORTED")]:
                self.assertEqual(run("mix", *params, success=False)["error"]["code"], code)
                self.assertFalse(out.exists())
            a = run("mix", "signal.status", "wayline.arrows", "--weight", "700")
            self.assertEqual(a["stem"], "BeckPairwiseM1001-Bold")
            b = run("build", "--profile", out / (a["stem"] + ".json"))
            self.assertEqual(a, b)
