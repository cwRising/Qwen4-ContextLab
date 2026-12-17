import hashlib
import json
import time
from pathlib import Path

from .corpus import fit
from .plan import jobs
from .scoring import grade


def trial(job, server):
    start = time.monotonic()
    row = dict(
        job,
        answerable=job["seed"] % 5 != 4,
        correct=False,
        verified=False,
        abstained=False,
    )
    try:
        task, n = fit(job["seed"], job["window"], server.measure)
        row.update(
            input_tokens=n,
            records=task.prompt.count("\n") - 1,
            language=task.language,
            depth=task.depth,
            expected=task.answer,
            source=task.citation,
            prompt_sha256=hashlib.sha256(task.prompt.encode()).hexdigest(),
        )
        tick = time.monotonic()
        text, usage = server.complete(task.prompt)
        row.update(generation_s=time.monotonic() - tick, output=text, usage=usage)
        if not n <= int(usage["prompt_tokens"]) <= job["window"]:
            raise ValueError("Possible truncation or template mismatch")
        row.update(grade(task.answer, task.citation, text))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        row.update(status="error", error=f"{type(e).__name__}: {str(e)[:180]}")
    row["elapsed_s"] = time.monotonic() - start
    return row


def load(path):
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text().splitlines() if line]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate trial ID")
    return rows


def run(plan, cell, server, out, tag, pilot, limit, seconds):
    path = Path(out)
    path.parent.mkdir(exist_ok=True, parents=True)
    previous = load(path)
    plan_id = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    if any(r["tag"] != tag or r["plan"] != plan_id for r in previous):
        raise ValueError("Use a new ledger for a new build or plan")
    seen = {r["id"] for r in previous}
    started = time.monotonic()
    done = 0
    failures = 0
    with path.open("a") as log:
        for job in jobs(plan, cell, pilot):
            if job["id"] in seen:
                continue
            if done >= limit or time.monotonic() - started >= seconds:
                break
            row = trial(job, server)
            row.update(tag=tag, plan=plan_id)
            log.write(json.dumps(row, ensure_ascii=False) + "\n")
            log.flush()
            done += 1
            failures = failures + 1 if row["status"] == "error" else 0
            if failures >= 3:
                raise RuntimeError(
                    "Three consecutive request errors. Inspect the ledger and server."
                )
    return done
