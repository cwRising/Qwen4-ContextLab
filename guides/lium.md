# Measuring the 128K and 256K pilot

[18-request budget and timing scenarios](estimates/focus.md) · [Offline estimates for all 30 settings](estimates/report.md) · [CSV](estimates/configurations.csv) · [Study budget](budget.md)

## Run on Linux

Use Python 3.10+, a single RTX PRO 6000 Blackwell Server Edition (96 GB) visible to `nvidia-smi`, and a CUDA-enabled `llama-server` on PATH with Qwen4 support. Use the [hardware checklist](runbook.md) to verify the build. Allow at least 65 GB of free disk for weights alone. Run these commands from the repository root.

```bash
# No GPU, network or rental needed for this first step
python3 -m contextlab.lium estimate

# Prefer staging on persistent storage before paid GPU time
python3 -m contextlab.lium prepare --models models

# On the GPU host, choose a new output directory
python3 -m contextlab.lium run --scope focus --minutes 150 --out runs/focus
```

For a single command on an already provisioned host, add `--download` to the run command. It downloads missing shards within the timer. The runner checks sizes and SHA-256 against the [pinned manifest](../plans/gguf.json) and refuses to replace mismatched files. Staging and hashing can take significant time. A partial download restarts on the next prepare.

**Billing:** set the provider's termination deadline before launching. Subtract prior setup and leave a shutdown margin. The timer starts with the run command and includes checks, staging during that command and server loads. Cleanup can extend past the timer. The program never provisions, pays for or releases the host. Save the output, release the instance and verify billing has stopped.

| Scope | Plan | Estimated request time only |
|---|---|---:|
| `smoke` | Q2_K at 8K with auto, one request | 30 s |
| `focus` (default) | 128K and 256K × Q2_K auto, Q4_K_M auto, Q4_K_M kv8 × three seeds | 6,210 s |
| `all` | Five windows × two formats × three profiles × four seeds | 21,600 s |

Use a separate `--out` per session. The full sweep needs a larger timer, for example `--minutes 540` if the remaining allocation permits. Choose one pilot scope. The focus and smoke cases are subsets of the full sweep. Running all scopes repeats requests. Never claim duplicate case IDs twice.

Each cell uses its own loopback server, one slot and a fresh log. The runner checks readiness and looks for GPU offload. It stops a cell after its first failed request. An OOM can occur before the first request or during inference. Non-OOM startup failures stop the session so you can check build compatibility. Review the logs for actual GPU placement, cache types, truncation and allocator errors. OOM matching uses log text and may include recoverable allocation failures. A missing telemetry value means unknown. GPU samples cover the whole device at roughly one-second intervals and can miss short peaks.

## Read the evidence

- `session.json` records the GPU preflight, engine version, manifest hashes and elapsed time.
- `launches.jsonl` records placement flags, load duration, sampled memory, GPU utilization and launch status. The per-cell CSV columns are timestamp, memory used (MiB) and utilization (%). The matching log contains server output.
- `results.jsonl` contains one record per attempted trial. `attempts.csv` gives elapsed seconds, completion-call time, token counts, failures and verification results. A startup failure records no inference attempts.
- `configurations.csv` and `report.md` cover the entire matrix. Regenerate them with `python3 -m contextlab.lium report runs/focus`. Keep the same code and manifests. Check logs for local paths or private information before publishing.

Wall time includes prompt fitting and the completion call. Count incorrect or malformed replies when timing an otherwise complete request. Keep failures and setup time separate. **Measured** means the projection uses the observed mean for that cell. **Estimate** uses the original window allowance only. **Review** withholds both full and remaining projections on any failed cell. Resolve these cases before quoting a total. There is no extrapolation of measured speeds to untested profiles.

For each included cell multiply seconds by 480 and divide by 3,600. For remaining work subtract eligible completed cases from 480 before multiplying. Add separately justified future setup and recovery once. Reconcile actual paid time with the provider statement. Do not add session elapsed time to components already included in it.

## How to interpret memory estimates

Use the two columns as placement scenarios, not peak VRAM bounds. The [GGUF release](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/tree/3491e7cd686ae33d406931faf76db98fc6cb9c06) has three shards per format. File size approximates packed tensors, including metadata. The shard 2 tensor directory gives the following spans from successive byte offsets:

- Sum the 24 gate, up and down expert tensors in blocks 0–7 for `host8`. This moves approximately 2.4375 GiB (Q2_K) or 3.375 GiB (Q4_K_M) off device if those tensors would otherwise be on the GPU.
- The per-layer embedding table (`per_layer_token_embd.weight`) spans 11,520,258,048 bytes. Subtract it only in the PLE CPU scenario.
- For one slot, use the [text configuration](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/config.json) to estimate full-attention cache bytes as window × 10 full layers × 2 KV heads × 256 dimensions × 2 for K and V × bytes per scalar. Assume FP16 for auto and host8. For kv8 assume [34 bytes per 32 scalars](https://github.com/ggml-org/llama.cpp/blob/master/ggml/src/ggml-common.h) including block scales. At 256K the resulting KV payload is 5 GiB or 2.65625 GiB.

These subtotals exclude recurrent and indexer state, CUDA context, scratch space, batching effects, allocator overhead, repacking and other device users. Automatic placement may change. Only the measured run can establish fit. The original timing allowances are identical within each window because no profile-specific speedup has been measured.
