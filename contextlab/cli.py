import argparse
import json
import shlex
from pathlib import Path

from .corpus import build
from .hardware import preflight
from .plan import cells, read, summary
from .replay import reconstruct
from .runner import load, run
from .scoring import grade, report
from .server import Server


def main():
    p = argparse.ArgumentParser(prog="contextlab")
    cmds = p.add_subparsers(dest="command", required=True)
    for action in ("plan", "launch", "run"):
        cmd = cmds.add_parser(action)
        cmd.add_argument("--plan", default="plans/rtx-pro-6000.json")
        cmd.add_argument("--pilot", action="store_true")
        if action == "plan":
            cmd.add_argument("--list", action="store_true")
        else:
            cmd.add_argument("cell")
        if action == "launch":
            cmd.add_argument("--model", help="Local first GGUF shard")
        if action == "run":
            cmd.add_argument("--url", default="http://127.0.0.1:8080")
            cmd.add_argument("--timeout", type=int, default=600)
            cmd.add_argument("--out", default="runs/results.jsonl")
            cmd.add_argument(
                "--tag",
                required=True,
                help="Unique environment label shared across matched cells",
            )
            cmd.add_argument("--limit", type=int, default=1)
            cmd.add_argument("--seconds", type=int, default=1800)
    timings = cmds.add_parser("pilot-timings", help="Export pilot durations as CSV")
    timings.add_argument("ledger", type=Path)
    timings.add_argument("--plan", default="plans/rtx-pro-6000.json")
    check = cmds.add_parser(
        "preflight", help="Check the target host without starting a model"
    )
    check.add_argument("--plan", default="plans/rtx-pro-6000.json")
    d = cmds.add_parser("demo")
    d.add_argument("--seed", type=int, default=0)
    d.add_argument("--response")
    r = cmds.add_parser("report")
    r.add_argument("ledger", type=Path)
    r.add_argument("--rate", required=True, type=float)
    r.add_argument("--extra-seconds", default=0, type=float)
    replay = cmds.add_parser("replay")
    replay.add_argument("ledger", type=Path)
    replay.add_argument("trial_id")
    a = p.parse_args()
    if a.command == "pilot-timings":
        import sys
        from .timings import export_timings

        if not a.ledger.is_file():
            p.error("No ledger found")
        try:
            export_timings(read(a.plan), load(a.ledger), sys.stdout)
        except (ValueError, KeyError, TypeError) as exc:
            p.error(str(exc))
        return
    if a.command == "replay":
        import sys

        sys.stdout.buffer.write(reconstruct(load(a.ledger), a.trial_id))
        return
    if a.command == "preflight":
        try:
            result = preflight(read(a.plan))
        except (ValueError, RuntimeError) as exc:
            p.error(str(exc))
    elif a.command == "demo":
        task = build(a.seed, 6)
        result = (
            task.record()
            if a.response is None
            else grade(task.answer, task.citation, a.response)
        )
    elif a.command == "report":
        if not a.ledger.is_file():
            p.error("No ledger found")
        result = report(load(a.ledger), a.rate, a.extra_seconds)
    else:
        plan = read(a.plan)
        choices = {c: (q, n, mode) for c, q, n, mode in cells(plan, a.pilot)}
        if a.command == "plan":
            if a.list:
                print(*choices, sep="\n")
                return
            result = summary(plan, a.pilot)
        else:
            if a.cell not in choices:
                p.error("Unknown cell. See plan --list.")
            q, n, mode = choices[a.cell]
            if a.command == "launch":
                model = ["-m", a.model] if a.model else ["-hf", plan["model"] + ":" + q]
                print(
                    shlex.join(
                        [
                            "llama-server",
                            *model,
                            "--alias",
                            "contextlab",
                            "-c",
                            str(n),
                            "-np",
                            "1",
                            "--host",
                            "127.0.0.1",
                            "--port",
                            "8080",
                            "--jinja",
                            *plan["profiles"][mode],
                        ]
                    )
                )
                return
            result = dict(
                written=run(
                    plan,
                    a.cell,
                    Server(a.url, a.timeout),
                    a.out,
                    a.tag,
                    a.pilot,
                    a.limit,
                    a.seconds,
                )
            )
    print(json.dumps(result, ensure_ascii=False, indent=2))
