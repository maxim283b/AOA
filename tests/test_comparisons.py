import unittest
from itertools import product

from src.evaluation import read_json
from src.evaluation.comparisons import comparisons, holm, sign_flip
from src.evaluation.map_terminal import attach_ids
from src.evaluation.transfer import TRANSFER


class ComparisonTests(unittest.TestCase):
    def test_exact_paired_test(self):
        for diff in ([0, 0], [1, 2, 0, -2], [1, 1, 1], [2, -2]):
            totals = [sum(x) for x in product(*[(v, -v) for v in diff])]
            expected = sum(abs(x) >= abs(sum(diff)) for x in totals) / len(totals)
            self.assertEqual(sign_flip(diff), expected)

    def test_holm_preserves_order_and_caps_large_values(self):
        self.assertEqual(
            holm({"a": 0.11, "b": 0.1, "c": 0.8, "d": 0.9}),
            {"a": 0.4, "b": 0.4, "c": 1, "d": 1},
        )

    def test_published_families(self):
        rows = list(comparisons())
        self.assertEqual(rows, read_json(TRANSFER / "comparisons.json"))
        self.assertEqual(len(rows), 20)
        self.assertEqual(sum(r["family"] == "direct" for r in rows), 6)

    def test_join_uses_event_identity(self):
        ids = {"SWE_H1": "a", "SWE_H2": "b"}
        export, vm = [], []
        for arm, candidate in ids.items():
            common = {
                "repeat": "1",
                "completed_at_utc": "t",
                "score": "1",
                "attempt": "1",
            }
            export.append(dict(common, harness=arm, task_number="3"))
            vm.append(
                dict(
                    common,
                    arm=arm,
                    candidate_id=candidate,
                    task_id="x",
                    attempt=1,
                    score=1,
                )
            )
        self.assertEqual(list(attach_ids(export, vm, ids)), [("1", "3", "x", "1", "1")])
        for field, bad in [
            ("candidate_id", "b"),
            ("score", 0),
            ("task_id", "y"),
            ("completed_at_utc", "z"),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                list(attach_ids(export, [{**vm[0], field: bad}, vm[1]], ids))
