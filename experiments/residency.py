"""Capture top-k expert IDs and replay per-layer residency policies."""

import argparse
import json
from collections import Counter, OrderedDict
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def capture(model, path):
    handles = []
    with path.open("x") as log:

        def hook(layer):
            def record(module, args, output):
                for ids in output[2].detach().cpu().tolist():
                    print(json.dumps({"layer": layer, "experts": ids}), file=log)

            return record

        try:
            for name, module in model.named_modules():
                if type(module).__name__ == "Qwen4MoeTextTopKRouter":
                    handles.append(module.register_forward_hook(hook(name)))
            if not handles:
                raise RuntimeError("No compatible Qwen4 MoE routers")
            yield
        finally:
            for h in handles:
                h.remove()


def replay(rows, capacity, warmup):
    if capacity < 1 or warmup < 1:
        raise ValueError("Positive capacity and warmup required")
    layers = {}
    for row in rows:
        ids = row["experts"]
        if (
            not ids
            or any(type(i) != int or i < 0 for i in ids)
            or len(set(ids)) != len(ids)
        ):
            raise ValueError("Invalid top-k route")
        state = layers.setdefault(
            row["layer"],
            dict(
                events=0,
                freq=Counter(),
                cache=OrderedDict(),
                lookups=0,
                lru_hits=0,
                pinned_hits=0,
            ),
        )
        cache = state["cache"]
        if state["events"] < warmup:
            state["freq"].update(ids)
        else:
            if "pinned" not in state:
                state["pinned"] = dict(state["freq"].most_common(capacity))
            state["lookups"] += len(ids)
            state["lru_hits"] += sum(i in cache for i in ids)
            state["pinned_hits"] += sum(i in state["pinned"] for i in ids)
        for i in ids:
            cache[i] = True
            cache.move_to_end(i)
            if len(cache) > capacity:
                cache.popitem(last=False)
        state["events"] += 1
    n = sum(s["lookups"] for s in layers.values())
    if not n:
        raise ValueError("No routes after warmup")
    return dict(
        capacity_per_layer=capacity,
        warmup_per_layer=warmup,
        lookups=n,
        **{
            key + "_rate": sum(s[key + "_hits"] for s in layers.values()) / n
            for key in ["lru", "pinned"]
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path)
    p.add_argument("--capacity", type=int, default=16)
    p.add_argument("--warmup", type=int, default=128)
    a = p.parse_args()
    with a.trace.open() as f:
        print(json.dumps(replay(map(json.loads, f), a.capacity, a.warmup), indent=2))
