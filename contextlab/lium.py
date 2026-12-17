"""Run the Qwen4 single-GPU pilot on a prepared Linux host."""

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import time
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path
from urllib.request import urlopen

from .cli import launch_args
from .forecast import publish, schedule
from .hardware import preflight
from .plan import cells, jobs, read
from .runner import load, trial
from .server import Server
from .scenarios import focus_budget


PLAN = Path("plans/rtx-pro-6000.json")
MODEL = Path("plans/gguf.json")
OOM = re.compile(r"out of memory|cuda_error_out_of_memory|\boom\b|cudaMalloc.*failed", re.I)


def digest(plan):
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()


def verify_file(path, item):
    if path.stat().st_size != item["size"]:
        raise ValueError(f"Wrong size for {path}")
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for block in iter(lambda: fp.read(4 << 20), b""):
            h.update(block)
    if h.hexdigest() != item["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {path}")


def prepare(root, model, download=False):
    root.mkdir(parents=True, exist_ok=True)
    first = {}
    for q, data in model["weights"].items():
        first[q] = root / data["shards"][0]["rfilename"]
        for item in data["shards"]:
            path = root / item["rfilename"]
            print("Checking", path, flush=True)
            if not path.is_file():
                if not download:
                    raise ValueError(f"Missing {path}. Run prepare to download the pinned shards.")
                url = f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/{path.name}"
                partial = path.with_suffix(".gguf.part")
                with urlopen(url, timeout=120) as src, partial.open("wb") as dst:
                    shutil.copyfileobj(src, dst, 4 << 20)
                verify_file(partial, item)
                partial.replace(path)
            else:
                verify_file(path, item)
    return first


def append(path, row):
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")
    tmp.replace(path)


def stop(proc):
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def wait_ready(proc, url, timeout):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if proc.poll() is not None:
            raise RuntimeError("llama-server exited during startup")
        try:
            with urlopen(url + "/health", timeout=2) as r:
                if json.load(r).get("status") == "ok":
                    return
        except (OSError, ValueError):
            pass
        time.sleep(0.5)
    raise RuntimeError("Server readiness timeout")


def telemetry(path):
    samples, utilization = [], []
    for line in path.read_text(errors="replace").splitlines():
        parts = line.split(",")
        if len(parts) == 3 and parts[1].strip().isdigit():
            samples.append(int(parts[1]))
            if parts[2].strip().isdigit():
                utilization.append(int(parts[2]))
    return dict(peak_mib=max(samples, default=None), sample_count=len(samples),
                mean_util_pct=sum(utilization)/len(utilization) if utilization else None)


def serve_cell(folder, plan, cell, model_path, count, tag, deadline, startup_timeout):
    _, q, n, mode = next(c for c in cells(plan, True) if c[0] == cell)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    command = launch_args(plan, q, n, mode, model_path, port)
    event = dict(cell=cell, command=command, status="interrupted", startup_s=None)
    log = folder / (cell + ".log")
    samples = folder / (cell + ".csv")
    proc = monitor = None
    start = time.monotonic()
    try:
        with samples.open("w") as stats, log.open("w") as output:
            monitor = subprocess.Popen([
                "nvidia-smi", "--query-gpu=timestamp,memory.used,utilization.gpu",
                "--format=csv,noheader,nounits", "-l", "1",
            ], stdout=stats)
            proc = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT)
            wait_ready(proc, url, startup_timeout)
            event["startup_s"] = time.monotonic() - start
            startup = log.read_text(errors="replace")
            if not re.search(r"offloaded [1-9]\d*(?:/\d+)? layers to GPU|CUDA\d+\s+model buffer size\s*=\s*[1-9]", startup, re.I):
                raise RuntimeError("No GPU model offload confirmed in startup log")
            server = Server(url, 1800)
            for i, job in enumerate(islice(jobs(plan, cell, True), count)):
                if time.monotonic() + plan["seconds_per_window"][str(n)] > deadline:
                    event["status"] = "time_limit"
                    break
                print(f"{cell}  {i+1}/{count}", flush=True)
                with log.open("rb") as stream:
                    stream.seek(0, 2)
                    started = time.monotonic()
                    try:
                        row = trial(job, server)
                    except (Deadline, KeyboardInterrupt):
                        # Retain wall time even when an HTTP request was cut short.
                        append(folder / "results.jsonl", dict(
                            job, tag=tag, plan=digest(plan), status="error",
                            error="Interrupted", elapsed_s=time.monotonic()-started,
                            answerable=job["seed"] % 5 != 4, verified=False,
                            correct=False, abstained=False))
                        raise
                    detail = stream.read().decode(errors="replace")
                row.update(plan=digest(plan), tag=tag)
                if row["status"] == "error":
                    row["oom"] = bool(OOM.search(detail + " " + row["error"]))
                    event["status"] = "oom" if row["oom"] else "request_error"
                append(folder / "results.jsonl", row)
                if row["status"] == "error":
                    break
            else:
                event["status"] = "ok"

    except RuntimeError as exc:
        event.update(status="startup_error", reason=str(exc))
    finally:
        if event["startup_s"] is None:
            event["startup_s"] = time.monotonic() - start
        stop(proc)
        stop(monitor)
        if log.exists() and OOM.search(log.read_text(errors="replace")):
            event["status"] = "oom"
        if samples.exists():
            event.update(telemetry(samples))
        event["wall_s"] = time.monotonic() - start
        append(folder / "launches.jsonl", event)
    print(cell, event["status"], flush=True)
    return event["status"]


