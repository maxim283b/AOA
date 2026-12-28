import unittest

from src.evaluation.provenance import bindings, match_patch


class ProvenanceTests(unittest.TestCase):
    def test_same_candidate_can_have_two_generations(self):
        links = bindings()
        self.assertEqual(links["S13"], ("714", "803"))
        self.assertEqual(links["S23"], ("1303", "1376"))
        self.assertEqual(sum(a != b for a, b in links.values()), 4)

    def test_identical_paths_do_not_establish_identity(self):
        patch = "diff --git a/prompt.ts b/prompt.ts\nindex 1234567..abcdef0 100644"
        versions = {"1": {"prompt.ts": "abcdef01"}, "2": {"prompt.ts": "00000000"}}
        self.assertEqual(match_patch(patch, versions), "1")
        versions["2"]["prompt.ts"] = "abcdef02"
        with self.assertRaisesRegex(ValueError, "one generation"):
            match_patch(patch, versions)
