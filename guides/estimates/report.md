# Qwen4-ContextLab | Estimates only | No GPU trials

Target: 1 × NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GB). Model: ggml-org/Qwen4-35B-A3B-GGUF at `3491e7cd686a`.

Focus plan: 18 requests, 6,210 estimated seconds (1.725 h) before model loads. The complete pilot targets 120 requests including those 18.

## Accounting

| Timing basis | Cells | Full projection (h) | Remaining (h) |
|---|---:|---:|---:|
| measured | 0 | 0.0000 | 0.0000 |
| estimate | 30 | 720.0000 | 720.0000 |

Excluded pending review: **0** cells. A missing projection is unknown, never zero.

Full projection = sum of seconds per request × 480 / 3,600. Remaining uses 480 minus completed pilot cases per cell. Review failures before any further allocation. Only reuse unchanged cases.

Original allowances, separate from inference: 10 h setup and 20 h reserve. Study ceiling: 750 h.

## Observed requests and startup failures

Seconds include prompt fitting and generation. Malformed answers remain timed. A failed request is excluded from the mean. Peak is sampled device-wide during the cell.

| Cell | Attempts / complete | Seconds by attempt | Mean s | Startup s | Peak MiB | Issues |
|---|---:|---|---:|---:|---:|---|

No hardware data. This document cannot substantiate a grant request.

## Configuration estimates and projections

auto = automatic placement, host8 = first eight expert layers on CPU, kv8 = Flash Attention with Q8_0 K and V. See [configuration CSV](configurations.csv) for flags.

The two memory columns estimate packed weights plus full-attention KV in GiB with the per-layer embedding table (PLE) on CPU vs GPU. They exclude runtime buffers, recurrent state and other backend allocations. They cannot establish peak VRAM or fit.

Assumed seconds come from the original window budget. Only cells marked measured use observed means for projection. A dash indicates a withheld projection.

| Cell | PLE CPU | PLE GPU | Assumed s | Runs | Basis | Full h | Remaining h |
|---|---:|---:|---:|---:|---|---:|---:|
| Q2_K-8192-auto | 15.38 | 26.11 | 30 | 480 | estimate | 4 | 4 |
| Q2_K-8192-host8 | 12.94 | 23.67 | 30 | 480 | estimate | 4 | 4 |
| Q2_K-8192-kv8 | 15.30 | 26.03 | 30 | 480 | estimate | 4 | 4 |
| Q2_K-32768-auto | 15.85 | 26.58 | 60 | 480 | estimate | 8 | 8 |
| Q2_K-32768-host8 | 13.41 | 24.14 | 60 | 480 | estimate | 8 | 8 |
| Q2_K-32768-kv8 | 15.55 | 26.28 | 60 | 480 | estimate | 8 | 8 |
| Q2_K-65536-auto | 16.47 | 27.20 | 120 | 480 | estimate | 16 | 16 |
| Q2_K-65536-host8 | 14.03 | 24.76 | 120 | 480 | estimate | 16 | 16 |
| Q2_K-65536-kv8 | 15.89 | 26.62 | 120 | 480 | estimate | 16 | 16 |
| Q2_K-131072-auto | 17.72 | 28.45 | 240 | 480 | estimate | 32 | 32 |
| Q2_K-131072-host8 | 15.28 | 26.01 | 240 | 480 | estimate | 32 | 32 |
| Q2_K-131072-kv8 | 16.55 | 27.28 | 240 | 480 | estimate | 32 | 32 |
| Q2_K-262144-auto | 20.22 | 30.95 | 450 | 480 | estimate | 60 | 60 |
| Q2_K-262144-host8 | 17.78 | 28.51 | 450 | 480 | estimate | 60 | 60 |
| Q2_K-262144-kv8 | 17.88 | 28.61 | 450 | 480 | estimate | 60 | 60 |
| Q4_K_M-8192-auto | 20.07 | 30.79 | 30 | 480 | estimate | 4 | 4 |
| Q4_K_M-8192-host8 | 16.69 | 27.42 | 30 | 480 | estimate | 4 | 4 |
| Q4_K_M-8192-kv8 | 19.99 | 30.72 | 30 | 480 | estimate | 4 | 4 |
| Q4_K_M-32768-auto | 20.53 | 31.26 | 60 | 480 | estimate | 8 | 8 |
| Q4_K_M-32768-host8 | 17.16 | 27.89 | 60 | 480 | estimate | 8 | 8 |
| Q4_K_M-32768-kv8 | 20.24 | 30.97 | 60 | 480 | estimate | 8 | 8 |
| Q4_K_M-65536-auto | 21.16 | 31.89 | 120 | 480 | estimate | 16 | 16 |
| Q4_K_M-65536-host8 | 17.78 | 28.51 | 120 | 480 | estimate | 16 | 16 |
| Q4_K_M-65536-kv8 | 20.57 | 31.30 | 120 | 480 | estimate | 16 | 16 |
| Q4_K_M-131072-auto | 22.41 | 33.14 | 240 | 480 | estimate | 32 | 32 |
| Q4_K_M-131072-host8 | 19.03 | 29.76 | 240 | 480 | estimate | 32 | 32 |
| Q4_K_M-131072-kv8 | 21.24 | 31.97 | 240 | 480 | estimate | 32 | 32 |
| Q4_K_M-262144-auto | 24.91 | 35.64 | 450 | 480 | estimate | 60 | 60 |
| Q4_K_M-262144-host8 | 21.53 | 32.26 | 450 | 480 | estimate | 60 | 60 |
| Q4_K_M-262144-kv8 | 22.57 | 33.29 | 450 | 480 | estimate | 60 | 60 |
