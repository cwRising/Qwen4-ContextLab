"""Keep refusal quality separate from citation utility."""

import json
import math
from collections import defaultdict


def grade(answer, citation, text):
    try:
        obj = json.loads(text)
        if not isinstance(obj, dict) or set(obj) != {"answer", "citation"}:
            raise ValueError
        if not all(isinstance(v, str) for v in obj.values()):
            raise ValueError
    except (ValueError, TypeError):
        return dict(status="malformed", correct=False, verified=False, abstained=False)
    correct = obj["answer"] == answer
    hit = correct and obj["citation"] == citation
    null = citation == "NONE"
    return dict(
        status="ok", correct=correct, verified=hit and not null, abstained=hit and null
    )


def summarize(rows, rate, extra_seconds=0):
    if rate < 0 or extra_seconds < 0 or not math.isfinite(rate + extra_seconds):
        raise ValueError("Invalid cost input")
    rows = list(rows)
    times = sorted(row["elapsed_s"] for row in rows)
    count = sum(row["verified"] for row in rows)
    dollars = (sum(times) + extra_seconds) * rate / 3600
    eligible = sum(r["answerable"] for r in rows)
    return dict(
        attempts=len(rows),
        errors=sum(r["status"] != "ok" for r in rows),
        answerable=eligible,
        verified=count,
        verified_rate=count / eligible if eligible else None,
        correct_abstentions=sum(r["abstained"] for r in rows),
        p95_wall_s=times[math.ceil(0.95 * len(times)) - 1] if times else None,
        estimated_usd=dollars,
        usd_per_verified=dollars / count if count else None,
    )


def report(rows, rate, extra_seconds=0):
    groups = defaultdict(list)
    for r in rows:
        groups[r["cell"]].append(r)
    return {
        "overall": summarize(rows, rate, extra_seconds),
        "cells_excluding_overhead": {k: summarize(v, rate) for k, v in groups.items()},
    }
