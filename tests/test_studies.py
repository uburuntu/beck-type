"""Adaptive profiles stay portable across the browser compiler and static CLI."""
from itertools import product
import json
from pathlib import Path
import unittest

import uharfbuzz as hb

from families.pairwise import studies
from toolkit.fonts import ROOT, Fault, read_font, shape
from toolkit.instances import instance
from toolkit.outputs import Outputs


SAMPLES = {"reading": "Ila013469G", "coding": "0'*"}


def example(study):
    return json.loads((ROOT / f"examples/adaptive-{study}.json").read_bytes())


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sources = {}
        cls.templates = {(study, prefix): studies.prepare_template(study, prefix, sources=sources)
                         for study in SAMPLES for prefix in studies.PREFIXES}

    def test_every_switch_and_profile(self):
        # Check actual files for all 4,128 profiles. The two design axes can
        # change the ink without changing glyph indices or advance widths.
        pairs = 0
        for study, sample in SAMPLES.items():
            spec = studies.metadata()[study]
            proofs = {}
            for prefix in studies.PREFIXES:
                data, program, reference = self.templates[study, prefix]
                keys = list(program["writes"])
                self.assertEqual(keys, spec["keys"][2:])
                font = read_font(data)
                shapes = {}
                for flags in product((False, True), repeat=len(keys)):
                    bits = prefix + "".join(str(int(b)) for b in flags)
                    settings = dict(zip(keys, flags))
                    raw = instance(data, program, settings)
                    actual = shape(hb.Font(hb.Face(raw)), sample)
                    tags = {tag: settings[key] == enabled
                            for key, (tag, enabled, _) in spec["forms"].items()}
                    self.assertEqual(actual, shape(reference, sample, tags), bits)
                    self.assertEqual([r[1] for r in actual], list(range(len(sample))))
                    for gid, *_ in actual:
                        self.assertTrue(gid)
                        if gid not in shapes:
                            outline = font["glyf"][font.getGlyphName(gid)]
                            shapes[gid] = tuple(outline.getCoordinates(font["glyf"])[0])
                    proofs[bits] = [(shapes[gid], advance) for gid, _, advance, *_ in actual]
            for bits, proof in proofs.items():
                for i, flag in enumerate(bits):
                    if flag == "1":
                        continue
                    other = bits[:i] + "1" + bits[i+1:]
                    self.assertNotEqual(proof, proofs[other], (study, bits, other))
                    if i >= 2:
                        # Kerning may also move a neighbor (e.g. 69). Only
                        # one outline should change in the witness string.
                        ink = [j for j, (a, b) in enumerate(zip(proof, proofs[other])) if a[0] != b[0]]
                        self.assertEqual(ink, [i - 2], (study, bits, other))
                    pairs += 1
        self.assertEqual(pairs, 24656)

    def test_optical_r_and_spacing(self):
        for size, retreat in [("0", 85), ("1", 78)]:
            plain = read_font(self.templates["reading", size + "0"][0])
            open_ = read_font(self.templates["reading", size + "1"][0])
            self.assertEqual(plain.getTableData("glyf"), open_.getTableData("glyf"))
            self.assertEqual(plain.getTableData("GPOS"), open_.getTableData("GPOS"))
            classes = plain["GDEF"].table.GlyphClassDef.classDefs
            for name, (width, lsb) in plain["hmtx"].metrics.items():
                delta = 51 if width and classes.get(name) != 3 else 0
                self.assertEqual(open_["hmtx"][name], (width + delta, lsb), name)
            self.assertEqual(open_["hhea"].advanceWidthMax, plain["hhea"].advanceWidthMax + 51)
            average = open_["OS/2"].xAvgCharWidth
            self.assertEqual(average, open_["OS/2"].recalcAvgCharWidth(open_))
            for f in (plain, open_):
                self.assertEqual(f["glyf"]["r"].xMax - f["glyf"]["r.pairwise"].xMax, retreat)
                self.assertEqual(f["hmtx"]["r"], f["hmtx"]["r.pairwise"])

    def test_code_metrics_and_inverse_zero(self):
        for prefix in studies.PREFIXES:
            data, program, _ = self.templates["coding", prefix]
            settings = dict.fromkeys(program["writes"], False)
            for slash, expected in [(False, "zero.ss02"), (True, "zero")]:
                font = read_font(instance(data, program, dict(settings, slashed_zero=slash)))
                cmap = font.getBestCmap()
                self.assertEqual(cmap[48], expected)
                self.assertEqual(font["OS/2"].usWeightClass, 550 if prefix[0] == "1" else 400)
                self.assertEqual({font["hmtx"][cmap[c]][0] for c in range(32, 127)},
                                 {560 if prefix[1] == "1" else 500})

    def test_profile_rebuild_names_and_licenses(self):
        for study in SAMPLES:
            saved = example(study)
            profile = dict(saved, choices=dict(reversed(saved["choices"].items())))
            out = Outputs("unused")
            info = studies.build(profile, out)
            data, program, _ = self.templates[study, info["id"][:2]]
            stem = info["family"].replace(" ", "")
            expected = instance(data, program, {k: profile["choices"][k] for k in program["writes"]})
            self.assertEqual(out.files[Path(stem + ".ttf")], expected)
            for suffix in (".ttf", ".woff2"):
                with read_font(out.files[Path(stem + suffix)]) as font:
                    self.assertNotIn("fvar", font)
                    for name in (1, 3, 4, 6):
                        self.assertIn(info["id"], font["name"].getDebugName(name))
            self.assertEqual(out.files[Path(profile["base"] + "-OFL.txt")],
                             (ROOT / "vendor" / profile["base"] / "OFL.txt").read_bytes())
            settings = json.loads(out.files[Path(stem + ".json")])
            self.assertEqual(settings, saved)
            self.assertEqual(list(settings["choices"]), list(saved["choices"]))

    def test_invalid_and_crossed_profiles(self):
        reading, coding = example("reading"), example("coding")
        for change, code in [({"version": 4.0}, "PROFILE_VERSION"), ({"base": "ss3"}, "FEATURE_BASE"),
                             ({"text": "private"}, "PROFILE_SHAPE"), ({"base": "inconsolata"}, "CHOICES"),
                             ({"choices": coding["choices"]}, "CHOICES"),
                             ({"choices": dict(reading["choices"], open_spacing=0)}, "EXPECTED_BOOLEAN")]:
            out = Outputs("unused")
            with self.assertRaisesRegex(Fault, code):
                studies.build(dict(reading, **change), out)
            self.assertFalse(out.files)
