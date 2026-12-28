import unittest

from src.evaluation import read_csv, read_json
from src.evaluation.transfer import TRANSFER, summarize, transfer_report


class TransferTests(unittest.TestCase):
    def test_published_scores(self):
        report = transfer_report()
        self.assertEqual(report, read_json(TRANSFER / "summary.json"))
        self.assertEqual(report["terminal_to_swe"]["TB_H1-H0"]["wins"], 15)
        self.assertEqual(report["terminal_to_swe"]["TB_H1-H0"]["losses"], 3)

    def setUp(self):
        self.rows = read_csv(TRANSFER / "swe_to_terminal.csv")

    def check_invalid(self):
        with self.assertRaises(ValueError):
            summarize(
                self.rows, "task_number", map(str, range(1, 41)), ("SWE_H1", "SWE_H2")
            )

    def test_duplicate(self):
        self.rows[-1] = self.rows[0]
        self.check_invalid()

    def test_incomplete_repeat(self):
        self.rows.pop()
        self.check_invalid()

    def test_invalid_score(self):
        self.rows[0]["SWE_H2"] = "2"
        self.check_invalid()

    def test_wrong_task(self):
        self.rows[0]["task_number"] = "41"
        self.check_invalid()
