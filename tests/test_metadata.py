"""Check our own names on both sides of serialization, independently of system tools."""
import unittest

from families import pairwise, signal, wayline
from toolkit.fonts import read_font


class MetadataTests(unittest.TestCase):
    def check_names(self, data, license_text, tags):
        with read_font(data) as font:
            names = font["name"]
            self.assertEqual(names.getDebugName(13), license_text.rstrip())
            self.assertEqual(names.getDebugName(14), "https://openfontlicense.org/")
            records = font["GSUB"].table.FeatureList.FeatureRecord
            found = {r.FeatureTag: r.Feature.FeatureParams.UINameID
                     for r in records if r.FeatureTag in tags}
            self.assertEqual(set(found), set(tags))
            self.assertEqual(len(set(found.values())), len(tags))
            for name_id in found.values():
                labels = [n for n in names.names if n.nameID == name_id]
                self.assertEqual([(n.platformID, n.platEncID, n.langID) for n in labels],
                                 [(3, 1, 1033)])
                self.assertTrue(labels[0].toUnicode().strip())

    def test_licensed_sets_in_both_formats(self):
        for project, tags in [(wayline.project, ("ss06", "ss10")), (signal.project, ("ss07", "ss08", "ss09"))]:
            with self.subTest(project=project.id):
                files, _ = project.compile_styles(["Regular"])
                license_data = (project.vendor / "OFL.txt").read_bytes()
                self.assertEqual(files["OFL.txt"], license_data)
                for fmt in ("ttf", "woff2"):
                    self.check_names(files[f"{project.stem}-Regular.{fmt}"],
                                     license_data.decode().replace("\r\n", "\n"), tags)

    def test_pairwise_license_on_both_sources(self):
        for base in pairwise.BASES:
            data = pairwise.compile_profile(base, dict.fromkeys(pairwise.FORMS, False),
                                            pairwise.prepare(base))
            self.check_names(data, pairwise.license_text(base), ())
