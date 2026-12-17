"""Build disjoint synthetic examples and supervise only assistant tokens."""

import argparse
import json
from pathlib import Path

from contextlab.corpus import build


def examples(count, records, validation=False):
    if count < 1 or count > 100000:
        raise ValueError("Choose 1–100000 examples")
    offset = 200000 if validation else 100000
    for seed in range(offset, offset + count):
        task = build(seed, records)
        yield {
            "seed": seed,
            "records": records,
            "messages": [
                {"role": "user", "content": task.prompt},
                {
                    "role": "assistant",
                    "content": json.dumps(
                        {"answer": task.answer, "citation": task.citation},
                        separators=(",", ":"),
                    ),
                },
            ],
        }


def encode(row, tokenizer, limit):
    messages = row["messages"]
    # Matching the complete chat template also captures the model-specific stop token.
    prefix = tokenizer.apply_chat_template(
        messages[:1], tokenize=False, add_generation_prompt=True, enable_thinking=False
    )
    full = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=False, enable_thinking=False
    )
    if not full.startswith(prefix):
        raise ValueError(
            "Chat template prefix mismatch. Check the reasoning template before training."
        )
    before = tokenizer.encode(prefix, add_special_tokens=False)
    ids = tokenizer.encode(full, add_special_tokens=False)
    if not before or ids[: len(before)] != before or len(ids) <= len(before):
        raise ValueError("Cannot isolate the assistant token boundary")
    if len(ids) > limit:
        raise ValueError(
            f"Seed {row['seed']} needs {len(ids)} tokens, limit {limit}. Reduce --records. No truncation applied."
        )
    return ids, len(before)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records", type=int, default=128)
    p.add_argument("--train", type=int, default=40)
    p.add_argument("--validation", type=int, default=10)
    p.add_argument("--out", type=Path, default=Path("runs/sft"))
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    for name, n in [("train", a.train), ("validation", a.validation)]:
        with (a.out / (name + ".jsonl")).open("w") as f:
            for row in examples(n, a.records, name == "validation"):
                print(json.dumps(row, ensure_ascii=False), file=f)
        print(name, n, a.out)


if __name__ == "__main__":
    main()
