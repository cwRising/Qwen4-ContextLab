import hashlib
import unittest

from contextlab.corpus import build
from contextlab.replay import reconstruct


class Replay(unittest.TestCase):
    def test_roundtrip(self):
        data = build(1, 61).prompt.encode()
        row = dict(
            id="demo",
            seed=1,
            records=61,
            prompt_sha256=hashlib.sha256(data).hexdigest(),
        )
        self.assertEqual(reconstruct([row], "demo"), data)
        for modified in [
            dict(row, seed=2),
            dict(row, records=60),
            dict(row, records=None),
            dict(row, id="missing"),
        ]:
            with self.assertRaises(ValueError):
                reconstruct([modified], "demo")
