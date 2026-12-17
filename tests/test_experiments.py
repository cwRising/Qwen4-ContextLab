import json
import unittest

from experiments.residency import replay
from experiments.sft import encode, examples


class Template:
    def apply_chat_template(self, messages, **kwargs):
        return (
            messages[0]["content"]
            + "\n"
            + (messages[1]["content"] if len(messages) > 1 else "")
        )

    def encode(self, text, **kwargs):
        return list(text.encode())


class Extensions(unittest.TestCase):
    def test_supervision(self):
        train = list(examples(10, 12))
        test = list(examples(10, 12, True))
        self.assertFalse({x["seed"] for x in train} & {x["seed"] for x in test})
        for item in train + test:
            ids, start = encode(item, Template(), 10000)
            self.assertEqual(
                bytes(ids[start:]).decode(), item["messages"][1]["content"]
            )
            with self.assertRaises(ValueError):
                encode(item, Template(), len(ids) - 1)

    def test_nulls(self):
        self.assertEqual(
            sum(
                json.loads(r["messages"][1]["content"])["citation"] == "NONE"
                for r in examples(10, 10)
            ),
            2,
        )

    def test_policies(self):
        rows = [dict(layer="a", experts=[x]) for x in (1, 1, 2, 2, 2)]
        out = replay(rows, 1, 2)
        self.assertEqual(out["lookups"], 3)
        self.assertEqual(out["lru_rate"], 2 / 3)
        self.assertEqual(out["pinned_rate"], 0)

    def test_isolated(self):
        rows = [dict(layer=i, experts=[i]) for i in [0, 1, 0, 1]]
        self.assertEqual(replay(rows, 1, 1)["lru_rate"], 1)
        with self.assertRaises(ValueError):
            replay(rows, 1, 4)
        with self.assertRaises(ValueError):
            replay([dict(layer=1, experts=[2, 2])], 1, 1)
