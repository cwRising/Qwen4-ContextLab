"""Paired bootstrap by seed. Refuse unmatched prompts."""

import argparse
import json
import math
import random
from pathlib import Path


def compare(rows, left, right, draws=2000):
    def subset(cell):
        records = [r for r in rows if r["cell"] == cell and r["answerable"]]
        mapped = {r["seed"]: r for r in records}
        if len(mapped) != len(records):
            raise ValueError("Duplicate seed")
        return mapped

    a, b = subset(left), subset(right)
    if not a or a.keys() != b.keys():
        raise ValueError("Both cells need the same non-empty seed set")
    deltas = []
    for seed in sorted(a):
        if not a[seed].get("prompt_sha256") or a[seed]["prompt_sha256"] != b[seed].get(
            "prompt_sha256"
        ):
            raise ValueError("Missing or mismatched prompt hash")
        deltas.append(int(b[seed]["verified"]) - int(a[seed]["verified"]))
    n = len(deltas)
    rng = random.Random(42)
    samples = sorted(sum(rng.choices(deltas, k=n)) / n for _ in range(draws))
    return dict(
        n=n,
        right_minus_left=sum(deltas) / n,
        percentile_95=[
            samples[math.floor(0.025 * draws)],
            samples[math.ceil(0.975 * draws) - 1],
        ],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("ledger", type=Path)
    p.add_argument("left")
    p.add_argument("right")
    a = p.parse_args()
    print(
        json.dumps(
            compare(
                [json.loads(x) for x in a.ledger.read_text().splitlines()],
                a.left,
                a.right,
            )
        )
    )
