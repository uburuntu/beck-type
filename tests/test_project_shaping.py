"""Feature behavior on real source fonts and small synthetic OpenType rules."""
from io import BytesIO
import json
from pathlib import Path
import unittest

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

from toolkit.beck_cli.shaping import probe, probe_all, validate_case


VENDOR = Path(__file__).resolve().parents[1] / "vendor"
STATIC = VENDOR / "plexmono/IBMPlexMono-Regular.ttf"
VARIABLE = VENDOR / "inconsolata/Inconsolata[wdth,wght].ttf"
ZERO = {"id": "zero-1", "text": "B0B", "feature": "zero", "expect": "change", "preserve_positions": True}
CONTROL = {**ZERO, "id": "control", "text": "BOB", "expect": "same"}


class ProjectShapingTests(unittest.TestCase):
    def test_case_schema_and_diagnostics(self):
        for case in (ZERO, CONTROL, {**ZERO, "at": {"wght": 421.5}, "language": "sr-Cyrl"}):
            self.assertIsNone(validate_case(case))
        for case in (None, [], {}, {"id": "empty"}):
            with self.assertRaises(ValueError):
                validate_case(case)
        for field, invalid in (
            ("id", ["", ["x"], "two words"]), ("text", [None, 0, "", "\n", "\ud800", "\x00"]),
            ("feature", [None, "   ", "càlt", "calt1", "–alt"]), ("language", [1, "", "sr_Cyrl"]),
            ("on_glyphs", [None, [], "a b", [""], [["a"]], ["a b"], [1]]),
            ("at", [False, [], {"wght": True}, {"wght": "400"}, {"wght": float("nan")},
                    {"wght": float("inf")}, {"width": 100}]),
            ("expect", ["changed", True, []]), ("preserve_positions", [0, "true"]), ("typo", [1]),
        ):
            for value in invalid:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError) as error:
                    validate_case({**ZERO, field: value})
                self.assertNotIn(ZERO["text"], str(error.exception))

    def test_substitution_control_diagnostics_and_web_equivalence(self):
        cases = [ZERO, CONTROL, {**ZERO, "expect": "same"}, {**CONTROL, "expect": "change"}]
        with TTFont(STATIC) as font:
            reports = probe_all(font, cases)
            expected = {"gid": font.getGlyphID("zero"), "cluster": 1, "advance": [600, 0], "offset": [0, 0]}
            self.assertEqual(reports[0]["off"][1], expected)
            self.assertEqual(reports[0]["on"][1], {**expected, "gid": font.getGlyphID("zero.alt01")})
            font.flavor = "woff2"
            output = BytesIO()
            font.save(output)
        with TTFont(BytesIO(output.getvalue())) as web:
            self.assertEqual(probe_all(web, cases), reports)
            self.assertEqual(web.flavor, "woff2")
        self.assertEqual([r["code"] for r in reports], [None, None, "EXPECTED_SAME", "EXPECTED_CHANGE"])
        self.assertEqual([r["ok"] for r in reports], [True, True, False, False])
        self.assertEqual(reports[0]["changes"], ["gid"])
        self.assertEqual(reports[1]["on"], reports[1]["off"])
        serialized = json.dumps(reports, allow_nan=False)
        self.assertEqual(json.loads(serialized), reports)
        for case in cases:
            self.assertNotIn(case["text"], serialized)

    def test_wrong_or_unavailable_glyph_names_fail_even_when_the_run_changes(self):
        names = ["B", "zero.alt01", "B"]
        exact = {**ZERO, "on_glyphs": names}
        wrong = {**ZERO, "on_glyphs": names[:2]}
        validate_case(exact)
        with TTFont(STATIC) as font:
            accepted, mismatch = probe_all(font, [exact, wrong])
            font["post"].formatType = 3.0
            unnamed = probe(font, exact)
        self.assertTrue(accepted["ok"])
        self.assertEqual(mismatch["code"], "GLYPH_SEQUENCE")
        self.assertEqual(mismatch["on_glyphs"], {"expected": names[:2], "actual": names})
        self.assertEqual(unnamed["code"], "GLYPH_SEQUENCE")
        self.assertIsNone(unnamed["on_glyphs"]["actual"])

    def test_controls_require_coverage_and_a_reachable_feature(self):
        with TTFont(STATIC) as font:
            reports = probe_all(font, [{**CONTROL, "text": "A\U0010ffffB"},
                                       {**CONTROL, "at": {"wght": 400}},
                                       {**CONTROL, "feature": "zzzz"}])
            self.assertEqual([r["code"] for r in reports], ["GLYPH_MISSING", "AXIS_MISSING", "FEATURE_MISSING"])
            self.assertEqual(reports[0]["indices"], [1])
            font["GSUB"].table.ScriptList.ScriptRecord = []
            self.assertEqual(probe(font, CONTROL)["code"], "FEATURE_MISSING")

    def test_invalid_substitution_never_proves_change(self):
        with TTFont(STATIC) as font:
            for glyph, code in ((".notdef", "GLYPH_MISSING"), ("NULL", "SHAPE_INVALID")):
                addOpenTypeFeaturesFromString(font, f"feature ss19 {{ sub a by {glyph}; }} ss19;")
                report = probe(font, {**ZERO, "text": "a", "feature": "ss19"})
                self.assertFalse(report["ok"])
                self.assertEqual((report["code"], report["run"]), (code, "on"))

    def test_language_and_position_only_changes(self):
        with TTFont(STATIC) as font:
            addOpenTypeFeaturesFromString(font, """
                languagesystem latn dflt;
                languagesystem latn TRK;
                feature locl { script latn; language TRK; sub a by b; } locl;
                feature kern { pos a <8 -12 -20 0>; } kern;
            """)
            local = {**ZERO, "feature": "locl", "text": "ab", "preserve_positions": False}
            kern = {**local, "feature": "kern", "preserve_positions": True}
            tr, en, moved, refused = probe_all(font, [
                {**local, "language": "tr"}, {**local, "language": "en", "expect": "same"},
                {**kern, "preserve_positions": False}, kern,
            ])
        self.assertTrue(tr["ok"] and en["ok"] and moved["ok"])
        self.assertEqual(moved["changes"], ["advance", "offset"])
        self.assertEqual(moved["on"][0]["offset"], [8, -12])
        self.assertEqual(moved["on"][0]["advance"], [580, 0])
        self.assertEqual(refused["code"], "POSITIONS_CHANGED")

    def test_variable_coordinates_are_independent_and_never_clamped(self):
        with TTFont(VARIABLE) as font:
            cases = [{**ZERO, "at": {"wdth": width, "wght": 500.5}} for width in (50, 200)]
            reports = probe_all(font, [*cases, ZERO, {**CONTROL, "at": {"wght": 901}}])
        self.assertTrue(all(r["ok"] for r in reports[:3]))
        self.assertEqual([r["on"][0]["advance"][0] for r in reports[:3]], [250, 1000, 500])
        self.assertEqual(reports[-1]["code"], "AXIS_RANGE")
        self.assertEqual(reports[-1]["limits"], [200, 900])

    def test_ligature_preserves_total_width_but_breaks_cells(self):
        case = {**ZERO, "text": "->", "feature": "dlig"}
        with TTFont(VARIABLE) as font:
            refused, accepted = probe_all(font, [case, {**case, "preserve_positions": False}])
        self.assertTrue(accepted["ok"])
        self.assertEqual(refused["code"], "POSITIONS_CHANGED")
        self.assertEqual([g["cluster"] for g in refused["off"]], [0, 1])
        self.assertEqual([g["advance"] for g in refused["on"]], [[1000, 0]])

    def test_cff_glyph_selection_counts_even_with_identical_paths(self):
        builder = FontBuilder(1000, isTTF=False)
        order = [".notdef", "a", "a.alt"]
        builder.setupGlyphOrder(order)
        builder.setupCharacterMap({ord("a"): "a"})
        builder.setupHorizontalMetrics({g: (500, 0) for g in order})
        builder.setupHorizontalHeader(ascent=800, descent=-200)
        builder.setupNameTable({"familyName": "Test", "styleName": "Regular"})
        builder.setupOS2()
        builder.setupPost()
        pen = T2CharStringPen(500, None)
        pen.moveTo((0, 0))
        pen.lineTo((100, 0))
        pen.lineTo((100, 100))
        pen.closePath()
        builder.setupCFF("Test", {}, {g: pen.getCharString() for g in order}, {})
        builder.setupMaxp()
        addOpenTypeFeaturesFromString(builder.font, "feature ss01 { sub a by a.alt; } ss01;")
        result = probe(builder.font, {**ZERO, "text": "a", "feature": "ss01", "on_glyphs": ["a.alt"]})
        self.assertTrue(result["ok"])
        self.assertEqual(result["changes"], ["gid"])
