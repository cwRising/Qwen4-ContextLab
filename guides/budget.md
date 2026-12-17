# Compute budget · 10 GPU-hour pilot ceiling

**One NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GB) for up to 10 GPU-hours.** The [pilot](pilot-benchmark.md) tests the two longest windows first after a smoke test. Together they represent 552 of the estimated 720 inference hours (76.7%). The original 750 GPU-hour ceiling includes the pilot. Further funding depends on the measured cost of the remaining work.

[Interactive breakdown](https://cwrising.github.io/Qwen4-ContextLab/#compute) · [Machine-readable plan](../plans/rtx-pro-6000.json) · [One-page brief](../research/protocol.pdf)

The [shorter six-configuration pilot](lium.md) needs an estimated 1.725 hours before setup. See [all 30 projections](estimates/report.md). Neither pilot has been measured on the target host yet.

## Why this GPU?

We want to determine when a growing attention cache changes the cost of an exact citation. At long windows, the cache competes with the model weights and working buffers. A single [96 GB Blackwell GPU](https://www.nvidia.com/en-us/data-center/rtx-pro-6000-blackwell-server-edition/) gives us room to compare automatic layer placement, partial CPU expert offload and an 8-bit KV cache without introducing a second device or GPU-to-GPU transfers.

Memory capacity alone does not establish feasibility. We will log the actual layer split, memory use, prompt token count and any context shifts. Report unsupported or out-of-memory runs alongside successful ones.

## Full study estimates pending measurement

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

1. Plan up to four attempts in each of 30 configurations. At 24 requests per window, the estimates give 24 × (30 + 60 + 120 + 240 + 450) / 3,600 = 6 GPU-hours. Allow up to four more for setup, restarts, checks and shutdown. Release the host before the 10-hour pilot cap.
2. Preserve the manifest, build, model hashes and ledger when expanding the run. The pilot IDs form a subset of the full task list. A change of build requires a separate ledger and the earlier costs still count.
3. Probe each longer configuration before committing to its full batch. Estimate remaining time from observed seconds per request, planned counts and remaining setup work. If the forecast exceeds the balance, reduce matched seed blocks and report the reduced sample size.
4. Track wall time from allocation to release, including crashes, setup and unsuccessful attempts. Stop before the 750 GPU-hour ceiling, with time left for shutdown. The CLI checks its time flag only before starting a request. It cannot release a rental.

## What will be published

The release will pair the exact model and runtime revisions with verified-answer rates, correct abstentions, failed starts, observed memory use, p95 latency and spend per verified answer. Include provider billing intervals and reconcile them against the sequential ledger. Illustrative rates in the examples are separate from this GPU-hour request.

[cwRising](https://github.com/cwRising) maintains the [project](https://github.com/cwRising/Qwen4-ContextLab). See the [commit history](https://github.com/cwRising/Qwen4-ContextLab/commits/main/) for changes to the plan. If [Lium](https://lium.io/grants) provides compute, we will credit Lium in the README, public results and technical report and identify the supported runs.
