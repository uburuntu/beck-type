"""One Wayline rule set on two independent sources and two cell widths."""
from importlib import import_module
import json
import unittest
from unittest.mock import patch

import uharfbuzz as hb

from families import wayline
from families.wayline import arrows, extended, nodes
from toolkit.fonts import Fault, as_bytes, read_font, shape

narrow = import_module("families.wayline-narrow")
project = narrow.project


def feature_bindings(font):
    """Resolve script/language indexes to tags and lookups before comparing."""
    gsub = font["GSUB"].table
    records = gsub.FeatureList.FeatureRecord
    result = {}
    for record in gsub.ScriptList.ScriptRecord:
        script = record.Script
        systems = [(None, script.DefaultLangSys)]
        systems += [(r.LangSysTag, r.LangSys) for r in script.LangSysRecord]
        for lang, system in systems:
            if system is not None:
                result[record.ScriptTag, lang] = [
                    (records[i].FeatureTag, records[i].Feature.LookupListIndex, i == system.ReqFeatureIndex)
                    for i in system.FeatureIndex if records[i].FeatureTag not in ("ss06", "ss10")
                ]
    return result


class NarrowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, cls.checks = project.compile_styles(project.styles)
        cls.sources = {style: project.source_bytes(style) for style in project.styles}

    def test_shared_rules_and_template(self):
        self.assertEqual(project.template, wayline.project.template)
        for key in ("tag", "tokens", "blocked_neighbors", "default"):
            self.assertEqual(project.feature[key], wayline.project.feature[key])
        self.assertEqual(project.feature["cell"], 500)
        self.assertEqual(wayline.project.feature["cell"], 600)
        self.assertEqual(project.feature["conflicts"], ["dlig"])
        # Applying the other family's fit must fail before drawing any glyph.
        for base, fit in ((project, arrows.PLEX), (wayline.project, narrow.DESIGN)):
            font = read_font(base.source_bytes("Regular"))
            with self.assertRaisesRegex(ValueError, "unit operators"):
                arrows.add_arrows(font, fit)
            self.assertTrue(set(arrows.GLYPHS).isdisjoint(font.getGlyphOrder()))

    def test_pinned_axes_and_license(self):
        manifest = json.loads(self.files["manifest.json"])
        self.assertEqual(self.files["OFL.txt"], (project.vendor / "OFL.txt").read_bytes())
        for style, weight in (("Regular", 400), ("Bold", 700)):
            spec = manifest["sources"][style]
            self.assertEqual(spec["axes"], {"wght": weight, "wdth": 100})
            self.assertEqual(self.checks[style]["joins"], 336)
            self.assertEqual(self.checks[style]["cell"], 500)
            self.assertEqual(self.sources[style], project.source_bytes(style))

    def test_variable_source_needs_all_axes_in_range(self):
        spec = project.styles["Regular"]
        with self.assertRaisesRegex(ValueError, "static"):
            arrows.add_arrows(read_font((project.vendor / spec["file"]).read_bytes()), narrow.DESIGN)
        for axes in (None, {"wght": 400}, {"wght": 100, "wdth": 100},
                     {"wght": "400", "wdth": 100}, {"wght": 400, "wdth": 100, "ital": 0}):
            with self.subTest(axes=axes), patch.dict(spec, axes=axes):
                with self.assertRaisesRegex(Fault, "SOURCE_AXES"):
                    project.source_bytes("Regular")

    def test_all_upstream_bindings_and_metrics_survive_both_formats(self):
        for style, raw in self.sources.items():
            base = read_font(raw)
            for fmt in ("ttf", "woff2"):
                with self.subTest(style=style, fmt=fmt):
                    font = read_font(self.files[f"{project.stem}-{style}.{fmt}"])
                    self.assertTrue({"fvar", "gvar", "avar", "HVAR"}.isdisjoint(font.keys()))
                    self.assertEqual(font["name"].getBestFamilyName(), "Beck Wayline Narrow")
                    self.assertEqual(font["name"].getBestSubFamilyName(), style)
                    self.assertEqual(font["name"].getDebugName(0), base["name"].getDebugName(0))
                    self.assertEqual(bool(font["OS/2"].fsSelection & 32), style == "Bold")
                    self.assertEqual(bool(font["head"].macStyle & 1), style == "Bold")
                    self.assertEqual(font.getGlyphOrder(), base.getGlyphOrder() + list(extended.GLYPHS)
                                     + list(nodes.glyphs(narrow.DESIGN)))
                    self.assertEqual(font.getBestCmap(), base.getBestCmap())
                    for tag in ("GDEF", "GPOS", "STAT", "gasp", "prep", "fpgm", "cvt "):
                        self.assertEqual(font.getTableData(tag), base.getTableData(tag), tag)
                    self.assertEqual(feature_bindings(font), feature_bindings(base))
                    for name in base.getGlyphOrder():
                        self.assertEqual(font["hmtx"][name], base["hmtx"][name], name)
                    self.assertEqual(extended.check_joins(font, narrow.DESIGN), 336)

    def test_optional_native_ligatures_take_precedence(self):
        # Compare HarfBuzz directly with the variable source at matching axes.
        for style, spec in project.styles.items():
            source = hb.Font(hb.Face((project.vendor / spec["file"]).read_bytes()))
            source.set_variations(spec["axes"])
            for fmt in ("ttf", "woff2"):
                font = read_font(self.files[f"{project.stem}-{style}.{fmt}"])
                font.flavor = None
                result = hb.Font(hb.Face(as_bytes(font)))
                for token, wanted in arrows.RULES.items():
                    literal = shape(source, token)
                    native = shape(source, token, {"dlig": True})
                    self.assertLess(len(native), len(literal))
                    self.assertEqual(shape(result, token), literal)
                    self.assertEqual(shape(result, token, {"dlig": True}), native)
                    self.assertEqual(shape(result, token, {"dlig": True, "ss06": True}), native)
                    run = shape(result, token, {"ss06": True, "dlig": False})
                    self.assertEqual([font.getGlyphName(g[0]) for g in run], list(wanted))
                    self.assertEqual([g[1:] for g in run], [(i, 500, 0, 0, 0) for i in range(len(token))])
