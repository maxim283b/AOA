import unittest
from decimal import Decimal

from src.evaluation import read_csv
from src.evaluation.costs import DATA, cost_report


class CostTests(unittest.TestCase):
    def setUp(self):
        self.rows = read_csv(DATA / "stages.csv")

    def test_sums_before_rounding(self):
        report = cost_report(self.rows)
        self.assertEqual(
            sum(Decimal(r["usd"]) for r in report.values()), Decimal("63.00649836")
        )
        self.assertEqual(sum(r["tokens"] for r in report.values()), 360261486)

    def test_missing_or_duplicate_stage(self):
        for rows in (self.rows[1:], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                cost_report(rows)

    def test_changed_cache_count(self):
        self.rows[0]["cache_read"] = "0"
        with self.assertRaises(ValueError):
            cost_report(self.rows)
