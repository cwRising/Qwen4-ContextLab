"""Planning and measured timing tables for one RTX PRO 6000, in seconds and GiB."""

import csv
from collections import defaultdict
from statistics import mean, median

from .plan import cells, summary
from .timings import validate_pilot


def schedule(plan, scope):
    if scope == "smoke":
        return [("Q2_K-8192-auto", 1)]
    if scope == "focus":
        # Pair the two lengths before moving to the next placement.
        return [(f"{q}-{n}-{mode}", 3)
                for q, mode in (("Q2_K", "auto"), ("Q4_K_M", "auto"), ("Q4_K_M", "kv8"))
                for n in (131072, 262144)]
    if scope == "all":
        return [(cell, plan["pilot"]["samples"]) for cell, *_ in cells(plan, True)]
    raise ValueError("Unknown scope")


def memory(weights, n, mode):
    # Two placement scenarios. GGUF file bytes approximate packed weights.
    packed = sum(f["size"] for f in weights["shards"])
    host = weights["host8_bytes"] if mode == "host8" else 0
    # K and V, ten full-attention layers, two KV heads, 256 scalars/head.
    kv = n * 2 * 10 * 2 * 256 * (34 / 32 if mode == "kv8" else 2)
    combined = packed - host + kv
    gib = 2**30
    return dict(gguf_gib=packed/gib, expert_offload_gib=host/gib, kv_gib=kv/gib,
                subtotal_ple_cpu_gib=(combined-weights["ple_bytes"])/gib,
                subtotal_ple_gpu_gib=combined/gib)


def matrix(plan, model, rows, events):
    summary(plan)
    validate_pilot(plan, rows)
    by_cell, launches = defaultdict(list), defaultdict(list)
    for row in rows:
        by_cell[row["cell"]].append(row)
    for event in events:
        launches[event["cell"]].append(event)
    focus = dict(schedule(plan, "focus"))
    count = plan["samples"] * plan["repeats"]
    for cell, q, n, mode in cells(plan):
        trials, sessions = by_cell[cell], launches[cell]
        times = [r["elapsed_s"] for r in trials if r["status"] != "error"]
        issues = [e["status"] for e in sessions if e["status"] != "ok"]
        if len(times) < len(trials):
            issues.append("request_error")
        if any(r.get("oom") for r in trials):
            issues.append("oom")
        basis = "review" if issues else ("measured" if times else "estimate")
        planned = plan["seconds_per_window"][str(n)]
        seconds = mean(times) if times else planned
        project = basis != "review"
        yield dict(
            cell=cell, gpu=plan["gpu"], window_tokens=n, weights=q, profile=mode,
            flags=" ".join(plan["profiles"][mode]), basis=basis,
            issues=" / ".join(dict.fromkeys(issues)), focus_runs=focus.get(cell, 0),
            full_runs=count, assumed_s=planned, original_h=planned*count/3600,
            **memory(model["weights"][q], n, mode),
            attempted=len(trials), completed=len(times), failed=len(trials)-len(times),
            measured_s=" / ".join(f"{r['elapsed_s']:.4f}" +
                                  (" (failed)" if r["status"] == "error" else "")
                                  for r in trials),
            mean_s=mean(times) if times else None, median_s=median(times) if times else None,
            startup_s=sum(e["startup_s"] for e in sessions) if sessions else None,
            sampled_peak_mib=max((e["peak_mib"] for e in sessions
                                  if e.get("peak_mib") is not None), default=None),
            sampled_mean_gpu_pct=sessions[0].get("mean_util_pct") if sessions else None,
            full_projection_h=seconds*count/3600 if project else None,
            remaining_runs=count-len(times),
            remaining_h=seconds*(count-len(times))/3600 if project else None,
        )


def display(value):
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.6f}".rstrip("0").rstrip(".")
    return str(value)


def write_csv(path, records):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        w.writeheader()
        for row in records:
            # Flags start with '-' and must remain literal text in spreadsheets.
            w.writerow({k: ("llama-server " if k == "flags" else "") + display(v)
                        for k, v in row.items()})


