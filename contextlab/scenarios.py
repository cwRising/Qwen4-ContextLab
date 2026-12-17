"""Offline sensitivity analysis only. No inference or benchmark ledger writes."""

from .forecast import matrix, write_csv


def focus_budget(plan, model, folder):
    cells = [r for r in matrix(plan, model, [], []) if r["focus_runs"]]
    # Use midpoint of the 95%-98% prompt-fit band from corpus.fit.
    fill = 0.965
    speeds = (1000, 5000, 10000)
    records = []
    for r in cells:
        n, count = r["window_tokens"], r["focus_runs"]
        prompt = round(fill * n)
        records.append(dict(
            basis="estimate_only", target_gpu=plan["gpu"], cell=r["cell"],
            context_capacity=n, assumed_prompt_tokens=prompt,
            planned_attempts=count, assumed_s_per_attempt=r["assumed_s"],
            budget_s=count*r["assumed_s"],
            estimated_weights_kv_ple_cpu_gib=r["subtotal_ple_cpu_gib"],
            estimated_weights_kv_ple_gpu_gib=r["subtotal_ple_gpu_gib"],
            **{f"estimated_group_s_at_{rate}_effective_input_tps": count*prompt/rate
               for rate in speeds},
        ))
    write_csv(folder / "focus-estimates.csv", records)
    seconds = sum(r["budget_s"] for r in records)
    total_tokens = sum(r["assumed_prompt_tokens"]*r["planned_attempts"] for r in records)
    attempts = sum(r["planned_attempts"] for r in records)
    lines = [
        "# Long-context pilot | Estimates only", "",
        f"Target hardware: one {plan['gpu']} ({plan['memory_gb']} GB).",
        f"**{attempts} planned attempts across {len(records)} settings. No GPU observations in this file.**",
        "",
        f"At the original allowances, requests take **{seconds:,} s ({seconds/60:.1f} min)**. "
        f"The default 150-minute timer leaves {150-seconds/60:.1f} minutes for all other work, "
        "including preflight, shard checks, model starts and shutdown. Staging before the run "
        "and provider billing outside the process are separate. The timer cannot release the host.",
        "",
        "## Budget by configuration", "",
        "| Configuration | Planned trials | Assumed s/trial | Group min | Weights + KV, PLE on CPU (GiB) | Weights + KV, PLE on GPU (GiB) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in records:
        lines.append(f"| {r['cell']} | {r['planned_attempts']} | {r['assumed_s_per_attempt']} | "
                     f"{r['budget_s']/60:.1f} | {r['estimated_weights_kv_ple_cpu_gib']:.2f} | "
                     f"{r['estimated_weights_kv_ple_gpu_gib']:.2f} |")
    lines += [
        "",
        "PLE means per-layer embedding. Both columns omit runtime buffers, recurrent state, "
        "CUDA allocations and other processes. Actual peak VRAM, utilization and OOM status are unknown. "
        "The same time allowance applies to each profile at a given length until measured.",
        "",
        "## How much could runtime change?", "",
        "These round rates are hypothetical inputs, with no assigned probability. "
        "Effective throughput here means raw input tokens divided by total request wall seconds, "
        "including tokenization, HTTP calls and generation. Do not substitute decode or prefill speeds.",
        "",
        f"Assume 96.5% of capacity, the midpoint of the prompt fitting target, rounded per request. "
        f"That gives {total_tokens:,} input tokens across the pilot. Divide by an assumed effective "
        "rate to get request seconds. Setup is excluded.",
        "",
        "| Hypothetical effective input tokens/s | 128K s/request | 256K s/request | Total request min |",
        "|---:|---:|---:|---:|",
    ]
    for rate in speeds:
        lines.append(f"| {rate:,} | {round(131072*fill)/rate:.1f} | "
                     f"{round(262144*fill)/rate:.1f} | {total_tokens/rate/60:.1f} |")
    lines += [
        "", "## Evidence required before submission", "",
        "Run the actual pilot and review per-attempt times, settings, startup logs and failures. "
        "Only the real session can provide a measured mean. Retain estimates for untested settings "
        "in a separate section. This planning file creates no trial IDs and credits no completed cases.",
        "", "[Six-group CSV](focus-estimates.csv) · [Full matrix](report.md)",
    ]
    (folder / "focus.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
