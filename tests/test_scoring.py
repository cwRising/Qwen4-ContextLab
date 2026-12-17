import unittest
from pathlib import Path

from contextlab.runner import load
from contextlab.scoring import grade, summarize


class Scoring(unittest.TestCase):
    def test_citation(self):
        row = grade("5", "S0", '{"answer":"5","citation":"S1"}')
        self.assertTrue(row["correct"])
        self.assertFalse(row["verified"])

    def test_abstain(self):
        row = grade("UNKNOWN", "NONE", '{"answer":"UNKNOWN","citation":"NONE"}')
        self.assertTrue(row["abstained"])
        self.assertFalse(row["verified"])

    def test_invalid(self):
        for text in ["null", "oops", "[]", "{}", '{"answer":5,"citation":"S0"}']:
            self.assertEqual(grade("5", "S0", text)["status"], "malformed")

    def test_cost(self):
        s = summarize(load(Path("examples/mock.jsonl")), 1, 3594)
        self.assertEqual(s["usd_per_verified"], 1)
        self.assertEqual(s["verified_rate"], 0.5)
        self.assertEqual(s["p95_wall_s"], 3)
        self.assertIsNone(summarize([], 1)["usd_per_verified"])
        with self.assertRaises(ValueError):
            summarize([], float("nan"))
