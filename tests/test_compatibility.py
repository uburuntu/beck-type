"""Source-level probes against local fonts and synthetic OpenType rules."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

from families.signal import marks
from families.wayline import arrows
from families.requirements import inspect_font, preflight
from toolkit.fonts import Fault, ROOT, as_bytes, read_font, sha256


SOURCE = ROOT / "vendor/plexmono/IBMPlexMono-Regular.ttf"
VARIABLE = ROOT / "vendor/inconsolata/Inconsolata[wdth,wght].ttf"
ARROWS = "wayline.arrows"


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "probe.ttf"
        self.font = read_font(SOURCE.read_bytes())
        self.addCleanup(self.font.close)

    def edited(self, feature_text=None):
        if feature_text:
            addOpenTypeFeaturesFromString(self.font, feature_text)
        self.path.write_bytes(as_bytes(self.font))
        return inspect_font(self.path)["features"][ARROWS]

    def test_clear_contract_and_targeted_preflight(self):
        report = inspect_font(SOURCE)
        self.assertEqual(json.loads(json.dumps(report)), report)
        self.assertEqual(report["family"], "IBM Plex Mono")
        self.assertEqual(report["version"], "Version 2.3")
        self.assertEqual(report["sha256"], sha256(SOURCE.read_bytes()))
        self.assertEqual((report["weight"], report["units_per_em"]), (400, 1000))
        targets = report["features"]
        self.assertEqual({k: v["tag"] for k, v in targets.items()},
                         {ARROWS: arrows.FEATURE, **{"signal." + k: v for k, v in marks.FEATURES.items()}})
        self.assertEqual(set(targets[ARROWS]["tokens"]), set(arrows.RULES))
        self.assertEqual(set(targets[ARROWS]["metrics"]), set(arrows.BLOCKERS))
        for feature in targets.values():
            self.assertEqual(feature["status"], "clear")
            self.assertEqual(feature["cell"], 600)
            for token in feature["tokens"].values():
                self.assertEqual(token["shaped"], token["nominal"])
        original = as_bytes(self.font)
        limited = preflight(self.font, [ARROWS])
        self.assertEqual(limited["features"], {ARROWS: targets[ARROWS]})
        self.assertEqual(original, as_bytes(self.font))

    def test_occupied_tags_are_independent_of_shaping(self):
        case = self.edited("feature ss06 { sub a by b; pos a b 40; } ss06;")
        self.assertEqual(case["status"], "conflict")
        self.assertEqual(case["occupied"], ["GSUB", "GPOS"])
        self.assertFalse(case["substitutions"])
        self.assertFalse(case["position_changes"])
        preflight(self.font, "signal.bars")
        with self.assertRaisesRegex(Fault, "FEATURE_CONFLICT") as error:
            preflight(self.font, [ARROWS, "signal.bars"])
        self.assertEqual(error.exception.detail["conflicts"], {ARROWS: case})

    def test_contextual_substitutions_with_free_tag(self):
        case = self.edited("feature calt { sub hyphen' greater by equal; } calt;")
        self.assertEqual(case["status"], "conflict")
        self.assertFalse(case["occupied"])
        self.assertEqual(set(case["substitutions"]), set(arrows.RULES))
        self.assertEqual(case["substitutions"], case["calt_changes"])
        self.assertFalse(case["cluster_changes"])
        self.assertFalse(case["position_changes"])
        token = case["tokens"]["-->"]
        self.assertEqual(token["nominal"], ["hyphen", "hyphen", "greater"])
        self.assertEqual(token["shaped"], ["hyphen", "equal", "greater"])
        self.assertEqual(token["nominal"], token["calt_off"])

    def test_taken_tag_and_ligature_changing_clusters(self):
        case = self.edited("feature ss06 { sub a by b; } ss06; "
                           "feature liga { sub hyphen hyphen by equal; } liga;")
        self.assertEqual(case["occupied"], ["GSUB"])
        self.assertEqual(case["status"], "conflict")
        self.assertEqual(case["tokens"]["-->"]["clusters"], [0, 2])
        for field in ("substitutions", "cluster_changes", "position_changes"):
            self.assertIn("-->", case[field])
        self.assertFalse(case["calt_changes"])

    def test_position_changes_without_substitutions(self):
        case = self.edited("feature ss01 { sub a by b; } ss01; "
                           "feature kern { pos greater <8 0 -12 0>; } kern;")
        self.assertEqual(case["status"], "conflict")
        self.assertFalse(case["substitutions"])
        self.assertFalse(case["occupied"])
        self.assertFalse(case["cluster_changes"])
        self.assertIn("-->", case["position_changes"])
        self.assertEqual(case["tokens"]["-->"]["positions"][-1], [588, 0, 8, 0])

    def test_missing_guard_and_nonuniform_cell(self):
        for table in self.font["cmap"].tables:
            if table.isUnicode():
                table.cmap.pop(ord("!"), None)
        self.font["hmtx"]["greater"] = (650, 67)
        case = self.edited()
        self.assertEqual(case["status"], "conflict")
        self.assertEqual(case["missing"], ["!"])
        self.assertIsNone(case["cell"])
        self.assertTrue(case["nonuniform"])
        self.assertEqual(case["metrics"][">"], {"glyph": "greater", "advance": 650, "lsb": 67})

    def test_installer_requires_existing_gsub(self):
        del self.font["GSUB"]
        case = self.edited()
        self.assertEqual(case["status"], "conflict")
        self.assertTrue(case["needs_gsub"])
        self.assertFalse(case["occupied"])

    def test_variable_axes_and_discretionary_ligatures(self):
        report = inspect_font(VARIABLE, weight=700)
        self.assertEqual(report["sha256"], sha256(VARIABLE.read_bytes()))
        self.assertEqual(report["axes"], {"wght": 700, "wdth": 100})
        self.assertEqual(report["weight"], 700)
        case = report["features"][ARROWS]
        self.assertEqual(case["cell"], 500)
        self.assertEqual(case["status"], "clear")
        self.assertFalse(case["substitutions"])
        self.assertEqual(set(case["dlig_changes"]), set(arrows.RULES))
        with read_font(VARIABLE.read_bytes()) as font, self.assertRaisesRegex(Fault, "COMPATIBILITY_FONT"):
            preflight(font, ARROWS)

    def test_invalid_inputs_and_unavailable_weights(self):
        for path, weight in ((VARIABLE, 1000), (SOURCE, 700), (SOURCE, "400")):
            with self.assertRaisesRegex(Fault, "WEIGHT_UNAVAILABLE"):
                inspect_font(path, weight)
        with self.assertRaisesRegex(Fault, "UNKNOWN_FEATURE"):
            preflight(self.font, "typo")
        self.font.flavor = "woff2"
        for data in (b"", b"not a font", SOURCE.read_bytes()[:80], as_bytes(self.font)):
            self.path.write_bytes(data)
            with self.assertRaisesRegex(Fault, "COMPATIBILITY_FONT"):
                inspect_font(self.path)


class CompatibilityIntegrationTests(unittest.TestCase):
    def test_preflight_stops_before_drawing(self):
        from unittest.mock import patch
        from families import wayline
        project = wayline.project
        with patch.dict(project.feature, cell=500), patch.object(project, "install") as draw:
            with self.assertRaisesRegex(Fault, "FEATURE_CELL"):
                project.compile_styles(["Regular"])
            draw.assert_not_called()
        with read_font(SOURCE.read_bytes()) as font:
            addOpenTypeFeaturesFromString(font, "feature ss06 { sub a by b; } ss06;")
            with patch.object(project, "source_bytes", return_value=as_bytes(font)), \
                    patch.object(project, "install") as draw:
                with self.assertRaisesRegex(Fault, "FEATURE_CONFLICT"):
                    project.compile_styles(["Regular"])
                draw.assert_not_called()

    def cli(self, *args, ok=True):
        import subprocess
        import sys
        proc = subprocess.run([sys.executable, ROOT / "becktype.py", *args], cwd=ROOT,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0 if ok else 1, proc.stderr + proc.stdout[:150])
        result = json.loads(proc.stdout)
        self.assertEqual(result["ok"], ok)
        return result

    def test_cli_and_private_output(self):
        result = self.cli("compatibility", VARIABLE, "--weight", "700", "--require", ARROWS)
        self.assertNotIn("files", result)
        self.assertEqual(result["sources"][0]["weight"], 700)
        self.assertEqual(self.cli("compatibility", SOURCE, "--require", "ss06", ok=False)
                         ["error"]["code"], "UNKNOWN_FEATURE")
        self.assertEqual(self.cli("list", "--weight", "400", ok=False)
                         ["error"]["code"], "COMPATIBILITY_OPTION_UNUSED")
        self.assertEqual(self.cli("compatibility", ok=False)["error"]["code"], "COMPATIBILITY_USAGE")

    def test_review_survives_a_required_conflict(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "unpublished-identity.ttf"
            marker = "</script><script>throw 42</script>"
            with read_font(SOURCE.read_bytes()) as font:
                arrows.add_arrows(font)
                font["name"].setName(marker, 5, 3, 1, 1033)
                path.write_bytes(as_bytes(font))
            data = self.cli("compatibility", SOURCE, path, "--out", folder,
                            "--require", ARROWS, "--require", "signal.bars", ok=False)
            self.assertEqual(data["error"]["code"], "FEATURE_CONFLICT")
            self.assertEqual([c["source"] for c in data["error"]["conflicts"]], [1])
            review = json.loads((folder / "compatibility.json").read_text())
            self.assertEqual(review["sources"][1]["version"], marker)
            page = (folder / "compatibility.html").read_text()
            for raw in (marker, path.name, "data:font/"):
                self.assertNotIn(raw, page)
