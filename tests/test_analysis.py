import unittest

from analysis.load import aggregate
from analysis.paired import compare
from scripts.offers import shortlist


class Analysis(unittest.TestCase):
    def test_paired(self):
        a = dict(cell="a", answerable=True, seed=4, prompt_sha256="one", verified=True)
        b = dict(a, cell="b", verified=False)
        self.assertEqual(compare([a, b], "a", "b")["right_minus_left"], -1)
        with self.assertRaises(ValueError):
            compare([a, dict(b, prompt_sha256="other")], "a", "b")

    def test_sql(self):
        with open("examples/mock.jsonl") as f:
            self.assertEqual(
                list(aggregate(f, "by_cell"))[1], ("fixture", 3, 1, 1, 0.5, 1, 6)
            )

    def test_offers(self):
        a = dict(
            gpu_model="RTX PRO 6000 Blackwell Server Edition",
            gpu_memory_gb=96,
            price_per_gpu_hour=1.5,
            available_now=True,
            available_gpu_count=3,
            min_rentable_gpu_count=1,
        )
        self.assertEqual(
            len(
                shortlist(
                    [a, dict(a, min_rentable_gpu_count=2), dict(a, available_now=False)]
                )
            ),
            1,
        )