def publish(folder, plan, model, rows=(), events=(), meta=None):
    table = list(matrix(plan, model, rows, events))
    write_csv(folder / "configurations.csv", table)
    if rows:
        attempts = []
        for r in rows:
            usage = r.get("usage") or {}
            attempts.append(dict(
                gpu=plan["gpu"], cell=r["cell"], seed=r["seed"], status=r["status"],
                oom=bool(r.get("oom")), wall_s=r["elapsed_s"], chat_s=r.get("generation_s"),
                input_tokens=usage.get("prompt_tokens"), output_tokens=usage.get("completion_tokens"),
                verified=r.get("verified"), trial_id=r["id"],
            ))
        write_csv(folder / "attempts.csv", attempts)
    groups = {k: [r for r in table if r["basis"] == k]
              for k in ("measured", "estimate", "review")}
    focus_s = sum(r["focus_runs"]*r["assumed_s"] for r in table)
    overhead = sum(e["startup_s"] for e in events)
    title = "Pilot evidence" if rows or events else "Estimates only | No GPU trials"
    lines = [
        "# Qwen4-ContextLab | " + title, "",
        f"Target: 1 × {plan['gpu']} ({plan['memory_gb']} GB). "
        f"Model: {plan['model']} at `{model['revision'][:12]}`.",
        "",
        f"Focus plan: 18 requests, {focus_s:,} estimated seconds ({focus_s/3600:.3f} h) "
        "before model loads. The complete pilot targets 120 requests including those 18.",
        "",
        "## Accounting", "",
        "| Timing basis | Cells | Full projection (h) | Remaining (h) |",
        "|---|---:|---:|---:|",
    ]
    for key in ("measured", "estimate"):
        subset = groups[key]
        lines.append(f"| {key} | {len(subset)} | "
                     f"{sum(r['full_projection_h'] for r in subset):.4f} | "
                     f"{sum(r['remaining_h'] for r in subset):.4f} |")
    if groups["measured"] and groups["estimate"]:
        lines.append(f"| Mixed subtotal | {len(table)-len(groups['review'])} | "
                     f"{sum(r['full_projection_h'] or 0 for r in table):.4f} | "
                     f"{sum(r['remaining_h'] or 0 for r in table):.4f} |")
    lines += [
        "",
        f"Excluded pending review: **{len(groups['review'])}** cells. "
        "A missing projection is unknown, never zero.",
        "",
        "Full projection = sum of seconds per request × 480 / 3,600. "
        "Remaining uses 480 minus completed pilot cases per cell. "
        "Review failures before any further allocation. Only reuse unchanged cases.",
        "",
        f"Original allowances, separate from inference: {plan['setup_hours']} h setup "
        f"and {plan['reserve_hours']} h reserve. Study ceiling: {plan['ceiling_hours']} h.",
    ]
    if meta:
        lines += ["", f"Device check: {meta['hardware']['gpu']}, "
                  f"{meta['hardware']['reported_mib']} MiB, driver {meta['hardware']['driver']}.",
                  "", f"Session: {meta['status']}. Preflight and file checks: "
                  f"{meta['prep_s']:.2f} s. Server startup attempts: {overhead:.2f} s. "
                  f"All requests including failures: {sum(r['elapsed_s'] for r in rows):.2f} s. "
                  f"Elapsed session: {meta['wall_s']:.2f} s (includes those components).",
                  "", "Reconcile provider billing separately, including prior downloads, "
                  "host setup, idle time and release. Review the server logs for actual placement."]
    lines += ["", "## Observed requests and startup failures", "",
              "Seconds include prompt fitting and generation. Malformed answers remain timed. "
              "A failed request is excluded from the mean. Peak is sampled device-wide during the cell.",
              "", "| Cell | Attempts / complete | Seconds by attempt | Mean s | Startup s | Peak MiB | Issues |",
              "|---|---:|---|---:|---:|---:|---|"]
    for r in table:
        if r["attempted"] or r["issues"] or r["startup_s"] is not None:
            lines.append(f"| {r['cell']} | {r['attempted']} / {r['completed']} | "
                         f"{r['measured_s'] or '—'} | {display(r['mean_s']) or '—'} | "
                         f"{display(r['startup_s']) or '—'} | {r['sampled_peak_mib'] or '—'} | "
                         f"{r['issues'] or '—'} |")
    if rows:
        lines += ["", "[Per-attempt CSV](attempts.csv) · [Raw ledger](results.jsonl)"]
    if not events and not rows:
        lines += ["", "No hardware data. This document cannot substantiate a grant request."]
    lines += [
        "", "## Configuration estimates and projections", "",
        "auto = automatic placement, host8 = first eight expert layers on CPU, "
        "kv8 = Flash Attention with Q8_0 K and V. See [configuration CSV](configurations.csv) for flags.",
        "", "The two memory columns estimate packed weights plus full-attention KV in GiB "
        "with the per-layer embedding table (PLE) on CPU vs GPU. They exclude runtime buffers, "
        "recurrent state and other backend allocations. They cannot establish peak VRAM or fit.",
        "", "Assumed seconds come from the original window budget. Only cells marked measured "
        "use observed means for projection. A dash indicates a withheld projection.",
        "", "| Cell | PLE CPU | PLE GPU | Assumed s | Runs | Basis | Full h | Remaining h |",
        "|---|---:|---:|---:|---:|---|---:|---:|",
    ]
    for r in table:
        lines.append(f"| {r['cell']} | {r['subtotal_ple_cpu_gib']:.2f} | "
                     f"{r['subtotal_ple_gpu_gib']:.2f} | {r['assumed_s']} | "
                     f"{r['full_runs']} | {r['basis']} | "
                     f"{display(r['full_projection_h']) or '—'} | {display(r['remaining_h']) or '—'} |")
    (folder / "report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
