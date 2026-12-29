"""Portable adapter specs, strict inputs and lossless migration previews."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from toolkit.adapters import SourceAdapter
from toolkit.fonts import Fault, sha256


SOURCE = b"pinned source bytes"


def example():
    return {
        "version": 1, "id": "reading", "sha256": sha256(SOURCE),
        "axes": {"wght": 400},
        "bindings": {
            "tailed_l": {"kind": "tag", "tag": "cv05", "active": True, "glyph": "l.ss02", "default": True},
            "barred_I": {"kind": "tag", "tag": "cv08", "active": True, "default": False},
            "display_size": {"kind": "axis", "tag": "opsz", "values": [14, 24], "default": False},
            "open_spacing": {"kind": "advance", "values": [0, .025], "default": False},
        },
        "contextual": {"rn": {"tag": "calt", "glyph": "r.pairwise"}},
    }


def target():
    return SourceAdapter.from_dict({
        "version": 1, "id": "ss3", "sha256": sha256(b"another source"),
        "bindings": {
            "tailed_l": {"kind": "tag", "tag": "cv04", "active": False, "glyph": "l.a", "default": False},
            "slashed_zero": {"kind": "tag", "tag": "cv19", "active": True, "default": True},
        },
    })


class AdapterTests(unittest.TestCase):
    def test_portable_resolver(self):
        doc = example()
        adapter = SourceAdapter.from_dict(json.loads(json.dumps(doc, sort_keys=True)))
        self.assertEqual(adapter.to_dict(), doc)
        self.assertEqual(adapter.check_source(SOURCE), SOURCE)
        self.assertEqual(adapter.settings(adapter.defaults), {
            "tags": {"cv05": True, "cv08": False}, "axes": {"wght": 400, "opsz": 14}, "advance": 0})
        toggled = {key: not val for key, val in reversed(adapter.defaults.items())}
        self.assertEqual(adapter.settings(toggled), {
            "tags": {"cv05": False, "cv08": True}, "axes": {"wght": 400, "opsz": 24}, "advance": .025})
        self.assertNotIn("calt", adapter.resolve(toggled))

    def test_input_and_output_records_are_isolated(self):
        original = example()
        adapter = SourceAdapter.from_dict(original)
        original["bindings"].clear()
        adapter.to_dict()["axes"]["wght"] = 666
        adapter.bindings["display_size"]["values"][0] = 0
        adapter.contextual.clear()
        adapter.defaults["tailed_l"] = False
        report = adapter.migrate(adapter.defaults, target())
        report["changes"]["tailed_l"]["before"].clear()
        self.assertEqual(adapter.to_dict(), example())

    def test_migration_carries_choices_across_inverted_sources(self):
        adapter, other = SourceAdapter.from_dict(example()), target()
        choices = dict(adapter.defaults, tailed_l=False)
        preview = adapter.migrate(choices, other)
        self.assertTrue(preview["compatible"])
        self.assertEqual(preview["preserved"], ["tailed_l"])
        self.assertEqual(preview["choices"], {"tailed_l": False, "slashed_zero": True})
        self.assertEqual(preview["defaults"], {"slashed_zero": True})
        self.assertEqual(preview["dropped"], ["barred_I", "display_size", "open_spacing"])
        self.assertEqual(preview["unsupported"], [])
        self.assertFalse(preview["changes"]["tailed_l"]["after"]["active"])
        self.assertIsNone(preview["contextual"]["rn"]["after"])
        self.assertEqual(other.resolve(preview["choices"]), {"cv04": True, "cv19": True})
        self.assertEqual(other.migrate(preview["choices"], adapter)["choices"], choices)
        sorted_doc = json.loads(json.dumps(example(), sort_keys=True))
        self.assertEqual(SourceAdapter.from_dict(sorted_doc).migrate(choices, other), preview)

    def test_block_loss_of_either_polarity_and_unrelated_targets(self):
        a, b = SourceAdapter.from_dict(example()), target()
        for left, right, overrides in [
            (a, b, {"barred_I": True, "open_spacing": True}),
            (b, a, {"slashed_zero": False}),
        ]:
            preview = left.migrate({**left.defaults, **overrides}, right)
            self.assertFalse(preview["compatible"])
            self.assertEqual(preview["unsupported"], sorted(overrides))
            self.assertIsNone(preview["choices"])
        disjoint = example()
        del disjoint["bindings"]["tailed_l"]
        preview = b.migrate(b.defaults, SourceAdapter.from_dict(disjoint))
        self.assertEqual(preview["preserved"], [])
        self.assertFalse(preview["compatible"])
        self.assertIsNone(preview["choices"])

    def test_pin_rejects_changed_bytes_and_changed_file(self):
        adapter = SourceAdapter.from_dict(example())
        with TemporaryDirectory() as root:
            path = Path(root) / "source.ttf"
            path.write_bytes(SOURCE)
            self.assertEqual(adapter.check_source(path), SOURCE)
            path.write_bytes(SOURCE + b"x")
            for value in [path, path.read_bytes()]:
                with self.assertRaisesRegex(Fault, "SOURCE_CHANGED") as exc:
                    adapter.check_source(value)
                self.assertEqual(exc.exception.detail["expected"], adapter.sha256)

    def test_invalid_choices_do_not_migrate(self):
        adapter = SourceAdapter.from_dict(example())
        for changes, code in [({}, "CHOICES"), (dict(adapter.defaults, extra=True), "CHOICES"),
                              (dict(adapter.defaults, tailed_l=1), "EXPECTED_BOOLEAN")]:
            with self.assertRaisesRegex(Fault, code):
                adapter.resolve(changes)
            with self.assertRaisesRegex(Fault, code):
                adapter.migrate(changes, target())

    def test_bad_specifications_and_ambiguous_writers(self):
        valid = example()
        tag = valid["bindings"]["tailed_l"]
        axis = valid["bindings"]["display_size"]
        for update in [{"version": True}, {"version": 2}, {"path": "font.ttf"}, {"id": "../bad"},
                       {"sha256": "z" * 64}, {"axes": {"wght": True}}, {"bindings": {}},
                       {"contextual": {"rn": {"tag": "calt"}}}]:
            with self.subTest(update=update), self.assertRaisesRegex(Fault, "ADAPTER_SPEC"):
                SourceAdapter.from_dict({**valid, **update})
        for binding in [dict(tag, active=1), dict(tag, default=0), dict(tag, tag="cv1"),
                        dict(tag, glyph="bad name"), dict(tag, install="arbitrary"),
                        dict(axis, kind="custom"), dict(axis, values=(14, 24)),
                        *(dict(axis, values=values) for values in [[1], [14, 14], [False, 24], [0, float("nan")]])]:
            with self.subTest(binding=binding), self.assertRaisesRegex(Fault, "ADAPTER_SPEC"):
                SourceAdapter.from_dict(dict(valid, bindings={"feature": binding}))
        for collision in [dict(axis, tag="wght"), tag, dict(tag, tag="calt"), valid["bindings"]["open_spacing"]]:
            with self.subTest(collision=collision), self.assertRaisesRegex(Fault, "ADAPTER_CONFLICT"):
                SourceAdapter.from_dict(dict(valid, bindings={**valid["bindings"], "duplicate": collision}))
