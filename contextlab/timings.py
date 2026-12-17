"""Export configuration-level evidence from a pilot ledger."""

import csv
import hashlib
import json
import math
from statistics import mean

from .plan import cells, jobs


def validate_pilot(plan, rows):
    digest = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    groups = [(cell, q, n, mode, list(jobs(plan, cell, True)))
              for cell, q, n, mode in cells(plan, True)]
    expected = {job["id"]: job for *_, batch in groups for job in batch}
    seen = {}
    tags = set()
    for row in rows:
        key = row["id"]
        job = expected.get(key)
        if not job or any(row.get(k) != v for k, v in job.items()):
            raise ValueError("Unexpected trial or configuration")
        if key in seen or row.get("plan") != digest:
            raise ValueError("Duplicate trial or incompatible manifest")
        tags.add(row["tag"])
        if len(tags) > 1:
            raise ValueError("Mixed run tags")
        if row["status"] not in ("ok", "malformed", "error"):
            raise ValueError("Unknown trial status")
        if not math.isfinite(row["elapsed_s"]) or row["elapsed_s"] < 0:
            raise ValueError("Invalid elapsed time")
        seen[key] = row

    return groups, seen


def export_timings(plan, rows, stream):
    groups, seen = validate_pilot(plan, rows)
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["window_tokens", "weights", "profile", "planned_attempts",
                     "attempted", "completed", "failed",
                     *[f"trial_{i+1}_s" for i in range(len(groups[0][-1]))],
                     "mean_valid_s", "sampled_peak_mib", "startup_s",
                     "failure_or_skip_reason", "ledger_reference"])
    for cell, q, n, mode, batch in groups:
        trials = [seen.get(j["id"]) for j in batch]
        times = [t["elapsed_s"] if t else "" for t in trials]
        # Malformed model output still consumed a complete inference request.
        complete = [t["elapsed_s"] for t in trials if t and t["status"] != "error"]
        failed = [str(i) for i, t in enumerate(trials, 1) if t and t["status"] == "error"]
        count = len(complete) + len(failed)
        writer.writerow([n, q, mode, len(batch), count, len(complete), len(failed),
                         *times, mean(complete) if complete else "", "", "",
                         "failed trials " + ", ".join(failed) if failed else "",
                         plan["study"] + "/" + cell + "/" if count else ""])
