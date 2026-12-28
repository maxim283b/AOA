import unittest

from src.evaluation import read_json
from src.evaluation.review import DATA, agreement, recurrence, review_report


class ReviewTests(unittest.TestCase):
    def test_published_review(self):
        report = review_report()
        self.assertEqual(report, read_json(DATA / "review.json"))
        self.assertEqual(report["reuse"]["full_evidence"], {"S21-S22": 655})
        self.assertEqual(report["agreement"]["kappa"], 0.588)

    def test_agreement_excludes_uncertain_labels(self):
        rows = [
            {"lesson": "S10.0", "author": "yes", "automatic": "yes"},
            {"lesson": "S10.1", "author": "unknown", "automatic": "no"},
            {"lesson": "S10.2", "author": "no", "automatic": "RISK"},
        ]
        self.assertEqual(agreement(rows)["binary"], 1)
        self.assertIsNone(agreement(rows)["kappa"])
        with self.assertRaises(ValueError):
            agreement(rows + rows[:1])

    def test_recurrence_requires_distinct_tasks_but_not_shared_tasks(self):
        rows = [
            {"method": m, "task": t, "conflict": "F2", "response": "1", "facts": "1"}
            for m, t in [("ace", "a"), ("ace", "b"), ("gepa", "c"), ("gepa", "d")]
        ]
        self.assertEqual(recurrence(rows)["recurring"], ["F2"])
        rows[-1]["task"] = "c"
        self.assertFalse(recurrence(rows)["recurring"])
