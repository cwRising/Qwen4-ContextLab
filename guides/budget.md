# Compute request · 750 GPU-hours

**One NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GB) for up to 750 GPU-hours.** The request covers the entire study, including setup and recovery. The hardware pilot is pending.

[Interactive breakdown](https://cwrising.github.io/Qwen4-ContextLab/#compute) · [Machine-readable plan](../plans/rtx-pro-6000.json) · [One-page brief](../research/protocol.pdf)

## Why this GPU?

We want to determine when a growing attention cache changes the cost of an exact citation. At long windows, the cache competes with the model weights and working buffers. A single [96 GB Blackwell GPU](https://www.nvidia.com/en-us/data-center/rtx-pro-6000-blackwell-server-edition/) gives us room to compare automatic layer placement, partial CPU expert offload and an 8-bit KV cache without introducing a second device or GPU-to-GPU transfers.

Memory capacity alone does not establish feasibility. We will log the actual layer split, memory use, prompt token count and any context shifts. Report unsupported or out-of-memory runs alongside successful ones.

## How the hours add up

Each window contains two weight formats × three inference profiles × 160 cases × three seed blocks. This yields 2,880 requests per window. The per-request allowances are planning assumptions for a sequential run, including prompt preparation and generation. They need calibration on the actual host.

| Context | Requests | Assumed seconds per request | Planned GPU-hours |
|---|---:|---:|---:|
| 8K | 2,880 | 30 | 24 |
| 32K | 2,880 | 60 | 48 |
| 64K | 2,880 | 120 | 96 |
| 128K | 2,880 | 240 | 192 |
| 256K | 2,880 | 450 | 360 |
| **Matched trials** | **14,400** | | **720** |
| Host setup, model loading and validation | | | 10 |
| Recovery, reruns and cross-checks | | | 20 |
| **Total ceiling** | | | **750** |

The two longest windows account for 552 hours. At those lengths we will test whether the added context preserves source accuracy at an acceptable cost. Unused reserve stays unused. Reproduce the table from the repository root with `python3 -m contextlab plan`.

## Pilot and stop rules

1. Start with 120 requests across 12 configurations. Allocate 60 requests × 30 seconds at 8K and 60 × 60 seconds at 32K, plus 30 minutes for initial checks. These **two hours are included** in the total.
2. Preserve the manifest, build, model hashes and ledger when expanding the run. The pilot IDs form a subset of the full task list. A change of build requires a separate ledger and the earlier costs still count.
3. Probe each longer configuration before committing to its full batch. Estimate remaining time from observed seconds per request, planned counts and remaining setup work. If the forecast exceeds the balance, reduce matched seed blocks and report the reduced sample size.
4. Track wall time from allocation to release, including crashes, setup and unsuccessful attempts. Stop before the 750 GPU-hour ceiling, with time left for shutdown. The CLI checks its time flag only before starting a request. It cannot release a rental.

## What will be published

The release will pair the exact model and runtime revisions with verified-answer rates, correct abstentions, failed starts, observed memory use, p95 latency and spend per verified answer. Include provider billing intervals and reconcile them against the sequential ledger. Illustrative rates in the examples are separate from this GPU-hour request.

[cwRising](https://github.com/cwRising) maintains the [project](https://github.com/cwRising/Qwen4-ContextLab). See the [commit history](https://github.com/cwRising/Qwen4-ContextLab/commits/main/) for changes to the plan. If [Lium](https://lium.io/grants) provides compute, we will credit Lium in the README, public results and technical report and identify the supported runs.