def report(folder):
    meta = read(folder / "session.json")
    plan, model = read(PLAN), read(MODEL)
    if meta["plan"] != digest(plan) or meta["model"] != digest(model):
        raise ValueError("Use the same plan and weight manifest as the recorded session")
    rows = load(folder / "results.jsonl")
    path = folder / "launches.jsonl"
    events = [json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []
    if any(r["tag"] != meta["tag"] for r in rows):
        raise ValueError("Ledger belongs to a different session")
    expected = dict(schedule(plan, meta["scope"]))
    if meta["hardware"]["gpu"] != plan["gpu"]:
        raise ValueError("Device mismatch")
    if len({e["cell"] for e in events}) != len(events):
        raise ValueError("Duplicate launches")
    for e in events:
        cell = e["cell"]
        if cell not in expected:
            raise ValueError("Cell outside session scope")
        actual = sum(r["cell"] == cell for r in rows)
        if e["status"] == "ok" and actual != expected[cell]:
            raise ValueError("Missing or unexpected trial records")
    if not {r["cell"] for r in rows}.issubset(e["cell"] for e in events):
        raise ValueError("Missing launch metadata. Review the raw ledger.")
    publish(folder, plan, model, rows, events, meta)


class Deadline(Exception):
    pass


def interrupt(*_):
    raise Deadline()


def run(args, plan, model):
    if not hasattr(signal, "SIGALRM"):
        raise ValueError("Run the GPU pilot on Linux")
    if args.startup_timeout <= 0:
        raise ValueError("Startup timeout must be positive")
    if not 0 < args.minutes <= plan["pilot"]["ceiling_hours"]*60:
        raise ValueError("Set a positive time budget up to 600 minutes")
    start = time.monotonic()
    deadline = start + args.minutes*60
    hardware = preflight(plan)
    version = subprocess.run(["llama-server", "--version"], stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, timeout=20, check=True)
    folder = args.out
    folder.mkdir(parents=True, exist_ok=False)
    meta = dict(hardware=hardware, engine=version.stdout.strip(), plan=digest(plan),
                model=digest(model), revision=model["revision"], scope=args.scope,
                tag="lium-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"),
                status="preparing", prep_s=0, wall_s=0)
    save(folder / "session.json", meta)
    old = signal.signal(signal.SIGALRM, interrupt)
    old_term = signal.signal(signal.SIGTERM, interrupt)
    signal.setitimer(signal.ITIMER_REAL, max(0.001, deadline-time.monotonic()))
    try:
        weights = prepare(args.models, model, download=args.download)
        meta.update(prep_s=time.monotonic()-start, status="running")
        save(folder / "session.json", meta)
        failures = 0
        for cell, count in schedule(plan, args.scope):
            q, n, _ = cell.split("-")
            if deadline-time.monotonic() < plan["seconds_per_window"][n]:
                meta["status"] = "time_limit"
                break
            state = serve_cell(folder, plan, cell, weights[q], count, meta["tag"],
                               deadline, args.startup_timeout)
            failures += int(state != "ok")
            if state in ("time_limit", "startup_error"):
                meta["status"] = state
                break
            meta["wall_s"] = time.monotonic()-start
            save(folder / "session.json", meta)
            report(folder)
        else:
            meta["status"] = "finished" if not failures else "review_failures"
    except Deadline:
        meta["status"] = "time_limit"
    except BaseException:
        meta["status"] = "interrupted"
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)
        signal.signal(signal.SIGTERM, old_term)
        meta["wall_s"] = time.monotonic()-start
        if not meta["prep_s"]:
            meta["prep_s"] = meta["wall_s"]
        save(folder / "session.json", meta)
        report(folder)
        print("Report:", folder / "report.md", "— release the rented host separately.")
    if meta["status"] != "finished":
        raise RuntimeError(meta["status"] + ": inspect logs before restarting")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    estimate = sub.add_parser("estimate", help="Offline planning only")
    estimate.add_argument("--out", type=Path, default=Path("runs/estimates"))
    download = sub.add_parser("prepare", help="Download and verify both GGUF variants (~61 GB)")
    pilot = sub.add_parser("run", help="Start local servers and benchmark the selected cells")
    for cmd in (download, pilot):
        cmd.add_argument("--models", type=Path, default=Path("models"))
    pilot.add_argument("--download", action="store_true", help="Fetch missing shards within the timer")
    pilot.add_argument("--scope", choices=("smoke", "focus", "all"), default="focus")
    pilot.add_argument("--out", type=Path, default=Path("runs/lium"))
    pilot.add_argument("--minutes", type=int, default=150)
    pilot.add_argument("--startup-timeout", type=int, default=600)
    sub.add_parser("report", help="Regenerate tables from a session").add_argument("folder", type=Path)
    args = parser.parse_args()
    try:
        plan, model = read(PLAN), read(MODEL)
        if args.action == "prepare":
            prepare(args.models, model, download=True)
        elif args.action == "estimate":
            args.out.mkdir(parents=True, exist_ok=True)
            if any((args.out / f).exists() for f in ("session.json", "results.jsonl", "launches.jsonl")):
                raise ValueError("Use a separate folder for estimates")
            publish(args.out, plan, model)
            focus_budget(plan, model, args.out)
            print(args.out / "focus.md")
            print(args.out / "report.md")
        elif args.action == "report":
            report(args.folder)
        else:
            run(args, plan, model)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
