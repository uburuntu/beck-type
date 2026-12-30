"""Release metadata must follow the source-specific interpretation of each choice."""
import json
import unittest

import uharfbuzz as hb

from families.pairwise import adapters, build, mono, plan
from families.pairwise.release import describe
from toolkit.fonts import ROOT, Fault, as_bytes, pinned, read_font, shape
from toolkit.outputs import Outputs


def example(name):
    return json.loads((ROOT / "examples" / f"{name}.json").read_bytes())


class PairwiseReleaseTests(unittest.TestCase):
    def test_catalog_order_source_and_license(self):
        for name, key in (("reader", "inter"), ("reader", "ss3"), ("extended", "inter10"),
                          ("adaptive-reading", "reading"), ("adaptive-coding", "coding")):
            with self.subTest(adapter=key):
                profile = example(name)
                if key == "ss3":
                    profile["base"] = key
                shuffled = dict(profile, choices=dict(reversed(profile["choices"].items())))
                recipe = describe(shuffled)
                self.assertEqual(json.dumps(recipe), json.dumps(describe(profile)))
                self.assertEqual(recipe["profile"], profile)
                adapter = adapters.checked(key)
                self.assertEqual(recipe["adapter"], adapter.to_dict())
                self.assertEqual([r["id"] for r in recipe["features"]], [*adapter.bindings, *adapter.contextual])
                source, = recipe["sources"]
                self.assertEqual(source["sha256"], plan(profile)["source_sha256"])
                adapter.check_source(ROOT / source["path"])
                license_data = pinned(ROOT / source["license"], source["license_sha256"])
                self.assertIn(b"SIL OPEN FONT LICENSE", license_data)
                with read_font((ROOT / source["path"]).read_bytes()) as font:
                    for row in recipe["features"]:
                        for text in (row["sample"], row["control"]):
                            self.assertTrue(text)
                            self.assertTrue(all(ord(ch) in font.getBestCmap() for ch in text))

    def test_source_switches_do_not_become_output_switches(self):
        def row(profile, key):
            return next(r for r in describe(profile)["features"] if r["id"] == key)

        inter = example("reader")
        for base, expected in [("inter", "cv05 on"), ("ss3", "cv04 off")]:
            letter = row(dict(inter, base=base), "tailed_l")
            self.assertEqual((letter["value"], letter["detail"], letter["settings"]), ("Tailed", expected, {}))
        reading = example("adaptive-reading")
        self.assertEqual(row(reading, "open_spacing")["detail"], "+0.025 em")
        self.assertEqual(row(reading, "rn")["settings"], {"calt": True})
        coding = example("adaptive-coding")
        self.assertEqual(row(coding, "heavier")["detail"], "wght 550")
        self.assertEqual(row(coding, "slashed_zero")["detail"], "ss02 off")
        with self.assertRaisesRegex(Fault, "PROFILE_SHAPE"):
            describe(dict(coding, text="private"))

    def test_selective_diagram_examples_in_both_formats(self):
        profile = mono.recipe("Bold", ["signal.status", "wayline.arrows"])
        info = plan(profile)
        recipe = describe(profile)
        self.assertEqual(recipe["profile"], info["profile"])
        self.assertEqual(recipe["adapter"]["tags"], info["tags"])
        self.assertEqual(recipe["adapter"]["contracts"], info["contracts"])
        source, = recipe["sources"]
        self.assertEqual(pinned(ROOT / source["path"], source["sha256"]), mono.SOURCE.source_bytes("Bold"))
        self.assertEqual(pinned(ROOT / source["license"], source["license_sha256"]), mono.license_data())
        out = Outputs("unused")
        build(recipe["profile"], out)
        for suffix in (".ttf", ".woff2"):
            with read_font(next(v for p, v in out.files.items() if p.suffix == suffix)) as decoded:
                decoded.flavor = None
                font = hb.Font(hb.Face(as_bytes(decoded)))
            for row in recipe["features"]:
                for field in ("sample", "control"):
                    text = row[field]
                    changed = shape(font, text, row["settings"]) != shape(font, text, {"calt": False})
                    self.assertEqual(changed, field == "sample" and row["id"] in info["tags"])
