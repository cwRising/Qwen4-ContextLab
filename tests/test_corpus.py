import unittest

from contextlab.corpus import build, code, fit


class Corpus(unittest.TestCase):
    def test_generation(self):
        for seed in range(30):
            item = build(seed, 41)
            self.assertEqual(item, build(seed, 41))
            self.assertIn("R-" + code(seed, -1) + "B", item.prompt)
            self.assertEqual(item.language, "zh" if seed % 2 else "en")
            self.assertEqual(item.citation == "NONE", seed % 5 == 4)
            if item.citation != "NONE":
                line = next(
                    x
                    for x in item.prompt.splitlines()
                    if x.startswith("[" + item.citation + "]")
                )
                self.assertIn(item.answer, line)
                self.assertIn(code(seed, -1), line)

    def test_fit(self):
        for n in (8192, 32768, 65536, 131072, 262144):
            for seed in range(2):
                t, k = fit(seed, n, lambda s: len(s.encode()) // 3)
                self.assertTrue(0.95 * n <= k <= 0.98 * n)

    def test_bad_tokenizer(self):
        with self.assertRaises(ValueError):
            fit(0, 8192, lambda _: 0)
