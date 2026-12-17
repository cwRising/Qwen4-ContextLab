# Long-context pilot | Estimates only

Target hardware: one NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GB).
**18 planned attempts across 6 settings. No GPU observations in this file.**

At the original allowances, requests take **6,210 s (103.5 min)**. The default 150-minute timer leaves 46.5 minutes for all other work, including preflight, shard checks, model starts and shutdown. Staging before the run and provider billing outside the process are separate. The timer cannot release the host.

## Budget by configuration

| Configuration | Planned trials | Assumed s/trial | Group min | Weights + KV, PLE on CPU (GiB) | Weights + KV, PLE on GPU (GiB) |
|---|---:|---:|---:|---:|---:|
| Q2_K-131072-auto | 3 | 240 | 12.0 | 17.72 | 28.45 |
| Q2_K-262144-auto | 3 | 450 | 22.5 | 20.22 | 30.95 |
| Q4_K_M-131072-auto | 3 | 240 | 12.0 | 22.41 | 33.14 |
| Q4_K_M-131072-kv8 | 3 | 240 | 12.0 | 21.24 | 31.97 |
| Q4_K_M-262144-auto | 3 | 450 | 22.5 | 24.91 | 35.64 |
| Q4_K_M-262144-kv8 | 3 | 450 | 22.5 | 22.57 | 33.29 |

PLE means per-layer embedding. Both columns omit runtime buffers, recurrent state, CUDA allocations and other processes. Actual peak VRAM, utilization and OOM status are unknown. The same time allowance applies to each profile at a given length until measured.

## How much could runtime change?

These round rates are hypothetical inputs, with no assigned probability. Effective throughput here means raw input tokens divided by total request wall seconds, including tokenization, HTTP calls and generation. Do not substitute decode or prefill speeds.

Assume 96.5% of capacity, the midpoint of the prompt fitting target, rounded per request. That gives 3,415,077 input tokens across the pilot. Divide by an assumed effective rate to get request seconds. Setup is excluded.

| Hypothetical effective input tokens/s | 128K s/request | 256K s/request | Total request min |
|---:|---:|---:|---:|
| 1,000 | 126.5 | 253.0 | 56.9 |
| 5,000 | 25.3 | 50.6 | 11.4 |
| 10,000 | 12.6 | 25.3 | 5.7 |

## Evidence required before submission

Run the actual pilot and review per-attempt times, settings, startup logs and failures. Only the real session can provide a measured mean. Retain estimates for untested settings in a separate section. This planning file creates no trial IDs and credits no completed cases.

[Six-group CSV](focus-estimates.csv) · [Full matrix](report.md)
