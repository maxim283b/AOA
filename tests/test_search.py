import unittest

from src.evaluation import SPEC, SWE_RESULTS, TERMINAL_RESULTS, read_csv, read_json
from src.evaluation.search import replay, verify_search


class SearchTests(unittest.TestCase):
    def test_swe_h2_manual_selection_is_visible(self):
        search = verify_search(SWE_RESULTS)["H2"]
        self.assertEqual((search.selected, search.tested), (0, 2))
        self.assertEqual(search.validation, {0: 4, 2: 4, 3: 3})

    def test_terminal_ties_keep_the_later_revision(self):
        runs = verify_search(TERMINAL_RESULTS)
        self.assertEqual(runs["H1"].selected, 4)
        self.assertEqual(runs["H2"].selected, 5)
        self.assertEqual(runs["H2"].validation[0], runs["H2"].validation[5])

    def test_mismatched_batch_rejected_even_if_score_does_not_change(self):
        rows = read_csv(SWE_RESULTS / "search_scores.csv")
        manifest = read_json(SPEC / "manifest.json")
        train = set(manifest["train"])
        batch = [
            r
            for r in rows
            if r["stage"] == "train_after" and r["step"] == "1" and r["arm"] == "H1"
        ]
        batch[0]["task"] = next(iter(train.difference(r["task"] for r in batch)))
        with self.assertRaisesRegex(ValueError, "train pair"):
            replay(rows, train, set(manifest["development"]), terminal=False)
