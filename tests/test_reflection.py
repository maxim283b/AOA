import unittest

from src.evaluation import read_csv
from src.evaluation.reflection import DATA, audit, report, task_summary


class ReflectionTests(unittest.TestCase):
    def test_two_series_have_different_coverage(self):
        rows = report()["cycles"]
        self.assertEqual(
            [
                sum(r["tasks"] for k, r in rows.items() if k.startswith(s))
                for s in ("1/", "2/")
            ],
            [131, 138],
        )
        self.assertEqual(sum(r["executions"] for r in rows.values()), 474)

    def test_intermediate_success_is_not_final_ace_success(self):
        rows = read_csv(DATA / "cycles.csv")
        row = next(r for r in rows if r["method"] == "ace" and r["attempts"] == "0 1 0")
        row["final"] = "1"
        with self.assertRaisesRegex(ValueError, "Invalid selected score"):
            task_summary(rows)

    def test_duplicate_cycle_does_not_replace_missing_task(self):
        rows = read_csv(DATA / "cycles.csv")
        rows[0] = rows[1]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            task_summary(rows)

    def test_two_labels_in_one_answer_do_not_inflate_count(self):
        groups = report()["first_series_audit"]
        self.assertEqual(sum(r["answers"] for r in groups.values()), 107)
        self.assertEqual(sum(r["direct"] for r in groups.values()), 12)
        self.assertEqual(sum(r["grounding"] for r in groups.values()), 16)
        self.assertEqual(sum(r["either"] for r in groups.values()), 27)

    def test_claim_must_reference_the_recorded_answer(self):
        _, answers = task_summary(read_csv(DATA / "cycles.csv"))
        labels = read_csv(DATA / "screen_labels.csv")
        labels[0]["answer_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "digest"):
            audit(answers, read_csv(DATA / "screen_inventory.csv"), labels)

    def test_same_task_does_not_imply_the_same_error(self):
        matched = report()["matched_failures"]
        self.assertEqual(len(matched), 14)
        self.assertEqual(
            {k for k, v in matched.items() if all(v.values())}, {"tb3", "tb6"}
        )
        for replies in matched.values():
            self.assertLessEqual(sum("R_FACT" in tags for tags in replies.values()), 1)
        self.assertEqual(matched["tb3"]["gepa"], ["R_FACT"])
        self.assertEqual(matched["tb6"]["gepa"], ["C_GROUNDING"])
