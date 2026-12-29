"""Exercise the fitting contract with tiny in-memory TrueType fonts."""
import io
import unittest

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from toolkit.proofs import FittingError, validate_fitting, verify_pairs


def fixture(bits):
    builder = FontBuilder(1000, isTTF=True)
    order = [".notdef", "z", "z.alt", "a", "a.alt", "x"]
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap({122: order[1 + int(bits[0])], 97: order[3 + int(bits[1])], 120: "x"})
    builder.setupGlyf({name: TTGlyphPen(None).glyph() for name in order})
    # Even the control glyph's advance varies. This must not count as a form change.
    builder.setupHorizontalMetrics({name: (500 + int(bits, 2), 0) for name in order})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    stream = io.BytesIO()
    builder.save(stream)
    return stream.getvalue()


class FittingTests(unittest.TestCase):
    def setUp(self):
        self.rounds = [{"key": "a", "lines": ["a", "xa", "aa", "aza"]},
                       {"key": "z", "lines": ["z", "xz", "zz", "zaz"]}]
        self.fitting = {"family": "Demo", "rounds": self.rounds, "sample": "zxa"}
        features = {k: {"title": k.upper(), "glyph": k, "options": ["Regular", "Alternate"]} for k in "za"}
        self.catalog = {"features": features, "fitting": self.fitting}
        self.profiles = {bits: fixture(bits) for bits in ("00", "01", "10", "11")}

    def verify(self):
        return verify_pairs(self.catalog, "demo", self.profiles)

    def test_bit_order_is_feature_order_independent_of_round_order(self):
        self.assertEqual(self.verify(), 4)

    def test_result_labels_and_character_are_required(self):
        for field, invalid in [
            ("family", [None, " "]), ("title", [None, "", 1]), ("glyph", ["aa", " ", None]),
            ("options", ["ab", ["A"], ["A", "A "], ["A", 0], ["A", " "], ["A", "B", "C"]]),
        ]:
            target = self.fitting if field == "family" else self.catalog["features"]["a"]
            original = target[field]
            for value in invalid:
                with self.subTest(field=field, value=value):
                    target[field] = value
                    with self.assertRaises(FittingError) as exc:
                        validate_fitting(self.catalog)
                    self.assertEqual(exc.exception.detail["code"], "FITTING_" + field.upper())
            target[field] = original

    def test_sample_must_exercise_every_feature_even_if_advances_change(self):
        for key in "za":
            self.fitting["sample"] = "zxa".replace(key, "")
            with self.assertRaisesRegex(FittingError, "FITTING_SAMPLE_UNCHANGED") as exc:
                self.verify()
            self.assertEqual(exc.exception.detail["key"], key)

    def test_incomplete_duplicate_unknown_and_empty_content(self):
        for fitting in [
            {}, dict(self.fitting, sample=" "), dict(self.fitting, rounds=self.rounds[:1]),
            dict(self.fitting, rounds=self.rounds * 2),
            dict(self.fitting, rounds=[{"key": "unknown"}]),
        ]:
            with self.subTest(fitting=fitting), self.assertRaises(FittingError):
                validate_fitting(dict(self.catalog, fitting=fitting))
        for lines in [["a"] * 3, ["a"] * 5, ["a", "a", "a", "\t"], ["a", "a", None, "a"]]:
            self.rounds[0]["lines"] = lines
            with self.assertRaisesRegex(FittingError, "FITTING_LINES"):
                validate_fitting(self.catalog)

    def test_advances_alone_do_not_prove_a_difference(self):
        self.rounds[1]["lines"][-1] = "x"
        with self.assertRaisesRegex(FittingError, "FITTING_UNCHANGED") as exc:
            self.verify()
        self.assertEqual(exc.exception.detail["pair"], ["00", "10"])
        self.assertEqual(exc.exception.detail["line"], 3)

    def test_change_must_hold_for_every_combination(self):
        self.profiles["11"] = self.profiles["10"]
        with self.assertRaisesRegex(FittingError, "FITTING_UNCHANGED") as exc:
            self.verify()
        self.assertEqual(exc.exception.detail["pair"], ["10", "11"])

    def test_missing_glyph_in_sample_or_trial(self):
        self.fitting["sample"] = "?"
        with self.assertRaisesRegex(FittingError, "FITTING_COVERAGE"):
            self.verify()
        self.fitting["sample"] = "zxa"
        self.rounds[0]["lines"][2] = "a?"
        with self.assertRaisesRegex(FittingError, "FITTING_COVERAGE"):
            self.verify()

    def test_reject_malformed_matrix(self):
        self.profiles["11"] = b"bad"
        with self.assertRaisesRegex(FittingError, "FITTING_FONT"):
            self.verify()
        del self.profiles["11"]
        with self.assertRaisesRegex(FittingError, "FITTING_MATRIX"):
            self.verify()
        self.profiles["20"] = self.profiles["00"]
        with self.assertRaisesRegex(FittingError, "FITTING_BITS"):
            self.verify()
