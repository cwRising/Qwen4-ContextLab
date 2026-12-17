<div align="center">
  <img src="docs/assets/logo.png" width="94" alt="ContextLab mark">
  <h1>Qwen4 ContextLab</h1>
  <p><strong>What does it cost to find the right answer and cite the right source?</strong></p>
  <p><a href="https://cwrising.github.io/Qwen4-ContextLab/">Interactive lab</a> · <a href="#quickstart">Quickstart</a> · <a href="research/protocol.pdf">Research brief</a> · <a href="plans/rtx-pro-6000.json">Experiment matrix</a> · <a href="guides/budget.md">Compute plan</a></p>
  <a href="https://github.com/cwRising/Qwen4-ContextLab/actions/workflows/checks.yml"><img src="https://github.com/cwRising/Qwen4-ContextLab/actions/workflows/checks.yml/badge.svg" alt="Checks"></a>
  <img alt="Status" src="https://img.shields.io/badge/study-pre--pilot-534ad7">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-2563eb">
  <img alt="Model format" src="https://img.shields.io/badge/GGUF-llama.cpp-007d7b">
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-182442"></a>
</div>

A model returns **427**. Two stations recorded that value. Only one matches the question. If the model cites the other station, answer-only grading misses the mistake.

ContextLab tests **Qwen4-35B-A3B** on English and Chinese records with near-matching identifiers, conflicting readings and deliberately missing evidence. Every attempt consumes time. Only an exact answer with the correct source earns credit.

<div align="center">
  <h3>Cloud deployment guides</h3>
  <p>Open the provider’s official setup instructions.</p>
  <table>
    <tr>
      <td align="center" width="165"><a href="https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/EC2_GetStarted.html"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/cloud/aws-dark.svg"><img src="docs/assets/cloud/aws.svg" height="36" alt="AWS"></picture><br>Amazon EC2 ↗</a></td>
      <td align="center" width="165"><a href="https://learn.microsoft.com/en-us/azure/virtual-machines/linux/quick-create-portal"><img src="docs/assets/cloud/azure.svg" height="36" alt="Microsoft Azure"><br>Azure VM ↗</a></td>
      <td align="center" width="165"><a href="https://docs.vast.ai/guides/get-started/quickstart"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/cloud/vast-dark.svg"><img src="docs/assets/cloud/vast.svg" width="100" height="36" alt="Vast.ai"></picture><br>Vast.ai GPU ↗</a></td>
      <td align="center" width="165"><a href="https://docs.runpod.io/pods/manage-pods"><img src="docs/assets/cloud/runpod.svg" height="36" alt="Runpod"><br>Runpod Pod ↗</a></td>
    </tr>
  </table>
  <p><a href="guides/cloud.md">Single-GPU setup checklist</a> · <a href="docs/assets/cloud/NOTICES.md">Logo credits</a></p>
</div>

