"""The adaptive chart uses a fresh example at each visit to the same feature."""
import json
import unittest

from families.pairwise import extended
from toolkit.fonts import ROOT


TRIALS = json.loads((ROOT / "families/pairwise/trials.json").read_bytes())
SERIES_X = extended.catalog()["features"]


class AdaptiveChartTests(unittest.TestCase):
    def test_feature_order_and_labels(self):
        self.assertEqual(set(TRIALS), {"reading", "coding"})
        self.assertEqual(list(TRIALS["reading"]["features"]), ["display_size", "open_spacing", *SERIES_X])
        self.assertEqual(list(TRIALS["coding"]["features"]),
                         ["heavier", "wide_cells", "slashed_zero", "alternate_quotes", "raised_symbols"])
        for mode, study in TRIALS.items():
            self.assertEqual(study["label"], mode.title())
            for key, entry in study["features"].items():
                with self.subTest(mode=mode, key=key):
                    if mode == "reading" and key in SERIES_X:
                        self.assertEqual(set(entry), {"visits"}, "Keep shared labels in the Series X catalog")
                    else:
                        self.assertTrue(entry["title"].strip())
                        self.assertEqual(len(entry["glyph"].strip()), 1)
                        self.assertEqual(len(entry["options"]), 2)
                        self.assertEqual(len({option.strip() for option in entry["options"] if option.strip()}), 2)

    def test_visits_and_replays_include_each_target(self):
        sentences = set()
        for mode, study in TRIALS.items():
            replay = study["replay"]
            self.assertEqual(len(replay), 3)
            self.assertEqual(len(set([study["sample"], *replay])), 4)
            for passage in replay:
                self.assertIn("\n", passage)
                for line in passage.splitlines():
                    self.assertTrue(line.strip())
                    self.assertLessEqual(len(line), 22)
            for key, entry in study["features"].items():
                with self.subTest(mode=mode, key=key):
                    glyph = (SERIES_X.get(key, entry) if mode == "reading" else entry)["glyph"]
                    for passage in [study["sample"], *replay]:
                        self.assertIn(glyph, passage)
                    visits = entry["visits"]
                    self.assertEqual(len(visits), 3)
                    for visit in visits:
                        self.assertEqual(len(visit), 4)
                        large, symbols, word, sentence = visit
                        for line in visit:
                            self.assertIn(glyph, line)
                            self.assertEqual(line.strip(), line)
                        # A single isolated glyph doesn't show the gap between letters.
                        self.assertEqual(len(large), 2 if key == "open_spacing" else 1)
                        self.assertEqual([len(s) for s in symbols.split(" ")], [1, 1, 1])
                        self.assertLessEqual(len(word), 8)
                        self.assertLessEqual(len(sentence), 24)
                        self.assertIn(" ", sentence)
                        self.assertLessEqual(max(map(len, sentence.split())), 10)
                        self.assertNotIn(sentence, sentences)
                        sentences.add(sentence)
                    for index in (1, 2):
                        self.assertEqual(len({v[index] for v in visits}), len(visits))
