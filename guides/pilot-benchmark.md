# Qwen4-ContextLab | Pilot benchmark protocol

**Status — proposed study, no hardware results yet.** The full pilot allows up to 10 GPU-hours on one RTX PRO 6000 Blackwell Server Edition (96 GB). The first decision is whether Qwen4-35B-A3B can process full 128K and 256K prompts without truncation. The second is how much billed time to request for each feasible configuration.

The 128K and 256K windows account for 552 of the original 720 estimated inference hours (76.7%). This pilot counts toward the 750-hour study ceiling. Any further request depends on measured timings.

For a shorter session use the [automated 18-request pilot](lium.md). The [30-cell projection](estimates/report.md) separates estimates from observations.

## Coverage and cost assumptions

Cross Q2_K and Q4_K_M with auto, host8 and kv8 at each window. Use the same four pilot cases across the six settings at each length. The first four seeds (0 through 3) measure timing only. They exclude missing-target controls and cannot establish overall accuracy. Confirm the case IDs against the pinned [project](https://github.com/cwRising/Qwen4-ContextLab) manifest before starting.

| Window | Configurations | Planned attempts per configuration | Assumed seconds per attempt | Estimated request hours |
|---|---:|---:|---:|---:|
| 128K | 6 | 4 | 240 | 1.60 |
| 256K | 6 | 4 | 450 | 3.00 |
| 64K | 6 | 4 | 120 | 0.80 |
| 32K | 6 | 4 | 60 | 0.40 |
| 8K | 6 | 4 | 30 | 0.20 |
| **Total** | **30** | **120 attempts overall** | | **6.00** |

Allow up to four further hours for setup, loading, restarts, failed starts, validation and shutdown. All times above are estimates carried over from the original proposal. Release the GPU as soon as work is complete.

## Run order and stop rules

1. Before rental, prepare pinned model shards, hashes, the CUDA-enabled llama.cpp build and the repository revision. Confirm the provider's release procedure. Set a provider-side termination deadline if available. Start the clock when billing starts. Stopping the client alone may leave the GPU allocated.
2. Run one 8K smoke test, counted toward the pilot. Then test one case per 128K and 256K setting before repeats. Prioritize matched long-window repetitions, then fill shorter windows. For a shorter rental, try both long windows on the same auto profile first.
3. Check actual prompt tokens, truncation, device placement and cache settings in the logs. Record startup failures separately. On out-of-memory errors, preserve elapsed time and logs, stop that setting and move on. Any changed setting needs its own ID.
4. Check remaining billed time before every launch and request. Reserve at least 15 minutes for shutdown and more if needed. Skip any run unlikely to finish within the remaining allowance. Release the instance and verify that billing stopped before the cap.

## Command checklist

From the repository root, inspect the pilot plan and print the server command for the smoke test.

```bash
python3 -m contextlab plan --pilot
python3 -m contextlab plan --list
python3 -m contextlab preflight
python3 -m contextlab launch Q2_K-8192-auto
```

Run the printed server command separately with one slot. Start memory sampling in a separate terminal and retain the server logs.

```bash
nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu --format=csv -l 1 > gpu-samples.csv
```

Once the matching server is ready, run the first case.

```bash
python3 -m contextlab run Q2_K-8192-auto --pilot --tag pilot-v1 --limit 1
python3 analysis/load.py by_cell < runs/results.jsonl
```

Repeat with each exact configuration ID from the plan. Restart the server when changing configurations. Keep the same tag and ledger for unchanged runs. Verify unique IDs and counts before repeats. Report the highest sampled memory value with its sampling interval. Brief peaks may be missed.

## Evidence for the revised request

Before expanding the study, save a copy of the pilot-only ledger. Export the [timing table](pilot-timings.csv) with this command.

```bash
python3 -m contextlab pilot-timings runs/results.jsonl > runs/pilot-timings.csv
```

The export counts completed requests even when the model returns malformed output. Failed trials retain their durations but do not enter the mean. Add startup time and sampled memory from telemetry, and document any manual exclusions such as confirmed truncation. Recompute affected means after exclusions. Leave unrun trials blank. Record elapsed seconds for failures and identify failed or truncated trial numbers in the notes. Use only complete, untruncated trials for the mean. Link each row to the corresponding ledger entries.

Publish the sanitized attempt ledger, configuration summary, server logs, GPU samples, hashes, software versions and billed duration. Include individual elapsed seconds, prompt and output token counts, answer and citation checks, and failure reasons. Label untested configurations explicitly. Four cases provide preliminary timing evidence only.

For each feasible configuration, compute the mean wall time of completed, untruncated requests, including incorrect answers. Report sample size and range. Keep failed attempts and startup time separate. Do not extrapolate from failed or untested configurations.

**Additional GPU-hours** = sum of (remaining cases × measured mean seconds) across feasible configurations, divided by 3,600, plus separately justified future overhead in hours.

Start with 480 cases per configuration only if the original design is retained. Remove already covered case IDs under the same protocol. Include future retries only once. Reconcile actual pilot billing with request time and overhead. Keep total study time within the original 750-hour ceiling by reducing matched cases if necessary.