[![Qwen4 ContextLab interactive test and hardware plan](assets/site.png)](https://cwrising.github.io/Qwen4-ContextLab/)

**Explore the study** &nbsp; [Quickstart](#quickstart) · [Evidence position](#where-the-evidence-sits) · [Memory settings](#three-memory-strategies) · [Reading a run](#how-to-read-a-run) · [Training and systems](#training-and-systems-experiments) · [Roadmap](#roadmap)

## Study 02 · Single-GPU evaluation

**Target hardware — 1 × NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GB).**

[18-request budget and timing scenarios](guides/estimates/focus.md) · [30 configuration estimates](guides/estimates/report.md) · [CSV](guides/estimates/configurations.csv) · [Automated pilot guide](guides/lium.md)

The shorter pilot tests 128K and 256K across six settings. At the original planning rates, 18 attempts take 1.725 GPU-hours before setup. The script reports actual timings separately and flags memory failures. No target-GPU results have been published yet.

```bash
python3 -m contextlab.lium estimate                  # offline, no GPU or downloads
python3 -m contextlab.lium prepare                   # optional pre-stage, ~61 GB
python3 -m contextlab.lium run --scope focus         # on a prepared GPU host
```

Release the rental separately. The script only stops its own local processes.

The [pilot](guides/pilot-benchmark.md) targets four attempts per configuration across all five windows. We will probe 128K and 256K first after a short smoke test. The [timing table](guides/pilot-timings.csv) will report individual durations and failures. Any follow-up request depends on these measurements and counts the pilot toward the original 750 GPU-hour ceiling.

The goal is to help researchers choose a context window and memory strategy based on what a usable citation costs. As the input grows, model weights, the attention cache and temporary buffers compete for the same 96 GB. We will compare three memory configurations on one device and report both the quality of the evidence and the cost of retrieving it.

The **128K and 256K** windows account for 552 planned hours. These runs test whether the extra context helps the model find the correct record, how often a near match fools it and which settings exceed the available memory.

[![Planned GPU-hours by context window. Matched trials use 720 hours, setup uses 10 hours and contingency has 20 hours.](assets/compute.png)](https://cwrising.github.io/Qwen4-ContextLab/#compute)

> **Pre-pilot.** The 120-request pilot is part of the 14,400 planned requests. Timing allowances are estimates. The site uses illustrative data. Hardware measurements and funding are pending. See the [budget calculations and stop rules](guides/budget.md).

## Training and systems experiments

[Explore the five modules](https://cwrising.github.io/Qwen4-ContextLab/#experiments) · [Installation and commands](experiments/README.md)

| Research question | Implementation | What it produces |
|---|---|---|
| Can a small adapter learn to cite the correct station? | [QLoRA](experiments/qlora.py) | NF4 training entry point, adapter and held-out answer loss |
| Can we train on longer records without dropping the answer? | [Long-context SFT](experiments/sft.py) | Bilingual chat data with disjoint seeds and strict token limits |
| How does the attention backend affect latency? | [Flash Attention](experiments/attention.py) | Forced SDPA comparison, error check and peak allocation |
| Does a vectorized reduction improve RMSNorm? | [CUDA kernels](native/rmsnorm.cu) | Scalar and warp implementations with CPU reference checks |
| Which experts should remain resident? | [Expert residency](experiments/residency.py) | Router traces and per-layer LRU versus frequency replay |

The training path uses original model weights. The inference study uses GGUF. Training and kernel experiments are outside the inference budget. CPU integration checks used a tiny random model. The full training and GPU performance questions are open.

## Quickstart

Use Python 3.10+ from the repository root. The core CLI has no third-party Python dependencies.

```bash
git clone https://github.com/cwRising/Qwen4-ContextLab.git
cd Qwen4-ContextLab
python3 -m contextlab demo
python3 -m contextlab demo --response '{"answer":"985440","citation":"S000001"}'
python3 -m contextlab plan --pilot
python3 -m contextlab plan --list
```

Try swapping `S000001` for `S000002`. The answer stays correct, but the verified flag changes to false. Use `demo --seed 1` for a Chinese case or `demo --seed 4` for a missing station.

## Choose a path

| Goal | Start here |
|---|---|
| Try the task without installing software | [Three interactive examples](https://cwrising.github.io/Qwen4-ContextLab/#evidence) |
| Read the research design | [One-page PDF](research/protocol.pdf) · [Protocol](guides/protocol.md) · [Data card](research/data-card.md) |
| Run the pilot on a real host | [Setup and recovery](guides/runbook.md) · [Printable commands](scripts/pilot.sh) |
| Inspect a run locally | [Browser viewer](https://cwrising.github.io/Qwen4-ContextLab/#viewer) · [SQL and paired analysis](guides/analysis.md) |
| Reproduce an anomaly | [Native audit tools](guides/utilities.md) · [Measurement template](research/report-template.md) |

## Where the evidence sits

Imagine comparing a sensor reading across months of field notes. A search for the station ID turns up two possible sources. One has the exact identifier. The other adds a single letter at the end. A fluent answer can cite either one, but only the exact match lets another researcher verify the measurement.

[![A 21-record example with the exact source highlighted in teal and the near match in purple](assets/depth.png)](https://cwrising.github.io/Qwen4-ContextLab/#depth)

[Explore the eight sample documents](https://cwrising.github.io/Qwen4-ContextLab/#depth). Select English or Chinese, choose a position and inspect the highlighted records. Green marks the exact source. Purple marks the almost-identical station. In a missing-source example the purple record is still there, tempting the model to guess.

### Reproduce the middle example

The site uses the same deterministic generator as the benchmark. To inspect the two neighboring entries shown above, run this from the repository root.

```bash
python3 - <<'PYTHON'
from contextlab.corpus import build

case = build(seed=2, count=21)
records = case.prompt.splitlines()[1:-1]
print(*records[10:12], sep=chr(10))
print(case.answer, case.citation)
PYTHON
```

The expected reply for this short example is `995310` with source `S000011`. The benchmark fits a different record count to each token window, so the same seed can produce a different answer and source at a different length. Compare prompt hashes before treating two responses as a pair.

### Case mix

Each full configuration runs the same 480 seeds. The 21-record illustrations above are separate from the planned GPU trials.

| Target in the record sequence | English | Chinese | Total per configuration |
|---|---:|---:|---:|
| Near the start (10%) | 64 | 64 | 128 |
| Near the middle (50%) | 64 | 64 | 128 |
| Near the end (90%) | 64 | 64 | 128 |
| Target missing | 48 | 48 | 96 |
| **All cases** | **240** | **240** | **480** |

A position is a fraction of the record sequence. English and Chinese entries can occupy different numbers of tokens. For a position analysis, report both the nominal depth and the actual input length.

## One controlled sweep

| Dimension | Planned values | Why vary it? |
|---|---|---|
| Weights | Q2_K, Q4_K_M | Compare memory pressure and extraction accuracy |
| Context capacity | 8K, 32K, 64K, 128K, 256K | Locate the first infeasible or unreliable window |
| Placement and cache | auto, host8, kv8 | Test CPU expert placement and quantized KV cache separately |
| Records | English and Chinese, three target depths, 20% absent | Catch positional bias, near matches and guesses |
| Sampling | 160 cases × 3 disjoint seed blocks per cell | Reuse the same cases across configurations |
| Device | One RTX PRO 6000 Blackwell Server Edition, 96 GB | Keep hardware and memory capacity fixed |

The [Qwen4-35B-A3B model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) describes the upstream model. We target the [ggml-org GGUF conversions](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) through [llama.cpp](https://github.com/ggml-org/llama.cpp). A supported context length does not guarantee that the weights, cache and scratch buffers fit a particular card.

## Three memory strategies

[![Interactive configuration builder showing the weight format, window size, server flags and time estimate](assets/builder.png)](https://cwrising.github.io/Qwen4-ContextLab/#builder)

The [experiment builder](https://cwrising.github.io/Qwen4-ContextLab/#builder) generates a CLI command for any of the 30 planned configurations. The time shown covers the 480 matched trials in that configuration. It excludes the shared setup and recovery allowance.

| Profile | What changes | What to inspect |
|---|---|---|
| `auto` | The server chooses how many layers to put on the GPU. | Save startup logs. Available memory can affect the chosen layer split. |
| `host8` | The first eight layers keep their mixture-of-experts weights on the CPU. | Check whether the shift frees device memory and what it costs in latency. |
| `kv8` | The server requests Flash Attention and 8-bit key and value caches. | Verify that both caches and the requested attention backend are active. |

### A comparison worth making

Hold the weights at Q4_K_M and the window at 32K. Generate two commands for the same workload.

```bash
python3 -m contextlab launch Q4_K_M-32768-auto
python3 -m contextlab launch Q4_K_M-32768-kv8
```

These commands print the server invocations. Run one server at a time. After collecting matching trials in the same ledger, compare the two profiles with the [paired analysis](guides/analysis.md).

```bash
python3 analysis/paired.py runs/results.jsonl Q4_K_M-32768-auto Q4_K_M-32768-kv8
```

A difference between the two profiles could arise from the cache format, the attention backend or a change in layer placement. Inspect the logs before attributing it to any one setting.

## Run one hardware trial

Use a CUDA build of `llama-server` that supports the model and the chosen cache profile. Review the command printed by `launch` before executing it in a separate terminal. The server may download multiple large shards. Pin model files, record their hashes and use `--model /path/to/first-shard.gguf` for a controlled run.

```bash
python3 -m contextlab preflight
python3 -m contextlab launch Q2_K-8192-auto
# Once the matching server is running locally
python3 -m contextlab run Q2_K-8192-auto --pilot --tag pilot-v1 --limit 1
python3 -m contextlab report runs/results.jsonl --rate 1.50
```

Run `preflight` on the inference host. It checks the GPU model, device count and reported memory using `nvidia-smi`. The example rate is illustrative. Replace it with the actual billed rate.

Run a single server slot. Restart the server with the matching flags when changing cells. The CLI defaults to one request and records each attempt before proceeding. Resume by using the same output path and tag. A different model build or tokenizer needs a new ledger.

## What earns credit?

| Evidence in the records | Model reply | Verified | Correct abstention |
|---|---|:---:|:---:|
| Station C-18 recorded 427 in S02 | 427 · S02 | Yes | — |
| Station C-18 recorded 427 in S02 | 427 · S03 | No | — |
| Station C-18 recorded 427 in S02 | 412 · S02 | No | — |
| Station C-18 is absent | UNKNOWN · NONE | No | Yes |

[Try the examples](https://cwrising.github.io/Qwen4-ContextLab/#evidence) or [open a local results ledger](https://cwrising.github.io/Qwen4-ContextLab/#viewer). The web viewer processes files in your browser.

## The metric

$$
C_{\mathrm{verified}} = \frac{\mathrm{billed\ GPU\ hours}\ \times\ \mathrm{hourly\ rate}}{\mathrm{correct\ answers\ with\ matching\ source\ IDs}}
$$

- A valid answer must match the expected numeric string and its source ID exactly.
- A correct abstention is reported separately. It cannot lower the unit cost by padding the denominator.
- Invalid JSON, timeouts and failed trials still consume time. Zero verified answers produce `null`.
- For an allocation-level estimate, pass `--extra-seconds` to include setup and idle time omitted from the sequential request ledger.

## How to read a run

The [results viewer](https://cwrising.github.io/Qwen4-ContextLab/#viewer) includes a three-row example you can inspect without a GPU. Choose **View example** or reproduce it with the CLI.

```bash
python3 -m contextlab report examples/mock.jsonl --rate 1.50
python3 analysis/load.py by_cell < examples/mock.jsonl
```

| Synthetic attempt | Time | Interpretation |
|---|---:|---|
| Exact answer and citation | 1 s | One verified answer |
| Request error | 2 s | One missed answerable case |
| Correct abstention | 3 s | One missing target handled correctly |

The fixture has **one verified answer out of two answerable cases**. Its verified rate is 50%. All three requests consume time, so the cost at the illustrative rate is 6 ÷ 3,600 × $1.50 = **$0.0025 per verified answer**. These are parser test values. They do not estimate Qwen4 performance.

### Before publishing a result

- **Check coverage.** Compare planned and completed seed counts. List any configuration that failed to load and the time spent trying it.
- **Check the evidence.** Break down verified rates by language and target depth. A single average can conceal consistent misses near the middle.
- **Check the cost.** Reconcile request durations with actual allocation time. Include warm-up, idle time, retries and failed starts once each.
- **Check reproducibility.** Publish the engine revision, model hashes, actual device placement and sanitized startup logs alongside the [measurement report](research/report-template.md).

## Audit trail

```mermaid
flowchart LR
  A[Seed and window] --> B[Token fit]
  B --> C[Local inference]
  B --> D[Prompt hash]
  C --> E[Strict grader]
  D --> F[Attempt ledger]
  E --> F
  F --> G[SQL reports]
  F --> H[Browser viewer]
```

Every completed prompt fit records the generator seed, record count and a SHA-256 digest. Rebuild the exact prompt without running inference. The command refuses to export it if the regenerated bytes differ.

```bash
python3 -m contextlab replay runs/results.jsonl openscho-02/Q2_K-8192-auto/0/0 > prompt.txt
python3 analysis/load.py by_depth < runs/results.jsonl
```

### Developer checks

```bash
python3 -m unittest discover -s tests -v   # Python and a mock HTTP server
node --test tests/metrics.test.js          # Calculator and local ledger viewer
make native tools                          # C, C++, Go and Rust
make cuda ARCH=sm_120                      # Optional CUDA Toolkit build
```

The optional CUDA tool checks byte-search parity against a C reference. It does not accelerate Qwen4. The Rust tool measures shard bytes on disk and the Go utility divides the study into resumable batches. See [the tool guide](guides/utilities.md) for exact commands.

## Roadmap

- [x] Deterministic bilingual generator, missing-source controls and strict grading
- [x] Local HTTP harness, unit tests, cost model and browser viewer
- [x] Device preflight and window-by-window GPU-hour estimates
- [ ] Publish a 120-request hardware pilot with full inference settings and allocation time
- [ ] Measure feasible windows through 256K and report failed starts
- [ ] Evaluate licensed scientific documents before exploring 512K and 1M

## Questions the pilot should answer

**Can the longest input fit?** Start by checking server startup, prompt usage and memory telemetry. A server that starts successfully can still truncate a long input. Preserve the failure and its cost if a prompt does not fit.

**How does the pilot change the budget?** The 120 pilot requests belong to the same 14,400-request manifest. With an unchanged build and ledger, the runner skips their existing IDs when expanding the study. If the observed time exceeds the estimate, reduce matched repetitions and publish the smaller sample size.

**Will this transfer to scientific literature?** This task isolates exact lookup. Real papers require additional tests for citations across sections, ambiguous wording and evidence spread across multiple documents. The [data card](research/data-card.md) documents the current limits.

## Reproducibility and acknowledgments

The [study manifest](plans/rtx-pro-6000.json) drives the CLI and [interactive time budget](https://cwrising.github.io/Qwen4-ContextLab/#compute). Regenerate the website data with `python3 scripts/publish_plan.py`. CI checks that these estimates match. Planned releases include anonymized run logs, model file hashes, failed configurations and paired comparisons.

OpenScholar-1M is the longer-term research direction. This study covers synthetic, single-record retrieval up to 256K. Scientific documents and million-token tests require separate validation.

Maintained by [cwRising](https://github.com/cwRising). This is independent research, unaffiliated with the Qwen team. If Lium awards compute, we will credit Lium here and in all supported result releases. Code is distributed under [MIT](LICENSE). Upstream weights and tools retain their own licenses.

See [contribution guidelines](CONTRIBUTING.md), [security guidance](SECURITY.md) and [citation metadata](CITATION.cff).
